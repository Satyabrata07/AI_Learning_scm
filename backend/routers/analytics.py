
import json

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from services.ingestion.financial_analytics import get_financial_analytics

from database import get_db


router = APIRouter(
    prefix="/analytics",
    tags=["Supply Chain Analytics"]
)


@router.get("/overview")
def get_analytics_overview(db: Session = Depends(get_db)):

    # Retrieve record counts for each worksheet.
    count_results = db.execute(
        text("""
            SELECT sheet_name, COUNT(*) AS total_records
            FROM imported_sheet_records
            GROUP BY sheet_name
        """)
    ).fetchall()

    worksheet_counts = {
        row.sheet_name: row.total_records
        for row in count_results
    }

    # Retrieve Purchase Order records.
    po_results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Purchase_Orders'
        """)
    ).fetchall()

    total_purchase_orders = len(po_results)

    # Calculate Purchase Order status distribution.
    status_distribution = {}

    for row in po_results:
        record = json.loads(row.record_data)

        status = record.get("status") or "Unknown"

        status_distribution[status] = (
            status_distribution.get(status, 0) + 1
        )

    # Calculate total imported records.
    total_records = sum(worksheet_counts.values())

    return {
        "total_records": total_records,
        "total_purchase_orders": total_purchase_orders,
        "total_suppliers": worksheet_counts.get("Suppliers", 0),
        "total_products": worksheet_counts.get("Products", 0),
        "total_shipments": worksheet_counts.get("Shipments", 0),
        "total_inventory_records": worksheet_counts.get("Inventory", 0),
        "purchase_order_status": status_distribution,
        "worksheet_counts": worksheet_counts
    }
@router.get("/financial")
def get_financial_overview(db: Session = Depends(get_db)):
    return get_financial_analytics(db)