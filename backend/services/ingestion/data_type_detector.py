
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def is_empty(value):
    """Check whether a cell is empty."""
    return value is None or str(value).strip() == ""


def is_boolean(value):
    """Check whether a value represents a Boolean."""
    if isinstance(value, bool):
        return True

    return str(value).strip().lower() in {
        "true", "false", "yes", "no", "1", "0"
    }


def is_date(value):
    """Check whether a value represents a date."""
    if isinstance(value, (date, datetime)):
        return True

    if not isinstance(value, str):
        return False

    value = value.strip()

    formats = [
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
        "%d-%b-%Y",
    ]

    for fmt in formats:
        try:
            datetime.strptime(value, fmt)
            return True
        except ValueError:
            continue

    return False


def is_integer(value):
    """Check whether a value is an integer."""
    if isinstance(value, bool):
        return False

    if isinstance(value, int):
        return True

    if isinstance(value, float):
        return value.is_integer()

    if isinstance(value, str):
        try:
            number = Decimal(value.strip())
            return number == number.to_integral_value()
        except (InvalidOperation, ValueError):
            return False

    return False


def is_decimal(value):
    """Check whether a value is a decimal number."""
    if isinstance(value, bool):
        return False

    try:
        number = Decimal(str(value).strip())
        return number.is_finite() and number != number.to_integral_value()
    except (InvalidOperation, ValueError):
        return False


def detect_column_type(values):
    """
    Detect the most appropriate data type for a column.
    Empty values are ignored.
    """

    non_empty_values = [
        value for value in values if not is_empty(value)
    ]

    if not non_empty_values:
        return "Unknown"

    if all(is_boolean(value) for value in non_empty_values):
        return "Boolean"

    if all(is_date(value) for value in non_empty_values):
        return "Date"

    if all(is_integer(value) for value in non_empty_values):
        return "Integer"

    if all(
        is_integer(value) or is_decimal(value)
        for value in non_empty_values
    ):
        return "Decimal"

    return "String"


def detect_column_types(data):
    """
    Detect data types for multiple columns.

    Input:
        {
            "Quantity": [10, 20, 30],
            "Price": [100.50, 200.75, 300.25]
        }
    """

    results = {}

    for column_name, values in data.items():
        results[column_name] = detect_column_type(values)

    return results
