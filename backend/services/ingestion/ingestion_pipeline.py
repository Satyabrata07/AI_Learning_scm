
from pathlib import Path

from services.ingestion.excel_reader import read_excel_workbook
from services.ingestion.sheet_detector import detect_worksheets
from services.ingestion.column_mapper import map_columns
from services.ingestion.data_type_detector import detect_column_types
from services.ingestion.data_preview import generate_data_preview
from services.ingestion.schema_builder import build_schema
from services.ingestion.schema_validator import validate_schema
from services.ingestion.relationship_validator import validate_relationships
from services.ingestion.business_rule_validator import validate_business_rules


def prepare_sheet_data(dataframe):
    """Convert a pandas DataFrame into column-based data."""

    return {
        column: dataframe[column].tolist()
        for column in dataframe.columns
    }


def standardize_columns(data, sheet_name):
    """
    Map vendor headings to standard SupplyIQ field names.
    Preserve original names for unmatched columns.
    """

    mapping = map_columns(data.keys())

    standardized_data = {}
    mapped_columns = {}
    unmatched_columns = []

    for original_name, values in data.items():

        standard_name = mapping.get(original_name)

        if (
            standard_name is None
            and sheet_name.lower() == "purchase_orders"
            and str(original_name).strip().lower() == "id"
        ):
            standard_name = "po_id"

        if standard_name:
            target_name = standard_name
            mapped_columns[original_name] = standard_name
        else:
            target_name = original_name
            unmatched_columns.append(original_name)

        if target_name in standardized_data:
            target_name = f"{target_name}_unmapped"
            unmatched_columns.append(original_name)

        standardized_data[target_name] = values

    return standardized_data, mapped_columns, unmatched_columns


def build_sheet_preview(data, preview_limit=10):
    """Build a preview of worksheet records."""

    columns = list(data.keys())

    total_records = max(
        (len(values) for values in data.values()),
        default=0
    )

    records = []

    for index in range(min(total_records, preview_limit)):

        record = {
            column: (
                data[column][index]
                if index < len(data[column])
                else None
            )
            for column in columns
        }

        records.append({
            "row_number": index + 2,
            "data": record
        })

    return records


