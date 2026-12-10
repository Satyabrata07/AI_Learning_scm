
from fastapi import APIRouter, Depends, HTTPException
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


# GET: Retrieve all Purchase Orders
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


# GET: Retrieve Purchase Order statistics
@router.get("/stats", response_model=PurchaseOrderStats)
def get_purchase_order_stats(db: Session = Depends(get_db)):

    total_orders = purchase_order_service.get_purchase_order_count(db)

    return {
        "total_purchase_orders": total_orders
    }


# POST: Create a new Purchase Order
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


# PUT: Update an existing Purchase Order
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


# DELETE: Delete a Purchase Order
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
