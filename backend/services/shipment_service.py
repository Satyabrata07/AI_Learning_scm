
import json
from datetime import date
from sqlalchemy import text


def get_imported_records(db, sheet_name):
    """Retrieve records from the imported worksheet table."""

    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = :sheet_name
        """),
        {"sheet_name": sheet_name}
    ).fetchall()

    return [json.loads(row.record_data) for row in results]


def parse_date(value):
    """Convert a date or datetime value into a date."""

    if not value:
        return None

    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def get_supplier_lookup(db):
    """Build supplier lookup using Purchase Order records."""

    purchase_orders = get_imported_records(db, "Purchase_Orders")
    suppliers = {}

    for po in purchase_orders:
        supplier_id = po.get("supplier_id")

        if supplier_id:
            suppliers[supplier_id] = po.get("supplier", "Unknown")

    return suppliers


def is_shipment_delayed(shipment):
    """Check whether arrival was late or expected delivery is overdue."""

    expected = parse_date(shipment.get("expected_delivery_date"))
    actual = parse_date(shipment.get("actual_delivery_date"))

    if not expected:
        return False

    if actual:
        return actual > expected

    return expected < date.today()


def enrich_shipment(db, shipment, supplier_lookup=None):
    """Add supplier name and calculated delivery information."""

    if supplier_lookup is None:
        supplier_lookup = get_supplier_lookup(db)

    result = dict(shipment)

    result["supplier"] = supplier_lookup.get(
        shipment.get("supplier_id"),
        "Unknown"
    )

    result["is_delayed"] = is_shipment_delayed(shipment)

    expected = parse_date(shipment.get("expected_delivery_date"))
    actual = parse_date(shipment.get("actual_delivery_date"))

    if actual and expected:
        result["delivery_performance"] = (
            "Late" if actual > expected else "On Time"
        )
    elif expected and expected < date.today():
        result["delivery_performance"] = "Overdue - Not Delivered"
    else:
        result["delivery_performance"] = "Not Yet Due"

    return result


def get_all_shipments(
    db,
    search=None,
    status=None,
    delayed_only=False,
    skip=0,
    limit=100
):
    """Retrieve shipments with optional search and filters."""

    shipments = get_imported_records(db, "Shipments")
    supplier_lookup = get_supplier_lookup(db)

    filtered = []

    for shipment in shipments:

        enriched = enrich_shipment(
            db,
            shipment,
            supplier_lookup
        )

        if status and str(
            shipment.get("shipment_status", "")
        ).lower() != status.lower():
            continue

        if delayed_only and not enriched["is_delayed"]:
            continue

        if search:
            search_text = search.lower()

            searchable_fields = [
                shipment.get("shipment_id"),
                shipment.get("po_id"),
                shipment.get("supplier_id"),
                enriched.get("supplier"),
                shipment.get("carrier"),
                shipment.get("tracking_number"),
                shipment.get("destination"),
                shipment.get("shipment_status")
            ]

            matches = any(
                search_text in str(value).lower()
                for value in searchable_fields
                if value is not None
            )

            if not matches:
                continue

        filtered.append(enriched)

    filtered.sort(
        key=lambda item: str(item.get("shipment_date") or ""),
        reverse=True
    )

    total = len(filtered)

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "shipments": filtered[skip:skip + limit]
    }


def get_shipment_by_id(db, shipment_id):
    """Retrieve one shipment using its shipment ID."""

    shipments = get_imported_records(db, "Shipments")
    supplier_lookup = get_supplier_lookup(db)

    for shipment in shipments:

        if shipment.get("shipment_id") == shipment_id:
            return enrich_shipment(
                db,
                shipment,
                supplier_lookup
            )

    return None


def get_shipment_stats(db):
    """Calculate separate shipment status and delivery performance metrics."""

    shipments = get_imported_records(db, "Shipments")

    status_distribution = {}

    fully_delivered = 0
    partially_delivered = 0
    in_transit = 0
    booked = 0
    delayed_status = 0

    on_time_arrivals = 0
    late_arrivals = 0
    overdue_not_delivered = 0
    not_yet_overdue = 0

    for shipment in shipments:

        status = str(
            shipment.get("shipment_status") or "Unknown"
        ).strip()

        normalized_status = status.lower()

        status_distribution[status] = (
            status_distribution.get(status, 0) + 1
        )

        if normalized_status == "delivered":
            fully_delivered += 1

        elif normalized_status == "partially delivered":
            partially_delivered += 1

        elif normalized_status == "in transit":
            in_transit += 1

        elif normalized_status == "booked":
            booked += 1

        elif normalized_status == "delayed":
            delayed_status += 1

        expected = parse_date(
            shipment.get("expected_delivery_date")
        )

        actual = parse_date(
            shipment.get("actual_delivery_date")
        )

        if actual and expected:
            if actual <= expected:
                on_time_arrivals += 1
            else:
                late_arrivals += 1

        elif not actual and expected:
            if expected < date.today():
                overdue_not_delivered += 1
            else:
                not_yet_overdue += 1

    actual_date_count = on_time_arrivals + late_arrivals

    on_time_arrival_rate = (
        round(on_time_arrivals / actual_date_count * 100, 2)
        if actual_date_count else 0
    )

    return {
        "total_shipments": len(shipments),

        "fully_delivered_shipments": fully_delivered,
        "partially_delivered_shipments": partially_delivered,
        "in_transit_shipments": in_transit,
        "booked_shipments": booked,
        "delayed_status_shipments": delayed_status,

        "on_time_arrivals": on_time_arrivals,
        "late_arrivals": late_arrivals,
        "overdue_not_delivered": overdue_not_delivered,
        "not_yet_overdue": not_yet_overdue,

        "actual_delivery_date_count": actual_date_count,
        "on_time_arrival_rate": on_time_arrival_rate,

        "status_distribution": status_distribution
    }
