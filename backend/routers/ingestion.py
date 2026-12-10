
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import MappingApprovalDB
from services.ingestion.excel_reader import read_excel_workbook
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
        with NamedTemporaryFile(suffix=".xlsx", delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_path = Path(temp_file.name)

        workbook = read_excel_workbook(temp_path)

        results = []
        total_inserted = 0
        total_updated = 0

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
                results.append({
                    "source_sheet": source_sheet,
                    "status": "skipped",
                    "reason": "No approved mappings found.",
                })
                continue

            target_sheets = {
                mapping.target_sheet for mapping in approved_mappings
            }

            if len(target_sheets) != 1:
                results.append({
                    "source_sheet": source_sheet,
                    "status": "failed",
                    "reason": "Approved mappings have inconsistent target worksheets.",
                })
                continue

            target_sheet = next(iter(target_sheets))

            transformed_df = transform_dataframe(
                dataframe,
                approved_mappings,
            )

            load_result = load_dataframe(
                db,
                target_sheet,
                transformed_df,
            )

            results.append({
                "source_sheet": source_sheet,
                "target_sheet": target_sheet,
                "status": "success",
                **load_result,
            })

            total_inserted += load_result["inserted"]
            total_updated += load_result["updated"]

        return {
            "message": "Data ingestion process completed.",
            "file_name": file.filename,
            "total_inserted": total_inserted,
            "total_updated": total_updated,
            "worksheets": results,
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
