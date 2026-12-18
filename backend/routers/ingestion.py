
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import MappingApprovalDB

from services.ingestion.excel_reader import read_excel_workbook
from services.ingestion.schema_builder import load_schema_from_excel
from services.ingestion.schema_validator import validate_schema
from services.ingestion.relationship_validator import validate_relationships
from services.ingestion.business_rule_validator import validate_business_rules
from services.ingestion.data_transformer import transform_dataframe
from services.ingestion.database_loader import load_dataframe


router = APIRouter(prefix="/ingestion", tags=["Data Ingestion"])

METADATA_SHEETS = {
    "Data_Dictionary",
    "Data_Quality_Checks",
}


@router.post("/upload")
async def ingest_approved_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Only .xlsx Excel files are supported.",
        )

    temp_path = None

    try:
        # 1. Save uploaded workbook temporarily.
        with NamedTemporaryFile(suffix=".xlsx", delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_path = Path(temp_file.name)

        # 2. Read workbook and build canonical schema.
        workbook = read_excel_workbook(temp_path)
        schema = load_schema_from_excel(temp_path)

        transformed_sheets = {}
        preparation_issues = []

        # 3. Apply approved mappings.
        for source_sheet, dataframe in workbook.items():

            if source_sheet in METADATA_SHEETS:
                continue

            approved_mappings = (
                db.query(MappingApprovalDB)
                .filter(
                    MappingApprovalDB.source_sheet == source_sheet,
                    MappingApprovalDB.status.in_(["approved", "manual"]),
                )
                .all()
            )

            if not approved_mappings:
                preparation_issues.append({
                    "source_sheet": source_sheet,
                    "issue": "No approved mappings found.",
                })
                continue

            target_sheets = {
                mapping.target_sheet for mapping in approved_mappings
            }

            if len(target_sheets) != 1:
                preparation_issues.append({
                    "source_sheet": source_sheet,
                    "issue": "Approved mappings have inconsistent target worksheets.",
                })
                continue

            target_sheet = next(iter(target_sheets))

            if target_sheet not in schema:
                preparation_issues.append({
                    "source_sheet": source_sheet,
                    "target_sheet": target_sheet,
                    "issue": "Target worksheet is not defined in the Data Dictionary.",
                })
                continue

            if target_sheet in transformed_sheets:
                preparation_issues.append({
                    "source_sheet": source_sheet,
                    "target_sheet": target_sheet,
                    "issue": "Multiple source worksheets map to the same target worksheet.",
                })
                continue

            transformed_df = transform_dataframe(
                dataframe,
                approved_mappings,
            )

            transformed_sheets[target_sheet] = transformed_df

        # 4. Check that every expected business worksheet is present.
        expected_sheets = {
            sheet for sheet in schema
            if sheet not in METADATA_SHEETS
        }

        missing_sheets = sorted(
            expected_sheets - set(transformed_sheets)
        )

        if missing_sheets:
            preparation_issues.append({
                "issue": "Required worksheets are missing.",
                "missing_worksheets": missing_sheets,
            })

        # Stop if mapping preparation failed.
        if preparation_issues:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Data preparation failed. No records were loaded.",
                    "preparation_issues": preparation_issues,
                },
            )

        # 5. Run schema validation.
        schema_report = validate_schema(
            transformed_sheets,
            schema,
        )

        # 6. Run primary-key and foreign-key validation.
        relationship_report = validate_relationships(
            transformed_sheets,
            schema,
        )

        # 7. Run business-rule validation.
        business_rule_report = validate_business_rules(
            transformed_sheets,
        )

        validation_passed = (
            schema_report["status"] == "Passed"
            and relationship_report["status"] == "Passed"
            and business_rule_report["status"] == "Passed"
        )

        validation_reports = {
            "schema_validation": schema_report,
            "relationship_validation": relationship_report,
            "business_rule_validation": business_rule_report,
        }

        # Stop before database loading if any validation fails.
        if not validation_passed:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Data validation failed. No records were loaded.",
                    "validation": validation_reports,
                },
            )

        # 8. Load only canonical schema columns.
        results = []
        total_inserted = 0
        total_updated = 0

        for target_sheet, dataframe in transformed_sheets.items():

            canonical_columns = list(
                schema[target_sheet]["columns"].keys()
            )

            clean_dataframe = dataframe[canonical_columns].copy()

            load_result = load_dataframe(
                db,
                target_sheet,
                clean_dataframe,
            )

            results.append({
                "target_sheet": target_sheet,
                "status": "success",
                **load_result,
            })

            total_inserted += load_result["inserted"]
            total_updated += load_result["updated"]

        db.commit()

        return {
            "message": "Data validation and ingestion completed successfully.",
            "file_name": file.filename,
            "validation_status": "Passed",
            "validation": validation_reports,
            "total_inserted": total_inserted,
            "total_updated": total_updated,
            "worksheets": results,
        }

    except HTTPException:
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
