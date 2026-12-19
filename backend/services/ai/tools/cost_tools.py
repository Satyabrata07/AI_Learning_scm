
from sqlalchemy.orm import Session

from services.cost_service import (
    get_department_cost,
    get_category_cost,
    get_shipping_cost,
    get_cost_analysis_overview
)


def get_department_cost_tool(db: Session):
    """
    Retrieve procurement spending grouped by department.
    """

    return get_department_cost(db)


def get_category_cost_tool(db: Session):
    """
    Retrieve procurement spending grouped by product category.
    """

    return get_category_cost(db)


def get_shipping_cost_tool(db: Session):
    """
    Retrieve shipping expenses grouped by carrier.
    """

    return get_shipping_cost(db)


def get_cost_analysis_summary(db: Session):
    """
    Retrieve the complete cost analysis overview,
    including department, category and shipping costs.
    """

    return get_cost_analysis_overview(db)
