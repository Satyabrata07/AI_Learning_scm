
from sqlalchemy import (
    Column,
    String,
    Float,
    Date,
    Integer,
    DateTime,
    JSON,
    UniqueConstraint,
    func
)

from database import Base


class PurchaseOrderDB(Base):
    __tablename__ = "purchase_orders"

    id = Column(String, primary_key=True, index=True)
    supplier = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    notes = Column(String, nullable=True)


class MappingApprovalDB(Base):
    __tablename__ = "mapping_approvals"

    __table_args__ = (
        UniqueConstraint(
            "source_sheet",
            "source_column",
            "target_sheet",
            name="uq_source_mapping"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    source_sheet = Column(String, nullable=False)
    source_column = Column(String, nullable=False)

    target_sheet = Column(String, nullable=False)
    target_column = Column(String, nullable=True)

    confidence_score = Column(Float, nullable=False)
    confidence_level = Column(String, nullable=False)

    status = Column(String, nullable=False, default="suggested")

    reasons = Column(JSON, nullable=True)

    created_at = Column(
        DateTime,
        server_default=func.now()
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )
