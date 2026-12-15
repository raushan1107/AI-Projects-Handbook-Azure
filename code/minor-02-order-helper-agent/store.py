"""
store.py - ShopNest's "backend": plain Python + SQLite. No AI in this file.

Every function takes customer_id as its FIRST argument. That value comes from
the signed-in session in app.py, NEVER from the model. So even if someone tricks
the agent into asking for another customer's order, the database query itself
only looks inside the signed-in customer's orders.
"""

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

DB = Path(__file__).parent / "data" / "shopnest.db"
RETURN_WINDOW_DAYS = 30


@contextmanager
def _connect():
    """Open the database, commit if all went well, and ALWAYS close it."""
    if not DB.exists():
        raise FileNotFoundError("data/shopnest.db not found. Run:  python make_database.py")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row          # rows behave like dictionaries
    try:
        yield con
        con.commit()
    finally:
        con.close()


def list_customers() -> list[dict]:
    with _connect() as con:
        return [dict(r) for r in con.execute("SELECT customer_id, name, email FROM customers ORDER BY customer_id")]


def _items(con, order_id: str) -> list[dict]:
    rows = con.execute("""
        SELECT i.sku, p.name, i.quantity, p.price_inr, i.final_sale,
               (SELECT status FROM returns r WHERE r.order_id = i.order_id AND r.sku = i.sku) AS return_status
        FROM order_items i JOIN products p ON p.sku = i.sku WHERE i.order_id = ?""", (order_id,))
    return [dict(r) for r in rows]


def list_orders(customer_id: str) -> list[dict]:
    with _connect() as con:
        rows = con.execute("SELECT order_id, ordered_on, status FROM orders WHERE customer_id = ? "
                           "ORDER BY ordered_on DESC", (customer_id,))
        return [dict(r) | {"items": [i["name"] for i in _items(con, r["order_id"])]} for r in rows]


def get_order(customer_id: str, order_id: str) -> dict:
    with _connect() as con:
        # The customer_id condition is the security check: other people's orders are simply "not found"
        row = con.execute("SELECT * FROM orders WHERE order_id = ? AND customer_id = ?",
                          (order_id.strip().upper(), customer_id)).fetchone()
        if row is None:
            return {"error": f"No order {order_id} found on this account."}
        order = dict(row)
        order.pop("customer_id")
        order["items"] = _items(con, order["order_id"])
        order["total_inr"] = sum(i["price_inr"] * i["quantity"] for i in order["items"])
        return order


def return_eligibility(customer_id: str, order_id: str, sku: str, today: date | None = None) -> dict:
    """The return policy, as code. The model explains the result; it never decides it."""
    order = get_order(customer_id, order_id)
    if "error" in order:
        return {"eligible": False, "reason": order["error"]}
    item = next((i for i in order["items"] if i["sku"] == sku.strip().upper()), None)
    if item is None:
        return {"eligible": False, "reason": f"Item {sku} is not in order {order['order_id']}."}
    if item["return_status"]:
        return {"eligible": False, "reason": f"A return for this item already exists (status: {item['return_status']})."}
    if item["final_sale"]:
        return {"eligible": False, "reason": "This item was bought in a final-sale clearance and cannot be returned."}
    if order["status"] != "delivered":
        return {"eligible": False, "reason": f"The order is '{order['status']}'. Items can be returned after delivery."}
    days = ((today or date.today()) - date.fromisoformat(order["delivered_on"])).days
    if days > RETURN_WINDOW_DAYS:
        return {"eligible": False, "reason": f"Delivered {days} days ago; the return window is {RETURN_WINDOW_DAYS} days."}
    return {"eligible": True, "reason": f"Delivered {days} days ago, within the {RETURN_WINDOW_DAYS}-day window.",
            "item": item["name"], "refund_inr": item["price_inr"] * item["quantity"]}


def create_return(customer_id: str, order_id: str, sku: str, reason: str) -> dict:
    """A WRITE action. Re-checks eligibility itself: never trust that the agent checked first."""
    check = return_eligibility(customer_id, order_id, sku)
    if not check["eligible"]:
        return {"created": False, "reason": check["reason"]}
    with _connect() as con:
        number = con.execute("SELECT COUNT(*) FROM returns").fetchone()[0] + 1
        return_id = f"RET-{number:05d}"
        con.execute("INSERT INTO returns VALUES (?,?,?,?,?,?)",
                    (return_id, order_id.strip().upper(), sku.strip().upper(), reason[:300], date.today().isoformat(), "requested"))
    return {"created": True, "return_id": return_id, "refund_inr": check["refund_inr"],
            "next_step": "A courier will collect the item within 3 working days. Refund in 5-7 days after pickup."}
