
import json
from collections import Counter, defaultdict

from sqlalchemy import text
from sqlalchemy.orm import Session
from datetime import date, datetime

from services.ai.tools.purchase_order_tools import get_purchase_orders
from services.ai.tools.shipment_tools import get_shipments
from services.ai.tools.inventory_tools import get_inventory
from services.ai.tools.supplier_tools import get_suppliers
from services.ai.tools.product_tools import get_products
from services.ai.tools.goods_receipt_tools import get_goods_receipts
from services.ai.tools.po_line_item_tools import get_po_line_items


def _number(value):
    """Safely convert a value to a number."""
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _matches_id(record, field, requested_id):
    """Compare IDs without case sensitivity."""
    if not requested_id:
        return True

    return (
        str(record.get(field, "")).strip().lower()
        == requested_id.strip().lower()
    )


# ============================================================
# 1. PURCHASE ORDER LIFECYCLE ANALYSIS
# ============================================================

def get_purchase_order_lifecycle(db: Session, po_id: str | None = None):
    """
    Connect purchase orders, shipments and goods receipts.

    If po_id is supplied, return the complete lifecycle of
    that purchase order.

    Otherwise, return a summary across all purchase orders.
    """
    purchase_orders = get_purchase_orders(db)
    shipments = get_shipments(db)
    receipts = get_goods_receipts(db)

    if po_id:
        purchase_order = next(
            (
                order for order in purchase_orders
                if _matches_id(order, "id", po_id)
            ),
            None
        )

        if not purchase_order:
            return {
                "found": False,
                "purchase_order_id": po_id,
                "message": "Purchase order not found."
            }

        related_shipments = [
            shipment for shipment in shipments
            if _matches_id(shipment, "po_id", po_id)
        ]

        related_receipts = [
            receipt for receipt in receipts
            if _matches_id(receipt, "po_id", po_id)
        ]

        received_quantity = sum(
            _number(receipt.get("received_quantity"))
            for receipt in related_receipts
        )

        accepted_quantity = sum(
            _number(receipt.get("accepted_quantity"))
            for receipt in related_receipts
        )

        rejected_quantity = sum(
            _number(receipt.get("rejected_quantity"))
            for receipt in related_receipts
        )

        return {
            "found": True,
            "purchase_order": purchase_order,
            "shipment_count": len(related_shipments),
            "shipments": related_shipments,
            "goods_receipt_count": len(related_receipts),
            "goods_receipts": related_receipts,
            "total_received_quantity": round(received_quantity, 2),
            "total_accepted_quantity": round(accepted_quantity, 2),
            "total_rejected_quantity": round(rejected_quantity, 2)
        }

    shipment_counts = Counter(
        shipment.get("po_id")
        for shipment in shipments
        if shipment.get("po_id")
    )

    receipt_counts = Counter(
        receipt.get("po_id")
        for receipt in receipts
        if receipt.get("po_id")
    )

    orders_with_shipments = sum(
        1 for order in purchase_orders
        if shipment_counts.get(order.get("id"), 0) > 0
    )

    orders_with_receipts = sum(
        1 for order in purchase_orders
        if receipt_counts.get(order.get("id"), 0) > 0
    )

    return {
        "total_purchase_orders": len(purchase_orders),
        "total_shipments": len(shipments),
        "total_goods_receipts": len(receipts),
        "orders_with_shipments": orders_with_shipments,
        "orders_without_shipments": (
            len(purchase_orders) - orders_with_shipments
        ),
        "orders_with_goods_receipts": orders_with_receipts,
        "orders_without_goods_receipts": (
            len(purchase_orders) - orders_with_receipts
        )
    }


# ============================================================
# 2. SUPPLIER PERFORMANCE ANALYSIS
# ============================================================


