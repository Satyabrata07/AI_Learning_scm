
import json
from sqlalchemy import text


def get_imported_inventory(db):
    """Retrieve all imported inventory records."""

    results = db.execute(
        text("""
            SELECT record_data
            FROM imported_sheet_records
            WHERE sheet_name = 'Inventory'
        """)
    ).fetchall()

    return [json.loads(row.record_data) for row in results]


def get_quantity(value):
    """Safely convert quantity values into numbers."""

    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def enrich_inventory(record):
    """Add calculated stock information to an inventory record."""

    result = dict(record)

    available = get_quantity(record.get("available_quantity"))
    reserved = get_quantity(record.get("reserved_quantity"))
    reorder_level = get_quantity(record.get("reorder_level"))

    result["available_quantity"] = available
    result["reserved_quantity"] = reserved
    result["reorder_level"] = reorder_level

    result["at_or_below_reorder_level"] = available <= reorder_level
    result["stock_position"] = available + reserved

    return result


def get_all_inventory(
    db,
    search=None,
    status=None,
    warehouse=None,
    reorder_only=False,
    skip=0,
    limit=100
):
    """Retrieve inventory with search, filters and pagination."""

    records = get_imported_inventory(db)
    filtered = []

    for record in records:

        enriched = enrich_inventory(record)

        if status and str(
            record.get("stock_status", "")
        ).lower() != status.lower():
            continue

        if warehouse and str(
            record.get("warehouse", "")
        ).lower() != warehouse.lower():
            continue

        if reorder_only and not enriched["at_or_below_reorder_level"]:
            continue

        if search:
            search_text = search.lower()

            searchable_fields = [
                record.get("inventory_id"),
                record.get("product_id"),
                record.get("product_name"),
                record.get("warehouse"),
                record.get("stock_status")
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
        key=lambda item: (
            get_quantity(item.get("available_quantity")),
            str(item.get("product_name") or "")
        )
    )

    total = len(filtered)

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "inventory": filtered[skip:skip + limit]
    }


def get_inventory_by_id(db, inventory_id):
    """Retrieve one inventory record by inventory ID."""

    records = get_imported_inventory(db)

    for record in records:
        if record.get("inventory_id") == inventory_id:
            return enrich_inventory(record)

    return None


def get_inventory_stats(db):
    """Calculate inventory overview statistics."""

    records = get_imported_inventory(db)

    status_distribution = {}
    warehouse_distribution = {}

    total_available = 0
    total_reserved = 0
    at_or_below_reorder_level = 0

    for record in records:

        status = record.get("stock_status") or "Unknown"
        warehouse = record.get("warehouse") or "Unknown"

        status_distribution[status] = (
            status_distribution.get(status, 0) + 1
        )

        warehouse_distribution[warehouse] = (
            warehouse_distribution.get(warehouse, 0) + 1
        )

        available = get_quantity(record.get("available_quantity"))
        reserved = get_quantity(record.get("reserved_quantity"))
        reorder_level = get_quantity(record.get("reorder_level"))

        total_available += available
        total_reserved += reserved

        if available <= reorder_level:
            at_or_below_reorder_level += 1

    return {
        "total_inventory_records": len(records),
        "total_available_quantity": total_available,
        "total_reserved_quantity": total_reserved,
        "at_or_below_reorder_level": at_or_below_reorder_level,
        "status_distribution": status_distribution,
        "warehouse_distribution": warehouse_distribution
    }
