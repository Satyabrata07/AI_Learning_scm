
import sys

from services.ingestion.mapping_service import (
    generate_upload_mapping_suggestions
)


if len(sys.argv) < 2:
    print(
        "Usage: python backend/test_mapping_service.py "
        "<excel_file_path>"
    )
    sys.exit(1)


file_path = sys.argv[1]

try:
    result = generate_upload_mapping_suggestions(file_path)

    print("\nSUPPLYIQ UPLOAD MAPPING RESULTS")
    print("=" * 65)

    print("File:", result["file_name"])
    print(
        "Worksheets processed:",
        result["total_worksheets_processed"]
    )

    for sheet in result["worksheets"]:

        print("\nSOURCE WORKSHEET:", sheet["source_sheet"])
        print("TARGET WORKSHEET:", sheet["target_sheet"])
        print("Status:", sheet["status"])

        for source, mapping in sheet["suggestions"].items():

            print(f"\n  {source}")
            print("  Target:", mapping["target_column"])
            print(
                "  Confidence:",
                mapping["confidence_score"]
            )
            print("  Level:", mapping["confidence_level"])
            print("  Status:", mapping["status"])

    print("\nMAPPING SERVICE TEST COMPLETED")

except Exception as error:
    print("\nMAPPING SERVICE TEST FAILED")
    print("Error:", str(error))
    raise
