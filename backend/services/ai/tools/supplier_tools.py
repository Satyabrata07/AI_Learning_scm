
import json
from collections import Counter
from sqlalchemy import text
from sqlalchemy.orm import Session

from services.ingestion.financial_analytics import (
    get_financial_analytics
)


def get_suppliers(db: Session):
    """
    Retrieve all supplier records from the imported dataset.
    """
    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Suppliers'
        """)
    ).fetchall()

    return [
        json.loads(row.record_data)
        for row in results
    ]


def get_supplier_summary(db: Session):
    """
    Generate supplier statistics and procurement spending insights.
    """
    suppliers = get_suppliers(db)

    total_suppliers = len(suppliers)

    status_summary = Counter()
    category_summary = Counter()
    country_summary = Counter()

    ratings = []

    for supplier in suppliers:
        status = supplier.get("supplier_status") or "Unknown"
        category = supplier.get("supplier_category") or "Unknown"
        country = supplier.get("country") or "Unknown"

        status_summary[status] += 1
        category_summary[category] += 1
        country_summary[country] += 1

        rating = supplier.get("rating")

        if rating is not None:
            ratings.append(float(rating))

    average_rating = (
        sum(ratings) / len(ratings)
        if ratings else 0
    )

    financial_data = get_financial_analytics(db)

    supplier_spend = financial_data.get(
        "supplier_wise_spend", []
    )

    return {
        "total_suppliers": total_suppliers,
        "active_suppliers": status_summary.get("Active", 0),
        "inactive_suppliers": total_suppliers
        - status_summary.get("Active", 0),
        "average_supplier_rating": round(average_rating, 2),
        "status_distribution": dict(status_summary),
        "category_distribution": dict(category_summary),
        "country_distribution": dict(country_summary),
        "top_suppliers_by_spend": supplier_spend[:10]
    }


def filter_suppliers(
    db: Session,
    category: str | None = None,
    country: str | None = None,
    status: str | None = None,
    min_rating: float | None = None,
    max_rating: float | None = None
):
    """
    Filter suppliers by category, country, status or rating.
    All filters are optional.
    """
    suppliers = get_suppliers(db)
    filtered_suppliers = []

    for supplier in suppliers:

        if category:
            value = str(
                supplier.get("supplier_category", "")
            ).strip().lower()

            if category.strip().lower() not in value:
                continue

        if country:
            value = str(
                supplier.get("country", "")
            ).strip().lower()

            if country.strip().lower() not in value:
                continue

        if status:
            value = str(
                supplier.get("supplier_status", "")
            ).strip().lower()

            if value != status.strip().lower():
                continue

        rating = supplier.get("rating")

        if min_rating is not None:
            if rating is None or float(rating) < min_rating:
                continue

        if max_rating is not None:
            if rating is None or float(rating) > max_rating:
                continue

        filtered_suppliers.append(supplier)

    return filtered_suppliers


def search_suppliers(db: Session, search_term: str):
    """
    Search suppliers by name, ID, location or contact details.
    """
    suppliers = get_suppliers(db)
    search_term = search_term.strip().lower()

    if not search_term:
        return []

    searchable_fields = [
        "supplier_id",
        "supplier_name",
        "country",
        "city",
        "contact_person",
        "email",
        "phone",
        "supplier_category"
    ]

    results = []

    for supplier in suppliers:
        for field in searchable_fields:
            value = str(supplier.get(field, "")).lower()

            if search_term in value:
                results.append(supplier)
                break

    return results


def get_supplier_by_id(db: Session, supplier_id: str):
    """
    Retrieve one supplier using its unique supplier ID.
    """
    suppliers = get_suppliers(db)

    for supplier in suppliers:
        if (
            str(supplier.get("supplier_id", "")).strip().lower()
            == supplier_id.strip().lower()
        ):
            return supplier

    return None
