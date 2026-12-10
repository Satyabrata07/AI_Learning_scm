
from services.ingestion.data_validator import validate_purchase_orders


sample_purchase_orders = [
    {
        "PO_Number": "PO1001",
        "Supplier_ID": "SUP001",
        "Order_Date": "2026-12-01",
        "Quantity": 100,
        "Unit_Price": 150.50
    },
    {
        "PO_Number": "PO1002",
        "Supplier_ID": "SUP002",
        "Order_Date": "2026-12-02",
        "Quantity": 200,
        "Unit_Price": 250.00
    },
    {
        "PO_Number": "PO1001",
        "Supplier_ID": "SUP003",
        "Order_Date": "INVALID_DATE",
        "Quantity": -10,
        "Unit_Price": 0
    },
    {
        "PO_Number": "",
        "Supplier_ID": "SUP004",
        "Order_Date": "2026-12-04",
        "Quantity": 50,
        "Unit_Price": 100.00
    },
    {
        "PO_Number": "PO1005",
        "Supplier_ID": "SUP005",
        "Order_Date": "2026-12-05",
        "Quantity": 75,
        "Unit_Price": 120.00
    }
]


report = validate_purchase_orders(sample_purchase_orders)


print("\nDATA VALIDATION REPORT")
print("=" * 55)

print(f"Total Records  : {report['total_records']}")
print(f"Valid Records  : {report['valid_records']}")
print(f"Total Errors   : {report['total_errors']}")
print(f"Total Warnings : {report['total_warnings']}")
print(f"Status         : {report['status']}")

print("\nVALIDATION ISSUES")
print("=" * 55)

for issue in report["issues"]:
    print(
        f"[{issue['severity']}] "
        f"Row {issue['row']} | "
        f"{issue['column']} | "
        f"{issue['message']}"
    )
