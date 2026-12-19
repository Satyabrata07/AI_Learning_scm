
import json
import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import get_db
from schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderUpdate,
    PurchaseOrderStats,
)
from services import purchase_order_service


router = APIRouter(
    prefix="/purchase-orders",
    tags=["Purchase Orders"]
)


# ==========================================================
# HELPERS FOR IMPORTED PRODUCTION PURCHASE ORDERS
# ==========================================================

def get_production_records(db: Session):
    """Retrieve imported Purchase Orders from the production dataset."""

    results = db.execute(
        text("""
            SELECT record_key, record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Purchase_Orders'
            ORDER BY record_key
        """)
    ).fetchall()

    records = []

    for row in results:
        record = json.loads(row.record_data)

        original_amount = record.get("original_amount")
        amount = record.get("amount")
        exchange_rate = record.get("exchange_rate_to_inr")

        # The imported amount field is already normalised to INR
        # in the current SupplyIQ dataset.
        amount_inr = amount

        # Fallback only when the normalised amount is unavailable.
        if amount_inr is None and original_amount is not None:
            try:
                amount_inr = float(original_amount) * float(
                    exchange_rate or 1
                )
            except (TypeError, ValueError):
                amount_inr = None

        record["amount_inr"] = amount_inr
        record.setdefault("id", row.record_key)

        records.append(record)

    return records


# ==========================================================
# PRODUCTION PURCHASE ORDER REGISTER
# GET /purchase-orders/production
# ==========================================================

@router.get("/production")
def get_production_purchase_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """
    Return paginated production Purchase Orders.

    Source:
        imported_sheet_records
        sheet_name = Purchase_Orders
    """

    try:
        records = get_production_records(db)

        # STATUS FILTER
        if status:
            records = [
                record for record in records
                if str(record.get("status") or "").lower()
                == status.lower()
            ]

        # SEARCH FILTER
        if search:
            search_text = search.strip().lower()

            searchable_fields = [
                "id",
                "supplier",
                "supplier_id",
                "buyer",
                "department",
                "notes",
            ]

            records = [
                record for record in records
                if any(
                    search_text in str(record.get(field) or "").lower()
                    for field in searchable_fields
                )
            ]

        # SORT BY PO NUMBER
        records.sort(
            key=lambda record: str(record.get("id") or "")
        )

        # PAGINATION
        total = len(records)
        total_pages = max(1, math.ceil(total / page_size))

        start = (page - 1) * page_size
        end = start + page_size

        paginated_records = records[start:end]

        return {
            "items": paginated_records,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve production purchase orders: {str(error)}",
        )


# ==========================================================
# PRODUCTION PURCHASE ORDER STATISTICS
# GET /purchase-orders/production/stats
# ==========================================================

@router.get("/production/stats")
def get_production_purchase_order_stats(
    db: Session = Depends(get_db),
):
    """Return statistics calculated from imported production records."""

    try:
        records = get_production_records(db)

        status_distribution = {}
        currency_distribution = {}

        total_procurement_value_inr = 0.0
        pending_approvals = 0
        completed_orders = 0

        for record in records:
            status = record.get("status") or "Unknown"
            currency = record.get("currency") or "INR"

            status_distribution[status] = (
                status_distribution.get(status, 0) + 1
            )

            currency_distribution[currency] = (
                currency_distribution.get(currency, 0) + 1
            )

            try:
                total_procurement_value_inr += float(
                    record.get("amount_inr") or 0
                )
            except (TypeError, ValueError):
                pass

            if status.lower() in {"pending", "draft"}:
                pending_approvals += 1

            if status.lower() == "completed":
                completed_orders += 1

        return {
            "total_purchase_orders": len(records),
            "total_procurement_value_inr": round(
                total_procurement_value_inr, 2
            ),
            "pending_approvals": pending_approvals,
            "completed_orders": completed_orders,
            "status_distribution": status_distribution,
            "currency_distribution": currency_distribution,
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to calculate production purchase order statistics: {str(error)}",
        )


# ==========================================================
# EXISTING CRUD ENDPOINTS
# These continue using the separate purchase_orders table.
# ==========================================================

# GET: Retrieve all legacy CRUD Purchase Orders

@router.get("")
def get_purchase_orders(db: Session = Depends(get_db)):

    orders = purchase_order_service.get_all_purchase_orders(db)

    return [
        {
            "id": order.id,
            "supplier": order.supplier,
            "date": order.date.strftime("%d %b %Y"),
            "amount": f"${order.amount:,.0f}",
            "status": order.status,
            "notes": order.notes
        }
        for order in orders
    ]


# GET: Retrieve legacy CRUD Purchase Order statistics

@router.get("/stats", response_model=PurchaseOrderStats)
def get_purchase_order_stats(db: Session = Depends(get_db)):

    stats = purchase_order_service.get_purchase_order_stats(db)

    return stats


# POST: Create a new legacy CRUD Purchase Order

@router.post("")
def create_purchase_order(
    order: PurchaseOrderCreate,
    db: Session = Depends(get_db)
):

    new_order = purchase_order_service.create_purchase_order(db, order)

    if new_order is None:
        raise HTTPException(
            status_code=400,
            detail="Purchase Order already exists"
        )

    return {
        "message": "Purchase Order created successfully!",
        "purchase_order": {
            "id": new_order.id,
            "supplier": new_order.supplier,
            "date": new_order.date.strftime("%d %b %Y"),
            "amount": f"${new_order.amount:,.0f}",
            "status": new_order.status,
            "notes": new_order.notes
        }
    }


# PUT: Update an existing legacy CRUD Purchase Order

@router.put("/{order_id}")
def update_purchase_order(
    order_id: str,
    order: PurchaseOrderUpdate,
    db: Session = Depends(get_db)
):

    updated_order = purchase_order_service.update_purchase_order(
        db,
        order_id,
        order
    )

    if updated_order is None:
        raise HTTPException(
            status_code=404,
            detail="Purchase Order not found"
        )

    return {
        "message": "Purchase Order updated successfully!"
    }


# DELETE: Delete a legacy CRUD Purchase Order

@router.delete("/{order_id}")
def delete_purchase_order(
    order_id: str,
    db: Session = Depends(get_db)
):

    deleted_order = purchase_order_service.delete_purchase_order(
        db,
        order_id
    )

    if deleted_order is None:
        raise HTTPException(
            status_code=404,
            detail="Purchase Order not found"
        )

    return {
        "message": "Purchase Order deleted successfully!"
    }