def get_supplier_performance(
    db: Session,
    supplier_id: str | None = None,
    as_of_date: str | None = None
):
    """
    Combine supplier details, purchase-order spending
    and shipment performance.

    Delivery performance is calculated using expected and
    actual delivery dates, independently of shipment status.

    as_of_date can be supplied as YYYY-MM-DD for reproducible
    overdue calculations. Defaults to today's date.
    """

    def parse_shipment_date(value):
        if not value:
            return None

        try:
            if isinstance(value, datetime):
                return value.date()

            if isinstance(value, date):
                return value

            return date.fromisoformat(str(value).strip()[:10])

        except (ValueError, TypeError):
            return None

    reference_date = (
        date.fromisoformat(as_of_date)
        if as_of_date
        else date.today()
    )

    suppliers = get_suppliers(db)
    purchase_orders = get_purchase_orders(db)
    shipments = get_shipments(db)

    if supplier_id:
        suppliers = [
            supplier for supplier in suppliers
            if _matches_id(supplier, "supplier_id", supplier_id)
        ]

    results = []

    for supplier in suppliers:
        current_id = supplier.get("supplier_id")

        supplier_orders = [
            order for order in purchase_orders
            if str(order.get("supplier_id", "")).strip().lower()
            == str(current_id).strip().lower()
        ]

        supplier_shipments = [
            shipment for shipment in shipments
            if str(shipment.get("supplier_id", "")).strip().lower()
            == str(current_id).strip().lower()
        ]

        total_spend = sum(
            _number(order.get("amount"))
            for order in supplier_orders
        )

        order_statuses = Counter(
            order.get("status") or "Unknown"
            for order in supplier_orders
        )

        shipment_statuses = Counter(
            shipment.get("shipment_status") or "Unknown"
            for shipment in supplier_shipments
        )

        # Keep the recorded Delayed status separate
        # from date-based delivery performance.
        delayed_status_shipments = shipment_statuses.get("Delayed", 0)

        delivered_on_time = 0
        delivered_late = 0
        overdue_not_delivered = 0
        not_yet_overdue = 0
        delivered_without_expected_date = 0
        pending_without_expected_date = 0

        for shipment in supplier_shipments:
            expected_date = parse_shipment_date(
                shipment.get("expected_delivery_date")
            )

            actual_date = parse_shipment_date(
                shipment.get("actual_delivery_date")
            )

            if actual_date and expected_date:
                if actual_date <= expected_date:
                    delivered_on_time += 1
                else:
                    delivered_late += 1

            elif actual_date and not expected_date:
                delivered_without_expected_date += 1

            elif not actual_date and expected_date:
                if expected_date < reference_date:
                    overdue_not_delivered += 1
                else:
                    not_yet_overdue += 1

            else:
                pending_without_expected_date += 1

        completed_delivery_count = (
            delivered_on_time + delivered_late
        )

        on_time_delivery_rate = (
            round(
                (delivered_on_time / completed_delivery_count) * 100,
                2
            )
            if completed_delivery_count > 0
            else None
        )

        results.append({
            "supplier_id": current_id,
            "supplier_name": supplier.get("supplier_name"),
            "supplier_status": supplier.get("supplier_status"),
            "supplier_category": supplier.get("supplier_category"),
            "country": supplier.get("country"),
            "rating": supplier.get("rating"),

            "purchase_order_count": len(supplier_orders),
            "total_procurement_spend_inr": round(total_spend, 2),
            "purchase_order_status_distribution": dict(order_statuses),

            "shipment_count": len(supplier_shipments),
            "shipment_status_distribution": dict(shipment_statuses),

            # Status-based metric: not a delivery-date KPI.
            "delayed_status_shipments": delayed_status_shipments,

            # Date-based delivery performance.
            "delivery_performance": {
                "as_of_date": reference_date.isoformat(),
                "delivered_on_time": delivered_on_time,
                "delivered_late": delivered_late,
                "overdue_not_delivered": overdue_not_delivered,
                "not_yet_overdue": not_yet_overdue,
                "delivered_without_expected_date": delivered_without_expected_date,
                "pending_without_expected_date": pending_without_expected_date,
                "completed_delivery_count": completed_delivery_count,
                "on_time_delivery_rate_pct": on_time_delivery_rate,
                "on_time_rate_denominator": (
                    "Delivered shipments with both valid actual "
                    "and expected delivery dates"
                )
            }
        })

    results.sort(
        key=lambda item: item["total_procurement_spend_inr"],
        reverse=True
    )

    if supplier_id:
        return results[0] if results else None

    return {
        "total_suppliers_analysed": len(results),
        "suppliers": results
    }



