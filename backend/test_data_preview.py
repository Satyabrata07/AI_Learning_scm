
from services.ingestion.data_preview import generate_data_preview


sample_data = {
    "PO_Number": [
        "PO1001",
        "PO1002",
        "PO1001",
        "",
        "PO1005"
    ],

    "Supplier_ID": [
        "SUP001",
        "SUP002",
        "SUP003",
        "SUP004",
        "SUP005"
    ],

    "Order_Date": [
        "2026-12-01",
        "2026-12-02",
        "INVALID_DATE",
        "2026-12-04",
        "2026-12-05"
    ],

    "Quantity": [
        100,
        200,
        -10,
        50,
        75
    ],

    "Unit_Price": [
        150.50,
        250.00,
        0,
        100.00,
        120.00
    ]
}


preview = generate_data_preview(sample_data)


print("\nDATA PREVIEW REPORT")
print("=" * 60)

print("Total Records:", preview["total_records"])

print("\nCOLUMN DATA TYPES")
print("=" * 60)

for column, data_type in preview["data_types"].items():
    print(f"{column:<20} ---> {data_type}")


print("\nRECORD PREVIEW")
print("=" * 60)

for record in preview["preview_records"]:

    print(
        f"Row {record['row_number']} | "
        f"Status: {record['status']} | "
        f"PO: {record['data']['PO_Number']}"
    )


print("\nVALIDATION SUMMARY")
print("=" * 60)

report = preview["validation_report"]

print("Valid Records:", report["valid_records"])
print("Total Errors:", report["total_errors"])
print("Total Warnings:", report["total_warnings"])
print("Overall Status:", report["status"])


print("\nDETAILED ISSUES")
print("=" * 60)

for record in preview["preview_records"]:
    for issue in record["issues"]:
        print(
            f"[{issue['severity']}] "
            f"Row {issue['row']} | "
            f"{issue['column']} | "
            f"{issue['message']}"
        )
