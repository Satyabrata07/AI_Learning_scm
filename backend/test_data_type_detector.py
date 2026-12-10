
from services.ingestion.data_type_detector import detect_column_types


sample_data = {
    "PO_Number": ["PO1001", "PO1002", "PO1003"],
    "Quantity": [100, 200, 300],
    "Unit_Price": [150.50, 200.75, 300.25],
    "Order_Date": ["2026-12-01", "2026-12-02", "2026-12-03"],
    "Is_Approved": ["Yes", "No", "Yes"],
    "Empty_Column": [None, None, None],
    "Mixed_Column": [100, "ABC", 200]
}


results = detect_column_types(sample_data)

print("\nDATA TYPE DETECTION RESULTS")
print("=" * 50)

for column, data_type in results.items():
    print(f"{column:<20} ---> {data_type}")
