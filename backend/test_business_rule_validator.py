
import os
import pandas as pd
from collections import Counter

from services.ingestion.business_rule_validator import (
    validate_business_rules
)


file_path = os.path.expanduser(
    "~/Downloads/SupplyIQ_Production_Dataset_2026.xlsx"
)

print("\nSUPPLYIQ BUSINESS RULE VALIDATION")
print("=" * 70)

# Read all worksheets from the Excel workbook.
sheets_data = pd.read_excel(
    file_path,
    sheet_name=None
)

# Execute business-rule validation.
report = validate_business_rules(sheets_data)


# --------------------------------------------------
# OVERALL SUMMARY
# --------------------------------------------------

print("\nOVERALL SUMMARY")
print("-" * 70)

print(
    f"Rules executed: {report['total_rules_executed']}"
)

print(
    f"Total issues: {report['total_issues']}"
)

print(
    f"Overall status: {report['status']}"
)


# --------------------------------------------------
# ISSUE BREAKDOWN
# --------------------------------------------------

print("\nISSUE BREAKDOWN")
print("-" * 70)

issue_counts = Counter(
    (
        issue["worksheet"],
        issue["column"],
        issue["message"]
    )
    for issue in report["issues"]
)

if issue_counts:

    for (worksheet, column, message), count in issue_counts.items():

        print(
            f"{worksheet:<20} | "
            f"{column:<25} | "
            f"{count:<5} | "
            f"{message}"
        )

else:
    print("No business-rule issues found.")


# --------------------------------------------------
# DETAILED VALIDATION ISSUES
# --------------------------------------------------

if report["issues"]:

    print("\nDETAILED BUSINESS RULE ISSUES")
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

    print("\nAll business-rule checks passed.")
