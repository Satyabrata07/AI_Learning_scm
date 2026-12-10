
from services.ingestion.column_mapper import map_columns


uploaded_columns = [
    "Vendor Code",
    "Vendor Name",
    "Purchase Order Number",
    "Item Code",
    "Order Value",
    "Purchase Date",
    "Order Status",
    "Unknown Field"
]


mapping = map_columns(uploaded_columns)


print("\nCOLUMN MAPPING RESULTS")
print("=" * 50)

for original_column, standard_column in mapping.items():
    print(f"{original_column}  --->  {standard_column}")


print("\nTOTAL MATCHED COLUMNS:", len(mapping))

print(
    "UNMATCHED COLUMNS:",
    [
        column
        for column in uploaded_columns
        if column not in mapping
    ]
)
