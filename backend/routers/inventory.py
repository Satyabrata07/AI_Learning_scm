from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from services.inventory_service import (
    get_all_inventory,
    get_inventory_by_id,
    get_inventory_stats
)

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"]
)


@router.get("")
def list_inventory(
    search: str = None,
    status: str = None,
    warehouse: str = None,
    reorder_only: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    return get_all_inventory(
        db=db,
        search=search,
        status=status,
        warehouse=warehouse,
        reorder_only=reorder_only,
        skip=skip,
        limit=limit
    )


@router.get("/stats")
def inventory_statistics(
    db: Session = Depends(get_db)
):
    return get_inventory_stats(db)


@router.get("/{inventory_id}")
def inventory_details(
    inventory_id: str,
    db: Session = Depends(get_db)
):
    inventory = get_inventory_by_id(db, inventory_id)

    if not inventory:
        raise HTTPException(
            status_code=404,
            detail="Inventory record not found"
        )

    return inventory