def process_excel_workbook(file_path, preview_limit=10):
    """
    Main SupplyIQ ingestion pipeline.

    Workflow:
    1. Read Excel workbook.
    2. Detect worksheets.
    3. Map columns.
    4. Detect data types.
    5. Generate previews.
    6. Build schema from Data Dictionary.
    7. Run schema validation.
    8. Run primary and foreign key validation.
    9. Run business-rule validation.
    10. Generate consolidated ingestion report.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Excel file not found: {file_path}"
        )

    print("\nSTARTING SUPPLYIQ INGESTION PIPELINE")
    print("=" * 70)

    # STEP 1: READ WORKBOOK

    workbook = read_excel_workbook(str(file_path))

    # STEP 2: DETECT WORKSHEETS

    worksheet_summary = detect_worksheets(workbook)

    results = {}

    # STEP 3: PROCESS INDIVIDUAL WORKSHEETS

    for sheet_info in worksheet_summary:

        sheet_name = sheet_info["sheet_name"]

        print(f"\nProcessing worksheet: {sheet_name}")

        dataframe = workbook[sheet_name]

        raw_data = prepare_sheet_data(dataframe)

        (
            standardized_data,
            column_mapping,
            unmatched_columns
        ) = standardize_columns(raw_data, sheet_name)

        data_types = detect_column_types(standardized_data)

        preview_records = build_sheet_preview(
            standardized_data,
            preview_limit
        )

        results[sheet_name] = {
    "total_records": len(dataframe),
    "total_columns": len(dataframe.columns),
    "column_mapping": column_mapping,
    "unmatched_columns": unmatched_columns,
    "data_types": data_types,
    "preview_records": preview_records,

    # Retained for compatibility with the existing test file.
    "validation_status": "Completed by consolidated validation",
    "validation_report": None
}
        

        print(f"Records: {len(dataframe)}")
        print(f"Columns: {len(dataframe.columns)}")
        print(f"Mapped columns: {len(column_mapping)}")
        print(f"Unmatched columns: {len(unmatched_columns)}")

    # STEP 4: BUILD WORKBOOK SCHEMA

    print("\nBUILDING WORKBOOK SCHEMA")
    print("-" * 70)

    if "Data_Dictionary" not in workbook:
        raise ValueError(
            "Data_Dictionary worksheet is missing. "
            "Cannot perform schema-driven validation."
        )

    schema = build_schema(workbook["Data_Dictionary"])

    print(f"Worksheets in schema: {len(schema)}")

    # IMPORTANT:
    # All validators below receive original DataFrames.
    # The Data Dictionary uses the original Excel column names.

    # STEP 5: SCHEMA VALIDATION

    print("\nRUNNING SCHEMA VALIDATION")
    print("-" * 70)

    schema_report = validate_schema(
        workbook,
        schema
    )

    print(
        f"Worksheets checked: "
        f"{schema_report['total_worksheets_checked']}"
    )

    print(
        f"Records checked: "
        f"{schema_report['total_records_checked']}"
    )

    print(
        f"Columns checked: "
        f"{schema_report['total_columns_checked']}"
    )

    print(
        f"Schema issues: "
        f"{schema_report['total_errors']}"
    )

    print(
        f"Schema status: "
        f"{schema_report['status']}"
    )

    # STEP 6: RELATIONSHIP VALIDATION

    print("\nRUNNING RELATIONSHIP VALIDATION")
    print("-" * 70)

    relationship_report = validate_relationships(
        workbook,
        schema
    )

    relationship_issue_count = (
        len(relationship_report["primary_key_issues"])
        + len(relationship_report["foreign_key_issues"])
    )

    print(
        f"Primary-key columns checked: "
        f"{relationship_report['total_primary_keys_checked']}"
    )

    print(
        f"Foreign-key relationships checked: "
        f"{relationship_report['total_foreign_keys_checked']}"
    )

    print(
        f"Relationship issues: "
        f"{relationship_issue_count}"
    )

    print(
        f"Relationship status: "
        f"{relationship_report['status']}"
    )

    # STEP 7: BUSINESS RULE VALIDATION

    print("\nRUNNING BUSINESS RULE VALIDATION")
    print("-" * 70)

    business_rule_report = validate_business_rules(
        workbook
    )

    print(
        f"Business rules executed: "
        f"{business_rule_report['total_rules_executed']}"
    )

    print(
        f"Business rule issues: "
        f"{business_rule_report['total_issues']}"
    )

    print(
        f"Business rule status: "
        f"{business_rule_report['status']}"
    )

    # STEP 8: CONSOLIDATED VALIDATION

    total_validation_issues = (
        schema_report["total_errors"]
        + relationship_issue_count
        + business_rule_report["total_issues"]
    )

    validation_statuses = [
        schema_report["status"],
        relationship_report["status"],
        business_rule_report["status"]
    ]

    overall_validation_status = (
        "Passed"
        if all(
            status == "Passed"
            for status in validation_statuses
        )
        else "Failed"
    )

    consolidated_report = {
        "schema_validation": schema_report,
        "relationship_validation": relationship_report,
        "business_rule_validation": business_rule_report,
        "total_validation_issues": total_validation_issues,
        "overall_status": overall_validation_status
    }

    # STEP 9: FINAL INGESTION SUMMARY

    total_records = sum(
        result["total_records"]
        for result in results.values()
    )

    total_columns = sum(
        result["total_columns"]
        for result in results.values()
    )

    print("\nCONSOLIDATED VALIDATION SUMMARY")
    print("=" * 70)

    print(
        f"Schema validation: "
        f"{schema_report['status']}"
    )

    print(
        f"Relationship validation: "
        f"{relationship_report['status']}"
    )

    print(
        f"Business rule validation: "
        f"{business_rule_report['status']}"
    )

    print("-" * 70)

    print(
        f"Total validation issues: "
        f"{total_validation_issues}"
    )

    print(
        f"Overall validation status: "
        f"{overall_validation_status}"
    )

    print("\nFINAL INGESTION SUMMARY")
    print("=" * 70)

    print(f"File: {file_path.name}")
    print(f"Worksheets processed: {len(results)}")
    print(f"Total records: {total_records}")
    print(f"Total columns: {total_columns}")

    print(
        f"Overall validation: "
        f"{overall_validation_status}"
    )

    # STEP 10: RETURN COMPLETE REPORT

    return {
        "file_name": file_path.name,
        "total_sheets": len(workbook),
        "total_records": total_records,
        "total_columns": total_columns,
        "worksheet_summary": worksheet_summary,
        "sheets": results,
        "schema": schema,
        "schema_validation": schema_report,
        "relationship_validation": relationship_report,
        "business_rule_validation": business_rule_report,
        "consolidated_validation": consolidated_report
    }
