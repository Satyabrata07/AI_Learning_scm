
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from services import shipment_service


router = APIRouter(
    prefix="/shipments",
    tags=["Shipments Management"]
)


@router.get("")
def get_shipments(
    search: str = None,
    status: str = None,
    delayed_only: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    return shipment_service.get_all_shipments(
        db=db,
        search=search,
        status=status,
        delayed_only=delayed_only,
        skip=skip,
        limit=limit
    )


@router.get("/stats")
def get_shipment_statistics(
    db: Session = Depends(get_db)
):
    return shipment_service.get_shipment_stats(db)


@router.get("/{shipment_id}")
def get_shipment_details(
    shipment_id: str,
    db: Session = Depends(get_db)
):
    shipment = shipment_service.get_shipment_by_id(
        db,
        shipment_id
    )

    if shipment is None:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found"
        )

    return shipment
