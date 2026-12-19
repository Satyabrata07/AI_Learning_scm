
from database import SessionLocal

from services.ai.tool_registry import (
    TOOL_REGISTRY,
    execute_tool
)


db = SessionLocal()

try:
    print("REGISTERED TOOLS:", len(TOOL_REGISTRY))

    # Test 1: Valid arguments
    print("\nTEST 1: VALID ARGUMENTS")

    result = execute_tool(
        db,
        "get_supplier_performance",
        {
            "supplier_id": "SUP-0001",
            "as_of_date": "2026-12-19"
        }
    )

    assert result["supplier_id"] == "SUP-0001"
    print("PASS: Valid supplier analysis executed.")

    # Test 2: Missing required argument
    print("\nTEST 2: MISSING REQUIRED ARGUMENT")

    try:
        execute_tool(
            db,
            "get_purchase_order_by_id",
            {}
        )
        print("FAIL: Missing argument was accepted.")

    except ValueError as error:
        print("PASS: Request blocked.")
        print("Reason:", error)

    # Test 3: Wrong argument type
    print("\nTEST 3: WRONG ARGUMENT TYPE")

    try:
        execute_tool(
            db,
            "get_supplier_performance",
            {"supplier_id": 123}
        )
        print("FAIL: Wrong type was accepted.")

    except ValueError as error:
        print("PASS: Request blocked.")
        print("Reason:", error)

    # Test 4: Unexpected argument
    print("\nTEST 4: UNEXPECTED ARGUMENT")

    try:
        execute_tool(
            db,
            "get_supplier_performance",
            {
                "supplier_id": "SUP-0001",
                "unknown": "test"
            }
        )
        print("FAIL: Unexpected argument was accepted.")

    except ValueError as error:
        print("PASS: Request blocked.")
        print("Reason:", error)

    # Test 5: Unregistered tool
    print("\nTEST 5: UNREGISTERED TOOL")

    try:
        execute_tool(
            db,
            "delete_all_records",
            {}
        )
        print("FAIL: Unregistered tool was accepted.")

    except ValueError as error:
        print("PASS: Request blocked.")
        print("Reason:", error)

finally:
    db.close()

print("\nVALIDATION TESTS COMPLETED.")
