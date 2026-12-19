
from sqlalchemy.orm import Session

from services.inventory_service import (
    get_all_inventory,
    get_inventory_by_id,
    get_inventory_stats
)


def get_inventory(db: Session):
    """
    Retrieve all inventory records from the imported dataset.
    """

    result = get_all_inventory(
        db,
        skip=0,
        limit=10000
    )

    return result["inventory"]


def get_inventory_summary(db: Session):
    """
    Retrieve inventory quantities, stock status,
    reorder information and warehouse distribution.
    """

    return get_inventory_stats(db)


def filter_inventory(
    db: Session,
    status: str | None = None,
    warehouse: str | None = None,
    reorder_only: bool = False,
    search: str | None = None
):
    """
    Filter inventory by stock status, warehouse,
    reorder requirement or search term.
    """

    result = get_all_inventory(
        db,
        status=status,
        warehouse=warehouse,
        reorder_only=reorder_only,
        search=search,
        skip=0,
        limit=10000
    )

    return result["inventory"]


def get_inventory_by_id_tool(
    db: Session,
    inventory_id: str
):
    """
    Retrieve one inventory record using its inventory ID.
    """

    return get_inventory_by_id(db, inventory_id)
