
def detect_worksheets(workbook):
    """
    Detects all worksheets in an Excel workbook.

    Args:
        workbook: Dictionary returned by excel_reader.

    Returns:
        List of worksheet information.
    """

    sheet_summary = []

    for sheet_name, dataframe in workbook.items():

        sheet_info = {
            "sheet_name": sheet_name,
            "record_count": len(dataframe),
            "column_count": len(dataframe.columns),
            "columns": list(dataframe.columns),
            "empty": dataframe.empty
        }

        sheet_summary.append(sheet_info)

    return sheet_summary
