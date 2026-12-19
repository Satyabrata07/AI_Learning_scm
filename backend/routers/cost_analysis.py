
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from services.cost_service import (
    get_department_cost,
    get_category_cost,
    get_shipping_cost,
    get_cost_analysis_overview
)

router = APIRouter(
    prefix="/cost-analysis",
    tags=["Cost Analysis"]
)


@router.get("/overview")
def cost_analysis_overview(db: Session = Depends(get_db)):
    return get_cost_analysis_overview(db)


@router.get("/departments")
def department_cost_analysis(db: Session = Depends(get_db)):
    return get_department_cost(db)


@router.get("/categories")
def category_cost_analysis(db: Session = Depends(get_db)):
    return get_category_cost(db)


@router.get("/shipping")
def shipping_cost_analysis(db: Session = Depends(get_db)):
    return get_shipping_cost(db)
