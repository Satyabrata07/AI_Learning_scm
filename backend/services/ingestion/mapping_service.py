
from services.ingestion.excel_reader import read_excel_workbook
from services.ingestion.data_type_detector import detect_column_types
from services.ingestion.mapping_engine import (
    generate_mapping_suggestions,
    normalize_name
)


# SupplyIQ's standard business worksheets and fields
TARGET_SCHEMA = {
    "Purchase_Orders": {
        "id": "Text",
        "supplier_id": "Text",
        "supplier": "Text",
        "date": "Date",
        "amount": "Currency",
        "currency": "Text",
        "original_amount": "Currency",
        "exchange_rate_to_inr": "Number",
        "status": "Text",
        "notes": "Text",
        "buyer": "Text",
        "department": "Text",
        "required_delivery_date": "Date",
        "incoterms": "Text",
        "payment_terms": "Text"
    },

    "Suppliers": {
        "supplier_id": "Text",
        "supplier_name": "Text",
        "country": "Text",
        "city": "Text",
        "contact_person": "Text",
        "email": "Text",
        "phone": "Text",
        "supplier_category": "Text",
        "payment_terms": "Text",
        "rating": "Number",
        "supplier_status": "Text"
    },

    "Products": {
        "product_id": "Text",
        "product_name": "Text",
        "category": "Text",
        "sub_category": "Text",
        "description": "Text",
        "unit_of_measure": "Text",
        "standard_unit_price_inr": "Currency",
        "lead_time_days": "Whole number",
        "preferred_supplier_id": "Text",
        "product_status": "Text"
    },

    "PO_Line_Items": {
        "line_item_id": "Text",
        "po_id": "Text",
        "product_id": "Text",
        "product_name": "Text",
        "quantity": "Whole number",
        "unit_price": "Currency",
        "line_total_inr": "Currency",
        "received_quantity": "Whole number",
        "pending_quantity": "Whole number"
    },

    "Shipments": {
        "shipment_id": "Text",
        "po_id": "Text",
        "supplier_id": "Text",
        "shipment_date": "Date",
        "expected_delivery_date": "Date",
        "actual_delivery_date": "Date",
        "carrier": "Text",
        "tracking_number": "Text",
        "shipment_status": "Text",
        "destination": "Text",
        "shipping_cost_inr": "Currency"
    },

    "Goods_Receipts": {
        "grn_id": "Text",
        "po_id": "Text",
        "shipment_id": "Text",
        "line_item_id": "Text",
        "product_id": "Text",
        "receipt_date": "Date",
        "received_quantity": "Whole number",
        "accepted_quantity": "Whole number",
        "rejected_quantity": "Whole number",
        "warehouse": "Text",
        "inspection_status": "Text"
    },

    "Inventory": {
        "inventory_id": "Text",
        "product_id": "Text",
        "product_name": "Text",
        "warehouse": "Text",
        "available_quantity": "Whole number",
        "reserved_quantity": "Whole number",
        "reorder_level": "Whole number",
        "stock_status": "Text",
        "last_updated": "Date"
    }
}


METADATA_SHEETS = {
    "Data_Dictionary",
    "Data_Quality_Checks"
}


def find_target_sheet(source_sheet):
    """Find the closest matching SupplyIQ worksheet."""

    source = normalize_name(source_sheet)

    for target_sheet in TARGET_SCHEMA:
        if source == normalize_name(target_sheet):
            return target_sheet

    # Common alternative worksheet names
    sheet_aliases = {
        "purchase orders": "Purchase_Orders",
        "purchase order": "Purchase_Orders",
        "po": "Purchase_Orders",
        "vendor master": "Suppliers",
        "supplier master": "Suppliers",
        "product master": "Products",
        "po line items": "PO_Line_Items",
        "purchase order items": "PO_Line_Items",
        "delivery": "Shipments",
        "goods receipt": "Goods_Receipts",
        "goods receipts": "Goods_Receipts",
        "stock": "Inventory"
    }

    if source in sheet_aliases:
        return sheet_aliases[source]

    return None


def generate_upload_mapping_suggestions(file_path):
    """Read an Excel workbook and generate mapping suggestions."""

    workbook = read_excel_workbook(file_path)

    results = []

    for source_sheet, dataframe in workbook.items():

        if source_sheet in METADATA_SHEETS:
            continue

        target_sheet = find_target_sheet(source_sheet)

        if not target_sheet:
            results.append({
                "source_sheet": source_sheet,
                "target_sheet": None,
                "status": "worksheet_unmatched",
                "suggestions": {}
            })
            continue

        source_columns = list(dataframe.columns)

        source_data = {
            column: dataframe[column].tolist()
            for column in source_columns
        }

        source_types = detect_column_types(source_data)

        target_fields = list(TARGET_SCHEMA[target_sheet].keys())
        target_types = TARGET_SCHEMA[target_sheet]

        suggestions = generate_mapping_suggestions(
            source_columns=source_columns,
            target_fields=target_fields,
            source_data_types=source_types,
            target_data_types=target_types
        )

        results.append({
            "source_sheet": source_sheet,
            "target_sheet": target_sheet,
            "status": "suggestions_generated",
            "total_source_columns": len(source_columns),
            "suggestions": suggestions
        })

    return {
        "file_name": str(file_path).split("/")[-1],
        "total_worksheets_processed": len(results),
        "worksheets": results
    }