# ============================================================
# 3. PRODUCT PROCUREMENT ANALYSIS
# ============================================================

def get_product_procurement_analysis(
    db: Session,
    product_id: str | None = None
):
    """
    Combine product catalogue information, PO line items
    and goods receipts.
    """
    products = get_products(db)
    line_items = get_po_line_items(db)
    receipts = get_goods_receipts(db)

    if product_id:
        products = [
            product for product in products
            if _matches_id(product, "product_id", product_id)
        ]

    results = []

    for product in products:
        current_id = product.get("product_id")

        product_lines = [
            item for item in line_items
            if _matches_id(item, "product_id", current_id)
        ]

        product_receipts = [
            receipt for receipt in receipts
            if _matches_id(receipt, "product_id", current_id)
        ]

        ordered_quantity = sum(
            _number(item.get("quantity"))
            for item in product_lines
        )

        line_received_quantity = sum(
            _number(item.get("received_quantity"))
            for item in product_lines
        )

        pending_quantity = sum(
            _number(item.get("pending_quantity"))
            for item in product_lines
        )

        procurement_value = sum(
            _number(item.get("line_total_inr"))
            for item in product_lines
        )

        receipt_quantity = sum(
            _number(receipt.get("received_quantity"))
            for receipt in product_receipts
        )

        accepted_quantity = sum(
            _number(receipt.get("accepted_quantity"))
            for receipt in product_receipts
        )

        rejected_quantity = sum(
            _number(receipt.get("rejected_quantity"))
            for receipt in product_receipts
        )

        results.append({
            "product_id": current_id,
            "product_name": product.get("product_name"),
            "category": product.get("category"),
            "product_status": product.get("product_status"),
            "preferred_supplier_id": product.get(
                "preferred_supplier_id"
            ),
            "purchase_order_line_count": len(product_lines),
            "ordered_quantity": round(ordered_quantity, 2),
            "line_item_received_quantity": round(
                line_received_quantity, 2
            ),
            "pending_quantity": round(pending_quantity, 2),
            "procurement_value_inr": round(procurement_value, 2),
            "goods_receipt_count": len(product_receipts),
            "goods_receipt_received_quantity": round(
                receipt_quantity, 2
            ),
            "accepted_quantity": round(accepted_quantity, 2),
            "rejected_quantity": round(rejected_quantity, 2)
        })

    results.sort(
        key=lambda item: item["procurement_value_inr"],
        reverse=True
    )

    if product_id:
        return results[0] if results else None

    return {
        "total_products_analysed": len(results),
        "products": results
    }


# ============================================================
# 4. WAREHOUSE OPERATIONS ANALYSIS
# ============================================================

def get_warehouse_operations(
    db: Session,
    warehouse: str | None = None
):
    """
    Combine inventory balances and goods receipt activity
    by warehouse.
    """
    inventory = get_inventory(db)
    receipts = get_goods_receipts(db)

    warehouse_names = set()

    for item in inventory:
        if item.get("warehouse"):
            warehouse_names.add(item["warehouse"])

    for receipt in receipts:
        if receipt.get("warehouse"):
            warehouse_names.add(receipt["warehouse"])

    if warehouse:
        warehouse_names = {
            name for name in warehouse_names
            if warehouse.strip().lower() in name.strip().lower()
        }

    results = []

    for warehouse_name in sorted(warehouse_names):
        warehouse_inventory = [
            item for item in inventory
            if str(item.get("warehouse", "")).strip().lower()
            == warehouse_name.strip().lower()
        ]

        warehouse_receipts = [
            receipt for receipt in receipts
            if str(receipt.get("warehouse", "")).strip().lower()
            == warehouse_name.strip().lower()
        ]

        available_quantity = sum(
            _number(
                item.get("available_quantity", item.get("available"))
            )
            for item in warehouse_inventory
        )

        reserved_quantity = sum(
            _number(item.get("reserved_quantity"))
            for item in warehouse_inventory
        )

        received_quantity = sum(
            _number(receipt.get("received_quantity"))
            for receipt in warehouse_receipts
        )

        accepted_quantity = sum(
            _number(receipt.get("accepted_quantity"))
            for receipt in warehouse_receipts
        )

        rejected_quantity = sum(
            _number(receipt.get("rejected_quantity"))
            for receipt in warehouse_receipts
        )

        stock_statuses = Counter(
            item.get("stock_status", item.get("status", "Unknown"))
            for item in warehouse_inventory
        )

        inspection_statuses = Counter(
            receipt.get("inspection_status") or "Unknown"
            for receipt in warehouse_receipts
        )

        results.append({
            "warehouse": warehouse_name,
            "inventory_record_count": len(warehouse_inventory),
            "available_quantity": round(available_quantity, 2),
            "reserved_quantity": round(reserved_quantity, 2),
            "goods_receipt_count": len(warehouse_receipts),
            "received_quantity": round(received_quantity, 2),
            "accepted_quantity": round(accepted_quantity, 2),
            "rejected_quantity": round(rejected_quantity, 2),
            "stock_status_distribution": dict(stock_statuses),
            "inspection_status_distribution": dict(
                inspection_statuses
            )
        })

    if warehouse:
        return results[0] if results else None

    return {
        "total_warehouses_analysed": len(results),
        "warehouses": results
    }


