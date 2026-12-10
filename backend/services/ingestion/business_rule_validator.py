
import pandas as pd


def add_issue(issues, worksheet, row, column, message):
    """Add a business-rule validation issue."""

    issues.append({
        "worksheet": worksheet,
        "row": row,
        "column": column,
        "severity": "Error",
        "message": message
    })


def validate_positive_values(sheets_data, issues):
    """
    Values that must be strictly greater than zero.
    Zero is not allowed.
    """

    rules = {
        "Purchase_Orders": [
            "amount",
            "original_amount"
        ],
        "PO_Line_Items": [
            "quantity",
            "unit_price",
            "line_total_inr"
        ],
        "Shipments": [],
        "Goods_Receipts": [
            "received_quantity"
        ]
    }

    for worksheet, columns in rules.items():

        if worksheet not in sheets_data:
            continue

        dataframe = sheets_data[worksheet]

        for column in columns:

            if column not in dataframe.columns:
                continue

            values = pd.to_numeric(
                dataframe[column],
                errors="coerce"
            )

            for index, value in values.items():

                if pd.notna(value) and value <= 0:
                    add_issue(
                        issues,
                        worksheet,
                        index + 2,
                        column,
                        "Value must be greater than zero."
                    )


def validate_non_negative_values(sheets_data, issues):
    """
    Values where zero is allowed, but negative values are not.
    """

    rules = {
        "Shipments": [
            "shipping_cost_inr"
        ],
        "Goods_Receipts": [
            "accepted_quantity",
            "rejected_quantity"
        ],
        "Inventory": [
            "available_quantity",
            "reserved_quantity",
            "reorder_level"
        ]
    }

    for worksheet, columns in rules.items():

        if worksheet not in sheets_data:
            continue

        dataframe = sheets_data[worksheet]

        for column in columns:

            if column not in dataframe.columns:
                continue

            values = pd.to_numeric(
                dataframe[column],
                errors="coerce"
            )

            for index, value in values.items():

                if pd.notna(value) and value < 0:
                    add_issue(
                        issues,
                        worksheet,
                        index + 2,
                        column,
                        "Value cannot be negative."
                    )


def validate_line_item_totals(sheets_data, issues):
    """Check quantity multiplied by unit price against line total."""

    worksheet = "PO_Line_Items"

    if worksheet not in sheets_data:
        return

    dataframe = sheets_data[worksheet]

    required_columns = [
        "quantity",
        "unit_price",
        "line_total_inr"
    ]

    if not all(
        column in dataframe.columns
        for column in required_columns
    ):
        return

    for index, row in dataframe.iterrows():

        quantity = pd.to_numeric(
            row["quantity"], errors="coerce"
        )

        unit_price = pd.to_numeric(
            row["unit_price"], errors="coerce"
        )

        line_total = pd.to_numeric(
            row["line_total_inr"], errors="coerce"
        )

        if (
            pd.isna(quantity)
            or pd.isna(unit_price)
            or pd.isna(line_total)
        ):
            continue

        expected_total = quantity * unit_price

        if abs(expected_total - line_total) > 0.01:
            add_issue(
                issues,
                worksheet,
                index + 2,
                "line_total_inr",
                (
                    f"Line total mismatch. Expected "
                    f"{expected_total:.2f}, found "
                    f"{line_total:.2f}."
                )
            )


def validate_receipt_quantities(sheets_data, issues):
    """Check that accepted and rejected quantities reconcile."""

    worksheet = "Goods_Receipts"

    if worksheet not in sheets_data:
        return

    dataframe = sheets_data[worksheet]

    required_columns = [
        "received_quantity",
        "accepted_quantity",
        "rejected_quantity"
    ]

    if not all(
        column in dataframe.columns
        for column in required_columns
    ):
        return

    for index, row in dataframe.iterrows():

        received = pd.to_numeric(
            row["received_quantity"], errors="coerce"
        )

        accepted = pd.to_numeric(
            row["accepted_quantity"], errors="coerce"
        )

        rejected = pd.to_numeric(
            row["rejected_quantity"], errors="coerce"
        )

        if (
            pd.isna(received)
            or pd.isna(accepted)
            or pd.isna(rejected)
        ):
            continue

        if abs(accepted + rejected - received) > 0.001:
            add_issue(
                issues,
                worksheet,
                index + 2,
                "accepted_quantity",
                (
                    "Accepted quantity plus rejected quantity "
                    "must equal received quantity."
                )
            )


def validate_inventory_quantities(sheets_data, issues):
    """
    Check that reserved inventory does not exceed available inventory.
    """

    worksheet = "Inventory"

    if worksheet not in sheets_data:
        return

    dataframe = sheets_data[worksheet]

    required_columns = [
        "available_quantity",
        "reserved_quantity"
    ]

    if not all(
        column in dataframe.columns
        for column in required_columns
    ):
        return

    for index, row in dataframe.iterrows():

        available = pd.to_numeric(
            row["available_quantity"], errors="coerce"
        )

        reserved = pd.to_numeric(
            row["reserved_quantity"], errors="coerce"
        )

        if pd.isna(available) or pd.isna(reserved):
            continue

        if reserved > available:
            add_issue(
                issues,
                worksheet,
                index + 2,
                "reserved_quantity",
                "Reserved quantity exceeds available quantity."
            )


def validate_business_rules(sheets_data):
    """Execute all business-rule validation checks."""

    issues = []

    validate_positive_values(sheets_data, issues)
    validate_non_negative_values(sheets_data, issues)
    validate_line_item_totals(sheets_data, issues)
    validate_receipt_quantities(sheets_data, issues)
    validate_inventory_quantities(sheets_data, issues)

    return {
        "total_rules_executed": 5,
        "total_issues": len(issues),
        "status": "Failed" if issues else "Passed",
        "issues": issues
    }
