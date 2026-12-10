
from datetime import date
from pydantic import BaseModel, Field, ConfigDict


# ==========================================
# Schema for creating a Purchase Order
# ==========================================

class PurchaseOrderCreate(BaseModel):

    id: str = Field(min_length=1, max_length=50)
    supplier: str = Field(min_length=1, max_length=150)
    date: date
    amount: float = Field(gt=0)
    status: str = Field(min_length=1, max_length=50)
    notes: str | None = Field(default=None, max_length=1000)


# ==========================================
# Schema for updating a Purchase Order
# ==========================================

class PurchaseOrderUpdate(BaseModel):

    supplier: str = Field(min_length=1, max_length=150)
    date: date
    amount: float = Field(gt=0)
    status: str = Field(min_length=1, max_length=50)
    notes: str | None = Field(default=None, max_length=1000)


# ==========================================
# Schema for returning a Purchase Order
# ==========================================

class PurchaseOrderResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    supplier: str
    date: date
    amount: float
    status: str
    notes: str | None = None


# ==========================================
# Schema for Purchase Order statistics
# ==========================================


class PurchaseOrderStats(BaseModel):

    total_purchase_orders: int
    pending_purchase_orders: int
    approved_purchase_orders: int
    total_procurement_value: float

