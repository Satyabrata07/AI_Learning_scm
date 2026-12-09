
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import date

from database import engine, Base, get_db
import models


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI
app = FastAPI(
    title="SupplyIQ API",
    description="Supply Chain Management API",
    version="1.0.0"
)


# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic model for incoming Purchase Order data
class PurchaseOrder(BaseModel):
    id: str
    supplier: str
    date: date
    amount: float
    status: str


# GET: Retrieve Purchase Order statistics
@app.get("/purchase-orders/stats")
def get_purchase_order_stats(db: Session = Depends(get_db)):

    total_orders = db.query(models.PurchaseOrderDB).count()

    return {
        "total_purchase_orders": total_orders
    }

# GET: Retrieve all Purchase Orders
@app.get("/purchase-orders")
def get_purchase_orders(db: Session = Depends(get_db)):

    orders = db.query(models.PurchaseOrderDB).all()

    return [
        {
            "id": order.id,
            "supplier": order.supplier,
            "date": order.date.strftime("%d %b %Y"),
            "amount": f"${order.amount:,.0f}",
            "status": order.status
        }
        for order in orders
    ]


# GET: Count total Purchase Orders
@app.get("/purchase-orders/count")
def get_purchase_order_count(db: Session = Depends(get_db)):

    total_orders = db.query(models.PurchaseOrderDB).count()

    return {
        "total_purchase_orders": total_orders
    }

# POST: Create a new Purchase Order
@app.post("/purchase-orders")
def create_purchase_order(
    order: PurchaseOrder,
    db: Session = Depends(get_db)
):

    existing_order = db.query(models.PurchaseOrderDB).filter(
        models.PurchaseOrderDB.id == order.id
    ).first()

    if existing_order:
        raise HTTPException(
            status_code=400,
            detail="Purchase Order already exists"
        )

    new_order = models.PurchaseOrderDB(
        id=order.id,
        supplier=order.supplier,
        date=order.date,
        amount=order.amount,
        status=order.status
    )

    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return {
        "message": "Purchase Order created successfully!",
        "purchase_order": order
    }


# PUT: Update an existing Purchase Order
@app.put("/purchase-orders/{order_id}")
def update_purchase_order(
    order_id: str,
    order: PurchaseOrder,
    db: Session = Depends(get_db)
):

    existing_order = db.query(models.PurchaseOrderDB).filter(
        models.PurchaseOrderDB.id == order_id
    ).first()

    if not existing_order:
        raise HTTPException(
            status_code=404,
            detail="Purchase Order not found"
        )

    if order.id != order_id:
        raise HTTPException(
            status_code=400,
            detail="Purchase Order ID cannot be changed"
        )

    existing_order.supplier = order.supplier
    existing_order.date = order.date
    existing_order.amount = order.amount
    existing_order.status = order.status

    db.commit()
    db.refresh(existing_order)

    return {
        "message": "Purchase Order updated successfully!"
    }


# DELETE: Delete a Purchase Order
@app.delete("/purchase-orders/{order_id}")
def delete_purchase_order(
    order_id: str,
    db: Session = Depends(get_db)
):

    existing_order = db.query(models.PurchaseOrderDB).filter(
        models.PurchaseOrderDB.id == order_id
    ).first()

    if not existing_order:
        raise HTTPException(
            status_code=404,
            detail="Purchase Order not found"
        )

    db.delete(existing_order)
    db.commit()

    return {
        "message": "Purchase Order deleted successfully!"
    }


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Hello, AI World!",
        "status": "Backend is working successfully"
    }


# Greeting endpoint
@app.get("/greet")
def greet(name: str):
    return {
        "message": f"Hello, {name}!",
        "status": "success"
    }
