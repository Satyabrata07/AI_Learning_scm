
from sqlalchemy import Column, String, Float, Date

from database import Base


class PurchaseOrderDB(Base):
    __tablename__ = "purchase_orders"

    id = Column(String, primary_key=True, index=True)
    supplier = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    notes = Column(String, nullable=True)
