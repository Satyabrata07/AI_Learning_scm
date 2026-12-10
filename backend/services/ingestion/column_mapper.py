
import re


# Standard SupplyIQ field names and their possible alternatives
COLUMN_ALIASES = {

    "supplier_id": [
        "supplier_id",
        "supplier id",
        "vendor code",
        "vendor_id",
        "supplier number"
    ],

    "supplier": [
        "supplier",
        "supplier name",
        "vendor name",
        "vendor"
    ],

    "po_id": [
        "po_id",
        "po id",
        "purchase order id",
        "purchase order number",
        "order number"
    ],

    "product_id": [
        "product_id",
        "product id",
        "item code",
        "material code"
    ],

    "amount": [
        "amount",
        "po amount",
        "order value",
        "total amount",
        "purchase value"
    ],

    "date": [
        "date",
        "po date",
        "order date",
        "purchase date"
    ],

    "status": [
        "status",
        "po status",
        "order status"
    ]
}


def normalize_column_name(column_name):
    """
    Standardises column headings for comparison.
    """

    name = str(column_name).strip().lower()

    name = re.sub(r"[_\-]+", " ", name)

    name = re.sub(r"\s+", " ", name)

    return name


def map_columns(columns):
    """
    Maps uploaded Excel column names
    to standard SupplyIQ field names.
    """

    mapping = {}

    for column in columns:

        normalized_name = normalize_column_name(column)

        for standard_name, aliases in COLUMN_ALIASES.items():

            normalized_aliases = [
                normalize_column_name(alias)
                for alias in aliases
            ]

            if normalized_name in normalized_aliases:

                mapping[column] = standard_name

                break

    return mapping
