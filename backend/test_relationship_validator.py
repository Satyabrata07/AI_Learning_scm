
import os
import pandas as pd

from services.ingestion.schema_builder import load_schema_from_excel
from services.ingestion.relationship_validator import validate_relationships


file_path = os.path.expanduser(
    "~/Downloads/SupplyIQ_Production_Dataset_2026.xlsx"
)

print("\nSUPPLYIQ RELATIONSHIP VALIDATION")
print("=" * 70)

# Load all worksheets without changing their original column names.
sheets_data = pd.read_excel(
    file_path,
    sheet_name=None
)

# Build schema from Data Dictionary.
schema = load_schema_from_excel(file_path)

# Validate primary and foreign keys.
report = validate_relationships(sheets_data, schema)

print("\nSUMMARY")
print("-" * 70)
print(f"Primary-key columns checked: {report['total_primary_keys_checked']}")
print(f"Foreign-key relationships checked: {report['total_foreign_keys_checked']}")
print(f"Primary-key issues: {len(report['primary_key_issues'])}")
print(f"Foreign-key issues: {len(report['foreign_key_issues'])}")
print(f"Overall status: {report['status']}")

if report["primary_key_issues"]:

    print("\nPRIMARY KEY ISSUES")
    print("-" * 70)

    for issue in report["primary_key_issues"]:
        print(
            f"{issue['worksheet']}.{issue['column']} "
            f"| {issue['issue']} "
            f"| Count: {issue['count']}"
        )

if report["foreign_key_issues"]:

    print("\nFOREIGN KEY ISSUES")
    print("-" * 70)

    for issue in report["foreign_key_issues"]:
        print(
            f"{issue['worksheet']}.{issue['column']} "
            f"| {issue['issue']} "
            f"| Count: {issue['count']}"
        )

        if "examples" in issue:
            print(f"  Examples: {issue['examples']}")

if report["status"] == "Passed":
    print("\nAll primary-key and foreign-key checks passed.")
else:
    print("\nSome data relationships need attention.")
