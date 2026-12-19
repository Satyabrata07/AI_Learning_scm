
import json
from collections import Counter
from sqlalchemy import text
from sqlalchemy.orm import Session


def get_products(db: Session):
    """
    Retrieve all product records from the imported dataset.
    """
    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Products'
        """)
    ).fetchall()

    return [
        json.loads(row.record_data)
        for row in results
    ]


def get_product_summary(db: Session):
    """
    Generate product statistics, pricing and lead-time insights.
    """
    products = get_products(db)

    total_products = len(products)

    status_summary = Counter()
    category_summary = Counter()
    subcategory_summary = Counter()

    prices = []
    lead_times = []

    for product in products:
        status = product.get("product_status") or "Unknown"
        category = product.get("category") or "Unknown"
        subcategory = product.get("sub_category") or "Unknown"

        status_summary[status] += 1
        category_summary[category] += 1
        subcategory_summary[subcategory] += 1

        price = product.get("standard_unit_price_inr")
        if price is not None:
            prices.append(float(price))

        lead_time = product.get("lead_time_days")
        if lead_time is not None:
            lead_times.append(float(lead_time))

    average_price = (
        sum(prices) / len(prices)
        if prices else 0
    )

    average_lead_time = (
        sum(lead_times) / len(lead_times)
        if lead_times else 0
    )

    return {
        "total_products": total_products,
        "active_products": status_summary.get("Active", 0),
        "inactive_products": total_products
        - status_summary.get("Active", 0),
        "average_standard_unit_price_inr": round(
            average_price, 2
        ),
        "average_lead_time_days": round(
            average_lead_time, 2
        ),
        "category_distribution": dict(category_summary),
        "subcategory_distribution": dict(subcategory_summary),
        "status_distribution": dict(status_summary)
    }


def filter_products(
    db: Session,
    category: str | None = None,
    sub_category: str | None = None,
    status: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    max_lead_time: int | None = None
):
    """
    Filter products by category, subcategory, status,
    standard unit price or lead time.
    All filters are optional.
    """
    products = get_products(db)
    filtered_products = []

    for product in products:

        if category:
            value = str(
                product.get("category", "")
            ).strip().lower()

            if category.strip().lower() not in value:
                continue

        if sub_category:
            value = str(
                product.get("sub_category", "")
            ).strip().lower()

            if sub_category.strip().lower() not in value:
                continue

        if status:
            value = str(
                product.get("product_status", "")
            ).strip().lower()

            if value != status.strip().lower():
                continue

        price = product.get("standard_unit_price_inr")

        if min_price is not None:
            if price is None or float(price) < min_price:
                continue

        if max_price is not None:
            if price is None or float(price) > max_price:
                continue

        lead_time = product.get("lead_time_days")

        if max_lead_time is not None:
            if lead_time is None or int(lead_time) > max_lead_time:
                continue

        filtered_products.append(product)

    return filtered_products


def search_products(db: Session, search_term: str):
    """
    Search products by ID, name, category or description.
    """
    products = get_products(db)
    search_term = search_term.strip().lower()

    if not search_term:
        return []

    searchable_fields = [
        "product_id",
        "product_name",
        "category",
        "sub_category",
        "description",
        "preferred_supplier_id"
    ]

    results = []

    for product in products:
        for field in searchable_fields:
            value = str(product.get(field, "")).lower()

            if search_term in value:
                results.append(product)
                break

    return results


def get_product_by_id(db: Session, product_id: str):
    """
    Retrieve one product using its unique product ID.
    """
    products = get_products(db)

    for product in products:
        if (
            str(product.get("product_id", "")).strip().lower()
            == product_id.strip().lower()
        ):
            return product

    return None
