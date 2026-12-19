
from sqlalchemy.orm import Session

from services.ingestion.financial_analytics import (
    get_purchase_order_records
)


def get_purchase_orders(db: Session):
    """
    Retrieve all purchase orders from the imported dataset.
    """
    records = get_purchase_order_records(db)
    return records


def get_purchase_order_summary(db: Session):
    """
    Generate a summary of imported purchase orders.
    """
    records = get_purchase_orders(db)

    total_orders = len(records)
    status_summary = {}
    total_value = 0

    for order in records:
        status = order.get("status", "Unknown")

        status_summary[status] = status_summary.get(status, 0) + 1

        amount = order.get("amount", 0) or 0
        total_value += float(amount)

    return {
        "total_orders": total_orders,
        "status_summary": status_summary,
        "total_procurement_value": round(total_value, 2)
    }


def filter_purchase_orders(
    db: Session,
    status: str | None = None,
    supplier: str | None = None,
    department: str | None = None
):
    """
    Filter purchase orders by status, supplier, or department.
    All filters are optional.
    """
    records = get_purchase_orders(db)

    filtered_records = []

    for order in records:

        if status:
            order_status = str(order.get("status", "")).strip().lower()

            if order_status != status.strip().lower():
                continue

        if supplier:
            order_supplier = str(order.get("supplier", "")).strip().lower()

            if supplier.strip().lower() not in order_supplier:
                continue

        if department:
            order_department = str(order.get("department", "")).strip().lower()

            if department.strip().lower() not in order_department:
                continue

        filtered_records.append(order)

    return filtered_records


def get_purchase_order_by_id(db: Session, purchase_order_id: str):
    """
    Retrieve one purchase order using its ID.
    """
    records = get_purchase_orders(db)

    for order in records:
        if str(order.get("id", "")).strip().lower() == purchase_order_id.strip().lower():
            return order

    return None
