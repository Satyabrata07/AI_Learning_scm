
import sys

from services.ingestion.ingestion_pipeline import (
    process_excel_workbook
)


if len(sys.argv) < 2:
    print(
        "Usage: python backend/test_ingestion_pipeline.py "
        "<excel_file_path>"
    )
    sys.exit(1)


file_path = sys.argv[1]

try:
    result = process_excel_workbook(file_path)

    print("\n\nINGESTION PIPELINE SUMMARY")
    print("=" * 65)

    print("File:", result["file_name"])
    print("Total Worksheets:", result["total_sheets"])

    for sheet_name, sheet in result["sheets"].items():

        print(f"\nWORKSHEET: {sheet_name}")
        print("-" * 50)

        print("Records:", sheet["total_records"])
        print("Columns:", sheet["total_columns"])

        print("\nCOLUMN MAPPING:")

        for original, standard in sheet["column_mapping"].items():
            print(f"  {original} ---> {standard}")

        print("\nUNMATCHED COLUMNS:")
        print(sheet["unmatched_columns"])

        print("\nDETECTED DATA TYPES:")

        for column, data_type in sheet["data_types"].items():
            print(f"  {column} ---> {data_type}")

        print("\nPREVIEW RECORDS:")

        for record in sheet["preview_records"][:3]:
            print(record["data"])

        print("\nVALIDATION STATUS:")
        print(sheet["validation_status"])

        if sheet["validation_report"]:
            print(
                "Validation errors:",
                sheet["validation_report"]["total_errors"]
            )

    print("\n\nINGESTION PIPELINE EXECUTION COMPLETED")

except Exception as error:
    print("\nINGESTION PIPELINE FAILED")
    print("Error:", str(error))
    raise
