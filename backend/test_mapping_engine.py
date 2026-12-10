
from services.ingestion.mapping_engine import (
    generate_mapping_suggestions
)

source_columns = [
    "Vendor Code",
    "Vendor Name",
    "Purchase Order Number",
    "Order Date",
    "Order Value",
    "Unknown Field"
]

target_fields = [
    "supplier_id",
    "supplier",
    "po_id",
    "date",
    "amount",
    "status"
]

source_data_types = {
    "Vendor Code": "String",
    "Vendor Name": "String",
    "Purchase Order Number": "String",
    "Order Date": "Date",
    "Order Value": "Currency",
    "Unknown Field": "String"
}

target_data_types = {
    "supplier_id": "Text",
    "supplier": "Text",
    "po_id": "Text",
    "date": "Date",
    "amount": "Currency",
    "status": "Text"
}

results = generate_mapping_suggestions(
    source_columns,
    target_fields,
    source_data_types,
    target_data_types
)

print("\nSUPPLYIQ MAPPING ENGINE RESULTS")
print("=" * 60)

for source, result in results.items():
    print(f"\nSource column: {source}")
    print("Suggested target:", result["target_column"])
    print("Confidence:", result["confidence_score"])
    print("Level:", result["confidence_level"])
    print("Status:", result["status"])
    print("Reasons:", result["reasons"])

print("\nTEST COMPLETED")
