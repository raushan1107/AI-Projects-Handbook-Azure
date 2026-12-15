"""
tools.py - the tools the agent may ask for, and the code that runs them.

The agent only sees each tool's NAME, DESCRIPTION and PARAMETERS (a JSON schema).
It decides WHEN to call a tool; our code decides WHAT actually happens.
Notice that no tool has a customer_id parameter: identity comes from the session.
"""

import json

from azure.ai.projects.models import FunctionTool

import store


def _schema(properties: dict) -> dict:
    """Strict schemas: every property required, nothing extra allowed."""
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


ORDER_ID = {"type": "string", "description": "ShopNest order number, e.g. SN-50021"}
SKU = {"type": "string", "description": "Product code from the order, e.g. SN-1003"}

TOOLS = [
    FunctionTool(
        name="list_my_orders",
        description="List the signed-in customer's recent orders with status and item names. "
                    "Use when the customer doesn't know their order number.",
        parameters=_schema({}), strict=True),
    FunctionTool(
        name="get_order_details",
        description="Get one order of the signed-in customer: status, dates, tracking id, items with SKUs and prices.",
        parameters=_schema({"order_id": ORDER_ID}), strict=True),
    FunctionTool(
        name="check_return_eligibility",
        description="Check whether one item from a delivered order can be returned, and the refund amount. "
                    "Always call this before offering a return.",
        parameters=_schema({"order_id": ORDER_ID, "sku": SKU}), strict=True),
    FunctionTool(
        name="create_return_request",
        description="Create a return request for one item. Only call after check_return_eligibility says eligible "
                    "and the customer has said they want to return it. The customer will be asked to confirm.",
        parameters=_schema({"order_id": ORDER_ID, "sku": SKU,
                            "reason": {"type": "string", "description": "The customer's reason, in their words, short."}}),
        strict=True),
]

# Tools that CHANGE something need a human "yes" before they run
NEEDS_APPROVAL = {"create_return_request"}


def run_tool(name: str, arguments: str, customer_id: str) -> str:
    """Run one tool call and return its result as a JSON string (what the agent reads next)."""
    try:
        args = json.loads(arguments or "{}")
        if name == "list_my_orders":
            result = store.list_orders(customer_id)
        elif name == "get_order_details":
            result = store.get_order(customer_id, args["order_id"])
        elif name == "check_return_eligibility":
            result = store.return_eligibility(customer_id, args["order_id"], args["sku"])
        elif name == "create_return_request":
            result = store.create_return(customer_id, args["order_id"], args["sku"], args["reason"])
        else:
            result = {"error": f"Unknown tool {name}."}
    except (KeyError, ValueError) as exc:
        # Bad arguments go back to the agent as a message, so it can correct itself
        result = {"error": f"Invalid arguments for {name}: {exc}"}
    return json.dumps(result, default=str)
