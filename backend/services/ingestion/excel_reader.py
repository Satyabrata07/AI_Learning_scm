
import pandas as pd
from pathlib import Path


def read_excel_workbook(file_path: str):
    """
    Reads all worksheets from an Excel workbook.

    Args:
        file_path: Location of the Excel file.

    Returns:
        A dictionary containing worksheet names and their data.
    """

    path = Path(file_path)

    # Check whether the file exists
    if not path.exists():
        raise FileNotFoundError(
            f"Excel file not found: {file_path}"
        )

    # Check whether the file is an Excel workbook
    if path.suffix.lower() != ".xlsx":
        raise ValueError(
            "Only .xlsx Excel files are supported."
        )

    # Read all worksheets
    workbook = pd.read_excel(
        path,
        sheet_name=None,
        engine="openpyxl"
    )

    return workbook
