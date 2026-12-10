
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pandas as pd


METADATA_SHEETS = {
    "Data_Dictionary",
    "Data_Quality_Checks"
}


def is_empty(value):
    """Safely identify empty Excel and pandas values."""

    if value is None:
        return True

    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass

    return isinstance(value, str) and value.strip() == ""


def is_valid_text(value):
    return isinstance(value, str)


def is_valid_date(value):
    if isinstance(value, (date, datetime)):
        return True

    if isinstance(value, str):
        try:
            datetime.fromisoformat(value.strip())
            return True
        except ValueError:
            return False

    return False


def is_valid_number(value):
    if isinstance(value, bool):
        return False

    try:
        number = Decimal(str(value).strip())
        return number.is_finite()
    except (InvalidOperation, ValueError, TypeError):
        return False


def is_valid_integer(value):
    if isinstance(value, bool):
        return False

    try:
        number = Decimal(str(value).strip())
        return number.is_finite() and (
            number == number.to_integral_value()
        )
    except (InvalidOperation, ValueError, TypeError):
        return False


def validate_value(value, expected_type):
    """Check a cell against its Data Dictionary data type."""

    expected = expected_type.strip().lower()

    if expected.startswith("text"):
        return is_valid_text(value)

    if expected == "date":
        return is_valid_date(value)

    if expected == "whole number":
        return is_valid_integer(value)

    if (
        expected.startswith("number")
        or expected.startswith("currency")
    ):
        return is_valid_number(value)

    # Unknown or unsupported types are not rejected automatically.
    return True


def validate_schema(sheets_data, schema):
    """
    Validate worksheet data against the Data Dictionary.

    Required fields:
        Primary keys and foreign keys.

    Type checks:
        Text, Date, Whole number, Number and Currency.
    """

    report = {
        "total_worksheets_checked": 0,
        "total_records_checked": 0,
        "total_columns_checked": 0,
        "total_errors": 0,
        "status": "Passed",
        "worksheet_results": {},
        "issues": []
    }

    for worksheet, definition in schema.items():

        if worksheet in METADATA_SHEETS:
            continue

        if worksheet not in sheets_data:
            continue

        dataframe = sheets_data[worksheet]

        report["total_worksheets_checked"] += 1
        report["total_records_checked"] += len(dataframe)

        worksheet_issues = []

        for column, column_definition in definition["columns"].items():

            if column not in dataframe.columns:
                worksheet_issues.append({
                    "worksheet": worksheet,
                    "row": None,
                    "column": column,
                    "severity": "Error",
                    "message": "Expected column is missing."
                })
                continue

            report["total_columns_checked"] += 1

            expected_type = column_definition["data_type"]

            is_required = (
                column_definition["is_primary_key"]
                or "foreign key" in
                column_definition["key_type"].lower()
            )

            for row_index, value in enumerate(
                dataframe[column].tolist(),
                start=2
            ):

                if is_empty(value):

                    if is_required:
                        worksheet_issues.append({
                            "worksheet": worksheet,
                            "row": row_index,
                            "column": column,
                            "severity": "Error",
                            "message": (
                                "Required primary/foreign key "
                                "value is missing."
                            )
                        })

                    continue

                if not validate_value(value, expected_type):
                    worksheet_issues.append({
                        "worksheet": worksheet,
                        "row": row_index,
                        "column": column,
                        "severity": "Error",
                        "message": (
                            f"Expected {expected_type}, "
                            f"received {type(value).__name__}: "
                            f"{value}"
                        )
                    })

        report["issues"].extend(worksheet_issues)

        report["worksheet_results"][worksheet] = {
            "total_records": len(dataframe),
            "total_issues": len(worksheet_issues),
            "status": (
                "Failed" if worksheet_issues else "Passed"
            )
        }

    report["total_errors"] = len(report["issues"])

    if report["total_errors"] > 0:
        report["status"] = "Failed"

    return report
