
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

# ============================================================
# 4. VALIDATE AND EXECUTE REGISTERED TOOLS
# ============================================================

def validate_argument_type(value, annotation, argument_name):
    """
    Validate an AI-provided argument against its Python
    type annotation.

    Supports:
    - str
    - int
    - float
    - bool
    - list and list[T]
    - dict and dict[K, V]
    - Optional types
    - Union types
    """

    if annotation is inspect.Parameter.empty:
        return

    if annotation is None or annotation is type(None):
        if value is not None:
            raise ValueError(
                f"Argument '{argument_name}' must be None."
            )
        return

    if annotation is str:
        valid = isinstance(value, str)

    elif annotation is bool:
        valid = isinstance(value, bool)

    elif annotation is int:
        valid = isinstance(value, int) and not isinstance(value, bool)

    elif annotation is float:
        valid = (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
        )

    elif annotation is dict:
        valid = isinstance(value, dict)

    elif annotation is list:
        valid = isinstance(value, list)

    else:
        origin = get_origin(annotation)
        args = get_args(annotation)

        # Optional and Union types
        if origin in (Union, types.UnionType):
            errors = []

            for possible_type in args:
                try:
                    validate_argument_type(
                        value,
                        possible_type,
                        argument_name
                    )
                    return
                except ValueError as error:
                    errors.append(str(error))

            raise ValueError(
                f"Argument '{argument_name}' does not match "
                f"any allowed type."
            )

        # Typed lists, for example list[str]
        elif origin is list:
            if not isinstance(value, list):
                raise ValueError(
                    f"Argument '{argument_name}' must be a list."
                )

            if args:
                for index, item in enumerate(value):
                    validate_argument_type(
                        item,
                        args[0],
                        f"{argument_name}[{index}]"
                    )

            return

        # Typed dictionaries, for example dict[str, int]
        elif origin is dict:
            if not isinstance(value, dict):
                raise ValueError(
                    f"Argument '{argument_name}' must be a dictionary."
                )

            if len(args) == 2:
                for key, item in value.items():
                    validate_argument_type(
                        key,
                        args[0],
                        f"{argument_name} key"
                    )

                    validate_argument_type(
                        item,
                        args[1],
                        f"{argument_name}[{key}]"
                    )

            return

        else:
            # Unknown annotations are not rejected solely
            # because this validator cannot interpret them.
            return

    if not valid:
        raise ValueError(
            f"Invalid type for argument '{argument_name}'. "
            f"Expected {annotation}, "
            f"received {type(value).__name__}."
        )


def validate_tool_arguments(function, arguments):
    """
    Validate required arguments, unexpected arguments
    and Python types before executing a business tool.
    """

    if not isinstance(arguments, dict):
        raise ValueError(
            "Tool arguments must be a dictionary."
        )

    signature = inspect.signature(function)

    try:
        type_hints = get_type_hints(function)
    except Exception:
        type_hints = {}

    allowed_arguments = {
        name
        for name in signature.parameters
        if name != "db"
    }

    # 1. Reject unexpected arguments
    unexpected_arguments = (
        set(arguments) - allowed_arguments
    )

    if unexpected_arguments:
        raise ValueError(
            "Unexpected tool arguments: "
            + ", ".join(sorted(unexpected_arguments))
        )

    # 2. Check required arguments
    for name, parameter in signature.parameters.items():

        if name == "db":
            continue

        if (
            parameter.default is inspect.Parameter.empty
            and name not in arguments
        ):
            raise ValueError(
                f"Missing required argument: '{name}'."
            )

    # 3. Validate argument types
    for name, value in arguments.items():

        annotation = type_hints.get(
            name,
            signature.parameters[name].annotation
        )

        validate_argument_type(
            value,
            annotation,
            name
        )

    return True


def execute_tool(
    db: Session,
    tool_name: str,
    arguments: dict
):
    """
    Execute an approved business tool.

    Only functions registered in TOOL_REGISTRY can execute.
    The database session is injected by the backend.

    All AI-generated arguments are validated before execution.
    """

    function = TOOL_REGISTRY.get(tool_name)

    # 1. Verify tool is registered
    if function is None:
        raise ValueError(
            f"Tool '{tool_name}' is not registered."
        )

    # 2. Validate arguments
    validate_tool_arguments(
        function=function,
        arguments=arguments
    )

    # 3. Execute only after successful validation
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
