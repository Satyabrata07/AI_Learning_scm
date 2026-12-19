
from sqlalchemy.orm import Session

from services.shipment_service import (
    get_all_shipments,
    get_shipment_by_id,
    get_shipment_stats
)


def get_shipments(db: Session):
    """
    Retrieve all shipments from the imported dataset.
    """

    result = get_all_shipments(
        db,
        skip=0,
        limit=10000
    )

    return result["shipments"]


def get_shipment_summary(db: Session):
    """
    Retrieve shipment status and delivery performance metrics.
    """

    return get_shipment_stats(db)


def filter_shipments(
    db: Session,
    status: str | None = None,
    delayed_only: bool = False,
    search: str | None = None
):
    """
    Filter shipments by status, delay, or search term.
    """

    result = get_all_shipments(
        db,
        status=status,
        delayed_only=delayed_only,
        search=search,
        skip=0,
        limit=10000
    )

    return result["shipments"]


def get_shipment_by_id_tool(
    db: Session,
    shipment_id: str
):
    """
    Retrieve one shipment using its shipment ID.
    """

    return get_shipment_by_id(db, shipment_id)
