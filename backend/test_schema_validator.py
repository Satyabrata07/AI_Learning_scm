
import os
import pandas as pd

from services.ingestion.schema_builder import load_schema_from_excel
from services.ingestion.schema_validator import validate_schema


file_path = os.path.expanduser(
    "~/Downloads/SupplyIQ_Production_Dataset_2026.xlsx"
)

print("\nSUPPLYIQ SCHEMA VALIDATION")
print("=" * 70)

# Read all original worksheets.
sheets_data = pd.read_excel(
    file_path,
    sheet_name=None
)

# Build schema from the Data Dictionary.
schema = load_schema_from_excel(file_path)

# Validate all business worksheets.
report = validate_schema(sheets_data, schema)

print("\nOVERALL SUMMARY")
print("-" * 70)

print(
    f"Worksheets checked: "
    f"{report['total_worksheets_checked']}"
)

print(
    f"Records checked: "
    f"{report['total_records_checked']}"
)

print(
    f"Columns checked: "
    f"{report['total_columns_checked']}"
)

print(
    f"Total errors: "
    f"{report['total_errors']}"
)

print(
    f"Overall status: "
    f"{report['status']}"
)

print("\nWORKSHEET RESULTS")
print("-" * 70)

for worksheet, result in report["worksheet_results"].items():

    print(
        f"{worksheet:<25} "
        f"| Records: {result['total_records']:<6} "
        f"| Issues: {result['total_issues']:<5} "
        f"| {result['status']}"
    )

if report["issues"]:

    print("\nVALIDATION ISSUES")
    print("-" * 70)

    for issue in report["issues"][:30]:

        print(
            f"{issue['worksheet']} | "
            f"Row {issue['row']} | "
            f"{issue['column']} | "
            f"{issue['message']}"
        )

    if len(report["issues"]) > 30:
        print(
            f"\n... and "
            f"{len(report['issues']) - 30} more issues."
        )

else:
    print("\nAll schema validation checks passed.")
