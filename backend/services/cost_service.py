
import json
from collections import defaultdict
from sqlalchemy import text


def get_imported_records(db, sheet_name):
    """Retrieve all records from an imported worksheet."""

    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = :sheet_name
        """),
        {"sheet_name": sheet_name}
    ).fetchall()

    return [json.loads(row.record_data) for row in results]


def to_number(value):
    """Safely convert values to numbers."""

    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def get_department_cost(db):
    """Calculate procurement spend by department."""

    records = get_imported_records(db, "Purchase_Orders")
    department_spend = defaultdict(float)

    for record in records:
        department = record.get("department") or "Unknown"
        amount = to_number(record.get("amount"))

        department_spend[department] += amount

    return [
        {
            "department": department,
            "spend_inr": round(amount, 2)
        }
        for department, amount in sorted(
            department_spend.items(),
            key=lambda item: item[1],
            reverse=True
        )
    ]


def get_category_cost(db):
    """Calculate product category procurement cost."""

    line_items = get_imported_records(db, "PO_Line_Items")
    products = get_imported_records(db, "Products")

    product_categories = {
        product.get("product_id"): product.get("category") or "Unknown"
        for product in products
    }

    category_spend = defaultdict(float)

    for item in line_items:
        product_id = item.get("product_id")
        category = product_categories.get(product_id, "Unknown")

        amount = to_number(item.get("line_total_inr"))

        category_spend[category] += amount

    return [
        {
            "category": category,
            "spend_inr": round(amount, 2)
        }
        for category, amount in sorted(
            category_spend.items(),
            key=lambda item: item[1],
            reverse=True
        )
    ]


def get_shipping_cost(db):
    """Calculate logistics and shipping expenses."""

    records = get_imported_records(db, "Shipments")

    total_shipping_cost = 0
    carrier_spend = defaultdict(float)

    for record in records:
        cost = to_number(record.get("shipping_cost_inr"))
        carrier = record.get("carrier") or "Unknown"

        total_shipping_cost += cost
        carrier_spend[carrier] += cost

    return {
        "total_shipping_cost_inr": round(total_shipping_cost, 2),
        "shipment_count": len(records),
        "carrier_wise_cost": [
            {
                "carrier": carrier,
                "shipping_cost_inr": round(amount, 2)
            }
            for carrier, amount in sorted(
                carrier_spend.items(),
                key=lambda item: item[1],
                reverse=True
            )
        ]
    }


def get_cost_analysis_overview(db):
    """Return the overall cost analysis."""

    department_cost = get_department_cost(db)
    category_cost = get_category_cost(db)
    shipping_cost = get_shipping_cost(db)

    return {
        "department_wise_cost": department_cost,
        "category_wise_cost": category_cost,
        "shipping_cost_analysis": shipping_cost
    }
