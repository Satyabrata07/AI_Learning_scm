
import json
from collections import defaultdict
from sqlalchemy import text


def get_purchase_order_records(db):
    """Fetch all imported Purchase Order records."""

    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Purchase_Orders'
        """)
    ).fetchall()

    return [json.loads(row.record_data) for row in results]


def get_financial_analytics(db):

    records = get_purchase_order_records(db)

    total_spend_inr = 0
    supplier_spend = defaultdict(float)
    monthly_spend = defaultdict(float)
    currency_spend = defaultdict(float)

    for record in records:

        amount_inr = float(record.get("amount") or 0)
        original_amount = float(record.get("original_amount") or 0)

        supplier = record.get("supplier") or "Unknown"
        currency = record.get("currency") or "Unknown"
        date = record.get("date")

        total_spend_inr += amount_inr

        supplier_spend[supplier] += amount_inr

        currency_spend[currency] += original_amount

        if date:
            month = str(date)[:7]
            monthly_spend[month] += amount_inr

    total_orders = len(records)

    average_po_value = (
        total_spend_inr / total_orders
        if total_orders else 0
    )

    return {
        "total_purchase_orders": total_orders,
        "total_spend_inr": round(total_spend_inr, 2),
        "average_po_value_inr": round(average_po_value, 2),

        "supplier_wise_spend": [
            {
                "supplier": supplier,
                "spend_inr": round(amount, 2)
            }
            for supplier, amount in sorted(
                supplier_spend.items(),
                key=lambda item: item[1],
                reverse=True
            )
        ],

        "monthly_procurement_trend": [
            {
                "month": month,
                "spend_inr": round(amount, 2)
            }
            for month, amount in sorted(monthly_spend.items())
        ],

        "currency_wise_spend": [
            {
                "currency": currency,
                "original_amount": round(amount, 2)
            }
            for currency, amount in sorted(currency_spend.items())
        ]
    }
