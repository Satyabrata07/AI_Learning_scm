
import inspect
import types
from typing import get_args, get_origin, get_type_hints, Union

from sqlalchemy.orm import Session

from services.ai.tools.purchase_order_tools import (
    get_purchase_orders,
    get_purchase_order_summary,
    filter_purchase_orders,
    get_purchase_order_by_id,
)

from services.ai.tools.shipment_tools import (
    get_shipments,
    get_shipment_summary,
    filter_shipments,
    get_shipment_by_id_tool,
)

from services.ai.tools.inventory_tools import (
    get_inventory,
    get_inventory_summary,
    filter_inventory,
    get_inventory_by_id_tool,
)

from services.ai.tools.cost_tools import (
    get_department_cost_tool,
    get_category_cost_tool,
    get_shipping_cost_tool,
    get_cost_analysis_summary,
)

from services.ai.tools.supplier_tools import (
    get_suppliers,
    get_supplier_summary,
    filter_suppliers,
    search_suppliers,
    get_supplier_by_id,
)

from services.ai.tools.product_tools import (
    get_products,
    get_product_summary,
    filter_products,
    search_products,
    get_product_by_id,
)

from services.ai.tools.goods_receipt_tools import (
    get_goods_receipts,
    get_goods_receipt_summary,
    filter_goods_receipts,
    search_goods_receipts,
    get_goods_receipt_by_id,
)

from services.ai.tools.po_line_item_tools import (
    get_po_line_items,
    get_po_line_item_summary,
    filter_po_line_items,
    search_po_line_items,
    get_po_line_item_by_id,
)

from services.ai.tools.cross_module_analytics import (
    get_purchase_order_lifecycle,
    get_supplier_performance,
    get_product_procurement_analysis,
    get_warehouse_operations,
    get_procurement_risk_analysis,
)


# ============================================================
# 1. REGISTER APPROVED BUSINESS TOOLS
# ============================================================

TOOL_REGISTRY = {
    function.__name__: function
    for function in [
        # Purchase orders
        get_purchase_orders,
        get_purchase_order_summary,
        filter_purchase_orders,
        get_purchase_order_by_id,

        # Shipments
        get_shipments,
        get_shipment_summary,
        filter_shipments,
        get_shipment_by_id_tool,

        # Inventory
        get_inventory,
        get_inventory_summary,
        filter_inventory,
        get_inventory_by_id_tool,

        # Cost analysis
        get_department_cost_tool,
        get_category_cost_tool,
        get_shipping_cost_tool,
        get_cost_analysis_summary,

        # Suppliers
        get_suppliers,
        get_supplier_summary,
        filter_suppliers,
        search_suppliers,
        get_supplier_by_id,

        # Products
        get_products,
        get_product_summary,
        filter_products,
        search_products,
        get_product_by_id,

        # Goods receipts
        get_goods_receipts,
        get_goods_receipt_summary,
        filter_goods_receipts,
        search_goods_receipts,
        get_goods_receipt_by_id,

        # PO line items
        get_po_line_items,
        get_po_line_item_summary,
        filter_po_line_items,
        search_po_line_items,
        get_po_line_item_by_id,

        # Cross-module analytics
        get_purchase_order_lifecycle,
        get_supplier_performance,
        get_product_procurement_analysis,
        get_warehouse_operations,
        get_procurement_risk_analysis,
    ]
}


# ============================================================
# 2. CONVERT PYTHON TYPES TO JSON SCHEMA TYPES
# ============================================================

def python_type_to_json_schema(annotation):
    """
    Convert Python parameter annotations into JSON Schema.
    Supports optional values and common Python data types.
    """

    if annotation is inspect.Parameter.empty:
        return {"type": "string"}

    if annotation is str:
        return {"type": "string"}

    if annotation is int:
        return {"type": "integer"}

    if annotation is float:
        return {"type": "number"}

    if annotation is bool:
        return {"type": "boolean"}

    if annotation is dict:
        return {"type": "object"}

    if annotation is list:
        return {"type": "array"}

    origin = get_origin(annotation)

    if origin in (Union, types.UnionType):
        arguments = get_args(annotation)

        non_none_types = [
            arg for arg in arguments
            if arg is not type(None)
        ]

        if len(non_none_types) == 1:
            schema = python_type_to_json_schema(
                non_none_types[0]
            )

            return {
                **schema,
                "type": [
                    schema["type"],
                    "null"
                ]
            }

    return {"type": "string"}


# ============================================================
# 3. GENERATE AI-COMPATIBLE TOOL DEFINITIONS
# ============================================================

def get_tool_definitions():
    """
    Generate provider-independent tool definitions.

    The output follows the OpenAI-compatible function
    calling structure supported by NVIDIA and compatible
    models.
    """

    definitions = []

    for tool_name, function in TOOL_REGISTRY.items():

        signature = inspect.signature(function)

        try:
            type_hints = get_type_hints(function)
        except Exception:
            type_hints = {}

        properties = {}
        required = []

        for parameter_name, parameter in signature.parameters.items():

            # The database session is supplied by the backend.
            if parameter_name == "db":
                continue

            annotation = type_hints.get(
                parameter_name,
                parameter.annotation
            )

            properties[parameter_name] = (
                python_type_to_json_schema(annotation)
            )

            if parameter.default is inspect.Parameter.empty:
                required.append(parameter_name)

        description = (
            inspect.getdoc(function)
            or f"Execute {tool_name}."
        )

        definitions.append({
            "type": "function",
            "function": {
                "name": tool_name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                    "additionalProperties": False
                }
            }
        })

    return definitions


# ============================================================
# 4. EXECUTE REGISTERED TOOLS
# ============================================================

def execute_tool(
    db: Session,
    tool_name: str,
    arguments: dict
):
    """
    Execute an approved business tool.

    Only functions registered in TOOL_REGISTRY can execute.
    The database session is injected by the backend.
    """

    function = TOOL_REGISTRY.get(tool_name)

    if function is None:
        raise ValueError(
            f"Tool '{tool_name}' is not registered."
        )

    if not isinstance(arguments, dict):
        raise ValueError(
            "Tool arguments must be a dictionary."
        )

    signature = inspect.signature(function)

    allowed_arguments = {
        name
        for name in signature.parameters
        if name != "db"
    }

    unexpected_arguments = (
        set(arguments) - allowed_arguments
    )

    if unexpected_arguments:
        raise ValueError(
            "Unexpected tool arguments: "
            + ", ".join(sorted(unexpected_arguments))
        )

    return function(db=db, **arguments)


# ============================================================
# 5. REGISTRY INFORMATION
# ============================================================

def get_registry_summary():
    """
    Return basic information about the registered tools.
    """

    return {
        "total_registered_tools": len(TOOL_REGISTRY),
        "tool_names": list(TOOL_REGISTRY.keys()),
        "tool_definitions_generated": len(
            get_tool_definitions()
        )
    }
