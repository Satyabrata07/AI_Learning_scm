
import os

from services.ingestion.schema_builder import load_schema_from_excel


file_path = os.path.expanduser(
    "~/Downloads/SupplyIQ_Production_Dataset_2026.xlsx"
)

schema = load_schema_from_excel(file_path)

print("\nSUPPLYIQ SCHEMA BUILDER RESULTS")
print("=" * 70)

total_columns = 0
total_foreign_keys = 0

for worksheet, details in schema.items():

    columns = details["columns"]
    primary_key = details["primary_key"]
    foreign_keys = details["foreign_keys"]

    total_columns += len(columns)
    total_foreign_keys += len(foreign_keys)

    print(f"\nWORKSHEET: {worksheet}")
    print("-" * 60)

    print(f"Total columns: {len(columns)}")
    print(f"Primary key: {primary_key}")

    for column, definition in columns.items():
        print(
            f"  {column:<30} "
            f"| {definition['data_type']}"
        )

    for fk in foreign_keys:
        print(
            f"  FOREIGN KEY: {fk['column']} "
            f"--> {fk['referenced_table']}."
            f"{fk['referenced_column']}"
        )

print("\nSUMMARY")
print("=" * 70)
print(f"Worksheets detected: {len(schema)}")
print(f"Total schema columns: {total_columns}")
print(f"Total foreign-key relationships: {total_foreign_keys}")
