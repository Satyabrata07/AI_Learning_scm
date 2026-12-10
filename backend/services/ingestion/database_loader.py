
import json
import math
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session


def create_import_table(db: Session):
    """Create a common table for imported worksheet records."""

    db.execute(text("""
        CREATE TABLE IF NOT EXISTS imported_sheet_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sheet_name TEXT NOT NULL,
            record_key TEXT NOT NULL,
            record_data TEXT NOT NULL,
            UNIQUE(sheet_name, record_key)
        )
    """))

    db.commit()


def clean_value(value):
    """Convert Excel/Pandas values into JSON-compatible values."""

    if pd.isna(value):
        return None

    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


def load_dataframe(db: Session, sheet_name: str, dataframe: pd.DataFrame):
    """
    Insert or update records from one worksheet.

    Records are identified using their worksheet primary key.
    """

    primary_keys = {
        "Purchase_Orders": "id",
        "Suppliers": "supplier_id",
        "Products": "product_id",
        "PO_Line_Items": "line_item_id",
        "Shipments": "shipment_id",
        "Goods_Receipts": "grn_id",
        "Inventory": "inventory_id",
    }

    primary_key = primary_keys.get(sheet_name)

    if not primary_key:
        raise ValueError(f"Unsupported worksheet: {sheet_name}")

    if primary_key not in dataframe.columns:
        raise ValueError(
            f"Required primary key '{primary_key}' is missing from {sheet_name}."
        )

    create_import_table(db)

    inserted = 0
    updated = 0

    try:
        for _, row in dataframe.iterrows():

            record = {
                column: clean_value(value)
                for column, value in row.to_dict().items()
            }

            key_value = record.get(primary_key)

            if key_value is None:
                raise ValueError(
                    f"Missing primary key in worksheet {sheet_name}."
                )

            record_key = str(key_value)
            record_json = json.dumps(record, default=str)

            existing = db.execute(
                text("""
                    SELECT id
                    FROM imported_sheet_records
                    WHERE sheet_name = :sheet_name
                    AND record_key = :record_key
                """),
                {
                    "sheet_name": sheet_name,
                    "record_key": record_key,
                }
            ).fetchone()

            if existing:
                db.execute(
                    text("""
                        UPDATE imported_sheet_records
                        SET record_data = :record_data
                        WHERE sheet_name = :sheet_name
                        AND record_key = :record_key
                    """),
                    {
                        "sheet_name": sheet_name,
                        "record_key": record_key,
                        "record_data": record_json,
                    }
                )
                updated += 1

            else:
                db.execute(
                    text("""
                        INSERT INTO imported_sheet_records
                        (sheet_name, record_key, record_data)
                        VALUES (:sheet_name, :record_key, :record_data)
                    """),
                    {
                        "sheet_name": sheet_name,
                        "record_key": record_key,
                        "record_data": record_json,
                    }
                )
                inserted += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "sheet_name": sheet_name,
        "total_records": len(dataframe),
        "inserted": inserted,
        "updated": updated,
    }
