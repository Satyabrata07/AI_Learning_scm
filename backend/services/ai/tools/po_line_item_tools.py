
import json
from sqlalchemy import text
from sqlalchemy.orm import Session


def get_po_line_items(db: Session):
    """
    Retrieve all purchase order line items.
    """
    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'PO_Line_Items'
        """)
    ).fetchall()

    return [
        json.loads(row.record_data)
        for row in results
    ]


def get_po_line_item_summary(db: Session):
    """
    Generate purchase order line-item quantity and value statistics.
    """
    items = get_po_line_items(db)

    total_items = len(items)
    total_ordered = 0
    total_received = 0
    total_pending = 0
    total_value = 0

    pending_items = 0
    fully_received_items = 0

    for item in items:
        quantity = float(item.get("quantity") or 0)
        received = float(item.get("received_quantity") or 0)
        pending = float(item.get("pending_quantity") or 0)
        line_total = float(item.get("line_total_inr") or 0)

        total_ordered += quantity
        total_received += received
        total_pending += pending
        total_value += line_total

        if pending > 0:
            pending_items += 1
        else:
            fully_received_items += 1

    fulfillment_rate = (
        total_received / total_ordered * 100
        if total_ordered else 0
    )

    return {
        "total_line_items": total_items,
        "total_ordered_quantity": round(total_ordered, 2),
        "total_received_quantity": round(total_received, 2),
        "total_pending_quantity": round(total_pending, 2),
        "total_line_value_inr": round(total_value, 2),
        "pending_line_items": pending_items,
        "fully_received_line_items": fully_received_items,
        "quantity_fulfillment_rate_percent": round(
            fulfillment_rate, 2
        )
    }


def filter_po_line_items(
    db: Session,
    po_id: str | None = None,
    product_id: str | None = None,
    pending_only: bool = False,
    min_value: float | None = None,
    max_value: float | None = None
):
    """
    Filter line items by purchase order, product,
    pending quantity or line value.
    All filters are optional.
    """
    items = get_po_line_items(db)
    filtered_items = []

    for item in items:

        if po_id:
            value = str(item.get("po_id", "")).strip().lower()

            if value != po_id.strip().lower():
                continue

        if product_id:
            value = str(
                item.get("product_id", "")
            ).strip().lower()

            if value != product_id.strip().lower():
                continue

        pending = float(item.get("pending_quantity") or 0)

        if pending_only and pending <= 0:
            continue

        line_value = float(item.get("line_total_inr") or 0)

        if min_value is not None and line_value < min_value:
            continue

        if max_value is not None and line_value > max_value:
            continue

        filtered_items.append(item)

    return filtered_items


def search_po_line_items(db: Session, search_term: str):
    """
    Search line items by line-item ID, PO ID, product ID or product name.
    """
    items = get_po_line_items(db)
    search_term = search_term.strip().lower()

    if not search_term:
        return []

    searchable_fields = [
        "line_item_id",
        "po_id",
        "product_id",
        "product_name"
    ]

    results = []

    for item in items:
        for field in searchable_fields:
            value = str(item.get(field, "")).lower()

            if search_term in value:
                results.append(item)
                break

    return results


def get_po_line_item_by_id(db: Session, line_item_id: str):
    """
    Retrieve one purchase order line item by its unique ID.
    """
    items = get_po_line_items(db)

    for item in items:
        if (
            str(item.get("line_item_id", "")).strip().lower()
            == line_item_id.strip().lower()
        ):
            return item

    return None
