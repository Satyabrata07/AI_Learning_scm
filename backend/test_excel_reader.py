
from services.ingestion.excel_reader import read_excel_workbook
from services.ingestion.sheet_detector import detect_worksheets


file_path = "/Users/satyabrata/Downloads/SupplyIQ_Production_Dataset_2026.xlsx"


try:
    # Step 1: Read the Excel workbook
    workbook = read_excel_workbook(file_path)

    print("\nEXCEL WORKBOOK READ SUCCESSFULLY")

    # Step 2: Detect worksheets
    sheets = detect_worksheets(workbook)

    print("\nWORKSHEET DETECTION REPORT")
    print("=" * 60)

    for sheet in sheets:

        print(f"\nWorksheet: {sheet['sheet_name']}")
        print(f"Records: {sheet['record_count']}")
        print(f"Columns: {sheet['column_count']}")
        print(f"Empty: {sheet['empty']}")
        print(f"Column Names: {sheet['columns']}")

    print("\nTOTAL WORKSHEETS:", len(sheets))

except Exception as error:
    print(f"\nERROR: {error}")
