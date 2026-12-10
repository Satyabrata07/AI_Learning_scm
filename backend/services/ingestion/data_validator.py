
from datetime import datetime
from decimal import Decimal, InvalidOperation


# Mandatory fields for Purchase Orders
REQUIRED_FIELDS = [
    "PO_Number",
    "Supplier_ID",
    "Order_Date",
    "Quantity",
    "Unit_Price"
]


def is_empty(value):
    return value is None or str(value).strip() == ""


def validate_required_fields(row, row_number):
    issues = []

    for field in REQUIRED_FIELDS:
        if is_empty(row.get(field)):
            issues.append({
                "row": row_number,
                "column": field,
                "severity": "Error",
                "message": f"{field} is mandatory but missing."
            })

    return issues


def validate_duplicate_po(rows):
    issues = []
    seen_po_numbers = {}

    for index, row in enumerate(rows, start=2):
        po_number = row.get("PO_Number")

        if is_empty(po_number):
            continue

        po_number = str(po_number).strip()

        if po_number in seen_po_numbers:
            issues.append({
                "row": index,
                "column": "PO_Number",
                "severity": "Error",
                "message": (
                    f"Duplicate PO number '{po_number}'. "
                    f"First found in row {seen_po_numbers[po_number]}."
                )
            })
        else:
            seen_po_numbers[po_number] = index

    return issues


def validate_dates(row, row_number):
    issues = []

    value = row.get("Order_Date")

    if is_empty(value):
        return issues

    if isinstance(value, datetime):
        return issues

    if isinstance(value, str):
        try:
            datetime.fromisoformat(value.strip())
            return issues
        except ValueError:
            pass

    issues.append({
        "row": row_number,
        "column": "Order_Date",
        "severity": "Error",
        "message": f"Invalid date format: '{value}'."
    })

    return issues


def validate_positive_numbers(row, row_number):
    issues = []

    numeric_fields = ["Quantity", "Unit_Price"]

    for field in numeric_fields:
        value = row.get(field)

        if is_empty(value):
            continue

        try:
            number = Decimal(str(value).strip())

            if not number.is_finite():
                raise InvalidOperation

            if number <= 0:
                issues.append({
                    "row": row_number,
                    "column": field,
                    "severity": "Error",
                    "message": f"{field} must be greater than zero."
                })

        except (InvalidOperation, ValueError):
            issues.append({
                "row": row_number,
                "column": field,
                "severity": "Error",
                "message": f"{field} must contain a valid number."
            })

    return issues


def validate_text_format(row, row_number):
    issues = []

    for field, value in row.items():

        if isinstance(value, str) and value != value.strip():
            issues.append({
                "row": row_number,
                "column": field,
                "severity": "Warning",
                "message": (
                    f"{field} contains unnecessary leading "
                    "or trailing spaces."
                )
            })

    return issues


def validate_purchase_orders(rows):
    """
    Main validation function.

    Input:
        List of dictionaries representing PO records.

    Output:
        Structured validation report.
    """

    all_issues = []

    for row_number, row in enumerate(rows, start=2):

        all_issues.extend(
            validate_required_fields(row, row_number)
        )

        all_issues.extend(
            validate_dates(row, row_number)
        )

        all_issues.extend(
            validate_positive_numbers(row, row_number)
        )

        all_issues.extend(
            validate_text_format(row, row_number)
        )

    all_issues.extend(validate_duplicate_po(rows))

    errors = [
        issue for issue in all_issues
        if issue["severity"] == "Error"
    ]

    warnings = [
        issue for issue in all_issues
        if issue["severity"] == "Warning"
    ]

    return {
        "total_records": len(rows),
        "valid_records": len(rows) - len(
            {issue["row"] for issue in errors}
        ),
        "total_errors": len(errors),
        "total_warnings": len(warnings),
        "status": "Failed" if errors else "Passed",
        "issues": all_issues
    }
