
from services.ingestion.data_type_detector import detect_column_types
from services.ingestion.data_validator import validate_purchase_orders


def generate_data_preview(data, preview_limit=10):
    """
    Generate a structured preview of uploaded data.

    Input:
        data = {
            "PO_Number": ["PO1001", "PO1002"],
            "Supplier_ID": ["SUP001", "SUP002"],
            ...
        }

    Output:
        Preview, data types, validation report and row statuses.
    """

    if not data:
        return {
            "total_records": 0,
            "columns": [],
            "data_types": {},
            "preview_records": [],
            "validation_report": {
                "total_records": 0,
                "valid_records": 0,
                "total_errors": 0,
                "total_warnings": 0,
                "status": "Passed",
                "issues": []
            }
        }

    # Step 1: Detect column names
    columns = list(data.keys())

    # Step 2: Detect data types
    data_types = detect_column_types(data)

    # Step 3: Convert column-based data into row-based records
    total_records = max(
        (len(values) for values in data.values()),
        default=0
    )

    records = []

    for index in range(total_records):
        row = {}

        for column in columns:
            values = data[column]
            row[column] = (
                values[index] if index < len(values) else None
            )

        records.append(row)

    # Step 4: Validate records
    validation_report = validate_purchase_orders(records)

    # Step 5: Identify rows containing errors and warnings
    row_issues = {}

    for issue in validation_report["issues"]:
        row_number = issue["row"]

        if row_number not in row_issues:
            row_issues[row_number] = []

        row_issues[row_number].append(issue)

    # Step 6: Attach validation status to each record
    preview_records = []

    for index, record in enumerate(records, start=2):

        issues = row_issues.get(index, [])

        has_errors = any(
            issue["severity"] == "Error"
            for issue in issues
        )

        has_warnings = any(
            issue["severity"] == "Warning"
            for issue in issues
        )

        if has_errors:
            status = "Invalid"
        elif has_warnings:
            status = "Warning"
        else:
            status = "Valid"

        preview_records.append({
            "row_number": index,
            "data": record,
            "status": status,
            "issues": issues
        })

    # Step 7: Return structured preview
    return {
        "total_records": total_records,
        "columns": columns,
        "data_types": data_types,
        "preview_records": preview_records[:preview_limit],
        "validation_report": validation_report
    }