# ============================================================
# 5. PROCUREMENT RISK ANALYSIS
# ============================================================

def get_procurement_risk_analysis(db: Session):
    """
    Identify procurement risk indicators by combining
    purchase orders, shipment performance, supplier status
    and goods receipt inspection results.

    This function identifies risk indicators. It does not
    make automated decisions or modify business records.
    """
    purchase_orders = get_purchase_orders(db)
    shipments = get_shipments(db)
    suppliers = get_suppliers(db)
    receipts = get_goods_receipts(db)

    # Purchase order risks
    po_statuses = Counter(
        order.get("status") or "Unknown"
        for order in purchase_orders
    )

    pending_orders = [
        order for order in purchase_orders
        if str(order.get("status", "")).strip().lower()
        in {"pending", "draft"}
    ]

    pending_order_value = sum(
        _number(order.get("amount"))
        for order in pending_orders
    )

    # Shipment risks
    shipment_statuses = Counter(
        shipment.get("shipment_status") or "Unknown"
        for shipment in shipments
    )

    delayed_status_shipments = [
        shipment for shipment in shipments
        if str(shipment.get("shipment_status", "")).strip().lower()
        == "delayed"
    ]

    # Supplier risks
    non_active_suppliers = [
        supplier for supplier in suppliers
        if str(supplier.get("supplier_status", "")).strip().lower()
        != "active"
    ]

    low_rated_suppliers = [
        supplier for supplier in suppliers
        if supplier.get("rating") is not None
        and _number(supplier.get("rating")) < 3
    ]

    # Goods receipt risks
    inspection_statuses = Counter(
        receipt.get("inspection_status") or "Unknown"
        for receipt in receipts
    )

    rejected_quantity = sum(
        _number(receipt.get("rejected_quantity"))
        for receipt in receipts
    )

    partially_accepted_receipts = [
        receipt for receipt in receipts
        if str(receipt.get("inspection_status", "")).strip().lower()
        == "partially accepted"
    ]

    return {
        "purchase_order_risks": {
            "pending_and_draft_order_count": len(pending_orders),
            "pending_and_draft_order_value_inr": round(
                pending_order_value, 2
            ),
            "purchase_order_status_distribution": dict(po_statuses)
        },
        "shipment_risks": {
            "delayed_status_shipment_count": len(
                delayed_status_shipments
            ),
            "shipment_status_distribution": dict(shipment_statuses)
        },
        "supplier_risks": {
            "non_active_supplier_count": len(non_active_suppliers),
            "low_rated_supplier_count": len(low_rated_suppliers),
            "non_active_supplier_ids": [
                supplier.get("supplier_id")
                for supplier in non_active_suppliers
            ],
            "low_rated_supplier_ids": [
                supplier.get("supplier_id")
                for supplier in low_rated_suppliers
            ]
        },
        "goods_receipt_risks": {
            "total_rejected_quantity": round(rejected_quantity, 2),
            "partially_accepted_receipt_count": len(
                partially_accepted_receipts
            ),
            "inspection_status_distribution": dict(
                inspection_statuses
            )
        }
    }
