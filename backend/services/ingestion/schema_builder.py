
import re
import pandas as pd


def build_schema(dictionary_df):
    """
    Convert the Data_Dictionary worksheet into a structured schema.
    Ignores explanatory notes and incomplete rows.
    """

    required_columns = [
        "Worksheet",
        "Column Name",
        "Data Type",
        "Key Type"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in dictionary_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Data Dictionary is missing columns: {missing_columns}"
        )

    # Keep only actual schema definitions.
    # Explanatory notes and blank rows are automatically excluded.
    valid_rows = dictionary_df.dropna(
        subset=["Worksheet", "Column Name", "Data Type"]
    )

    schema = {}

    for _, row in valid_rows.iterrows():
        worksheet = str(row["Worksheet"]).strip()
        column_name = str(row["Column Name"]).strip()
        data_type = str(row["Data Type"]).strip()

        key_type = row["Key Type"]
        key_type = (
            str(key_type).strip()
            if pd.notna(key_type)
            else ""
        )

        # Skip worksheet-level descriptions.
        if column_name.lower() == "(whole worksheet)":
            continue

        if worksheet not in schema:
            schema[worksheet] = {
                "columns": {},
                "primary_key": None,
                "foreign_keys": []
            }

        is_primary_key = "primary key" in key_type.lower()

        column_definition = {
            "data_type": data_type,
            "key_type": key_type,
            "is_primary_key": is_primary_key
        }

        schema[worksheet]["columns"][column_name] = column_definition

        if is_primary_key:
            schema[worksheet]["primary_key"] = column_name

        # Extract foreign-key references.
        if "foreign key" in key_type.lower():
            match = re.search(
                r"\bto\s+([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)",
                key_type,
                re.IGNORECASE
            )

            if match:
                referenced_table = match.group(1)
                referenced_column = match.group(2)

                foreign_key = {
                    "column": column_name,
                    "referenced_table": referenced_table,
                    "referenced_column": referenced_column
                }

                column_definition["foreign_key"] = foreign_key
                schema[worksheet]["foreign_keys"].append(foreign_key)

    return schema


def load_schema_from_excel(file_path):
    """Read the Data_Dictionary sheet and build its schema."""

    dictionary_df = pd.read_excel(
        file_path,
        sheet_name="Data_Dictionary"
    )

    return build_schema(dictionary_df)
