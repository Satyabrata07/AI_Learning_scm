
import pandas as pd


def normalize_key(value):
    """Normalize identifiers for consistent relationship comparisons."""

    if pd.isna(value):
        return None

    value = str(value).strip()

    return value if value else None


def validate_relationships(sheets_data, schema):
    """
    Validate primary keys and foreign-key relationships
    across workbook worksheets.
    """

    report = {
        "total_primary_keys_checked": 0,
        "total_foreign_keys_checked": 0,
        "primary_key_issues": [],
        "foreign_key_issues": [],
        "status": "Passed"
    }

    for worksheet, definition in schema.items():

        if worksheet not in sheets_data:
            continue

        df = sheets_data[worksheet]
        primary_key = definition["primary_key"]

        # -----------------------------------
        # 1. PRIMARY KEY VALIDATION
        # -----------------------------------

        if primary_key and primary_key in df.columns:

            report["total_primary_keys_checked"] += 1

            keys = df[primary_key].apply(normalize_key)

            missing_count = int(keys.isna().sum())
            duplicate_count = int(
                keys.dropna().duplicated().sum()
            )

            if missing_count > 0:
                report["primary_key_issues"].append({
                    "worksheet": worksheet,
                    "column": primary_key,
                    "issue": "Missing primary key",
                    "count": missing_count
                })

            if duplicate_count > 0:
                report["primary_key_issues"].append({
                    "worksheet": worksheet,
                    "column": primary_key,
                    "issue": "Duplicate primary key",
                    "count": duplicate_count
                })

        # -----------------------------------
        # 2. FOREIGN KEY VALIDATION
        # -----------------------------------

        for fk in definition["foreign_keys"]:

            child_column = fk["column"]
            parent_table = fk["referenced_table"]
            parent_column = fk["referenced_column"]

            if child_column not in df.columns:
                continue

            if parent_table not in sheets_data:
                report["foreign_key_issues"].append({
                    "worksheet": worksheet,
                    "column": child_column,
                    "issue": "Referenced worksheet not found",
                    "referenced_table": parent_table,
                    "count": 1
                })
                continue

            parent_df = sheets_data[parent_table]

            if parent_column not in parent_df.columns:
                report["foreign_key_issues"].append({
                    "worksheet": worksheet,
                    "column": child_column,
                    "issue": "Referenced column not found",
                    "referenced_table": parent_table,
                    "count": 1
                })
                continue

            report["total_foreign_keys_checked"] += 1

            valid_parent_keys = set(
                parent_df[parent_column]
                .apply(normalize_key)
                .dropna()
            )

            child_keys = df[child_column].apply(normalize_key)

            missing_count = int(child_keys.isna().sum())

            orphan_keys = child_keys[
                child_keys.notna() &
                ~child_keys.isin(valid_parent_keys)
            ]

            orphan_count = len(orphan_keys)

            if missing_count > 0:
                report["foreign_key_issues"].append({
                    "worksheet": worksheet,
                    "column": child_column,
                    "issue": "Missing foreign key",
                    "count": missing_count
                })

            if orphan_count > 0:
                report["foreign_key_issues"].append({
                    "worksheet": worksheet,
                    "column": child_column,
                    "issue": "Referenced record not found",
                    "referenced_table": parent_table,
                    "count": orphan_count,
                    "examples": orphan_keys.drop_duplicates()
                    .head(5).tolist()
                })

    # -----------------------------------
    # 3. OVERALL STATUS
    # -----------------------------------

    if (
        report["primary_key_issues"] or
        report["foreign_key_issues"]
    ):
        report["status"] = "Failed"

    return report
