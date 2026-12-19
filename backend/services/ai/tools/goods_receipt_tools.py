
import json
from collections import Counter
from sqlalchemy import text
from sqlalchemy.orm import Session


def get_goods_receipts(db: Session):
    """
    Retrieve all goods receipt records from the imported dataset.
    """
    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Goods_Receipts'
        """)
    ).fetchall()

    return [
        json.loads(row.record_data)
        for row in results
    ]


def get_goods_receipt_summary(db: Session):
    """
    Generate goods receipt statistics and quantity summaries.
    """
    receipts = get_goods_receipts(db)

    total_receipts = len(receipts)

    inspection_summary = Counter()
    warehouse_summary = Counter()

    total_received = 0
    total_accepted = 0
    total_rejected = 0

    for receipt in receipts:
        inspection_status = (
            receipt.get("inspection_status") or "Unknown"
        )
        warehouse = receipt.get("warehouse") or "Unknown"

        inspection_summary[inspection_status] += 1
        warehouse_summary[warehouse] += 1

        total_received += float(
            receipt.get("received_quantity") or 0
        )
        total_accepted += float(
            receipt.get("accepted_quantity") or 0
        )
        total_rejected += float(
            receipt.get("rejected_quantity") or 0
        )

    acceptance_rate = (
        total_accepted / total_received * 100
        if total_received else 0
    )

    rejection_rate = (
        total_rejected / total_received * 100
        if total_received else 0
    )

    return {
        "total_goods_receipts": total_receipts,
        "total_received_quantity": round(total_received, 2),
        "total_accepted_quantity": round(total_accepted, 2),
        "total_rejected_quantity": round(total_rejected, 2),
        "acceptance_rate_percent": round(acceptance_rate, 2),
        "rejection_rate_percent": round(rejection_rate, 2),
        "inspection_status_distribution": dict(inspection_summary),
        "warehouse_distribution": dict(warehouse_summary)
    }


def filter_goods_receipts(
    db: Session,
    inspection_status: str | None = None,
    warehouse: str | None = None,
    po_id: str | None = None,
    shipment_id: str | None = None,
    product_id: str | None = None
):
    """
    Filter goods receipts by inspection status, warehouse,
    purchase order, shipment or product.
    All filters are optional.
    """
    receipts = get_goods_receipts(db)
    filtered_receipts = []

    for receipt in receipts:

        if inspection_status:
            value = str(
                receipt.get("inspection_status", "")
            ).strip().lower()

            if value != inspection_status.strip().lower():
                continue

        if warehouse:
            value = str(
                receipt.get("warehouse", "")
            ).strip().lower()

            if warehouse.strip().lower() not in value:
                continue

        if po_id:
            value = str(receipt.get("po_id", "")).strip().lower()

            if value != po_id.strip().lower():
                continue

        if shipment_id:
            value = str(
                receipt.get("shipment_id", "")
            ).strip().lower()

            if value != shipment_id.strip().lower():
                continue

        if product_id:
            value = str(
                receipt.get("product_id", "")
            ).strip().lower()

            if value != product_id.strip().lower():
                continue

        filtered_receipts.append(receipt)

    return filtered_receipts


def search_goods_receipts(db: Session, search_term: str):
    """
    Search goods receipts by GRN, PO, shipment, line item or product ID.
    """
    receipts = get_goods_receipts(db)
    search_term = search_term.strip().lower()

    if not search_term:
        return []

    searchable_fields = [
        "grn_id",
        "po_id",
        "shipment_id",
        "line_item_id",
        "product_id"
    ]

    results = []

    for receipt in receipts:
        for field in searchable_fields:
            value = str(receipt.get(field, "")).lower()

            if search_term in value:
                results.append(receipt)
                break

    return results


def get_goods_receipt_by_id(db: Session, grn_id: str):
    """
    Retrieve one goods receipt using its unique GRN ID.
    """
    receipts = get_goods_receipts(db)

    for receipt in receipts:
        if (
            str(receipt.get("grn_id", "")).strip().lower()
            == grn_id.strip().lower()
        ):
            return receipt

    return None
