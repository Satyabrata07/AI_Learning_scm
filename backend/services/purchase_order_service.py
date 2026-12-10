
from sqlalchemy.orm import Session

from models import PurchaseOrderDB
from schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderUpdate,
)


# ==========================================
# GET: Retrieve all Purchase Orders
# ==========================================

def get_all_purchase_orders(db: Session):

    return db.query(PurchaseOrderDB).all()


# ==========================================
# GET: Retrieve total Purchase Order count
# ==========================================

def get_purchase_order_count(db: Session):

    return db.query(PurchaseOrderDB).count()


# ==========================================
# POST: Create a Purchase Order
# ==========================================

def create_purchase_order(
    db: Session,
    order: PurchaseOrderCreate
):

    # Check whether the Purchase Order already exists
    existing_order = db.query(PurchaseOrderDB).filter(
        PurchaseOrderDB.id == order.id
    ).first()

    if existing_order:
        return None

    # Create new Purchase Order
    new_order = PurchaseOrderDB(
        id=order.id,
        supplier=order.supplier,
        date=order.date,
        amount=order.amount,
        status=order.status,
        notes=order.notes
    )

    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return new_order


# ==========================================
# PUT: Update an existing Purchase Order
# ==========================================

def update_purchase_order(
    db: Session,
    order_id: str,
    order: PurchaseOrderUpdate
):

    # Find existing Purchase Order
    existing_order = db.query(PurchaseOrderDB).filter(
        PurchaseOrderDB.id == order_id
    ).first()

    if not existing_order:
        return None

    # Update Purchase Order details
    existing_order.supplier = order.supplier
    existing_order.date = order.date
    existing_order.amount = order.amount
    existing_order.status = order.status
    existing_order.notes = order.notes

    db.commit()
    db.refresh(existing_order)

    return existing_order


# ==========================================
# DELETE: Delete a Purchase Order
# ==========================================

def delete_purchase_order(
    db: Session,
    order_id: str
):

    # Find existing Purchase Order
    existing_order = db.query(PurchaseOrderDB).filter(
        PurchaseOrderDB.id == order_id
    ).first()

    if not existing_order:
        return None

    db.delete(existing_order)
    db.commit()

    return existing_order
