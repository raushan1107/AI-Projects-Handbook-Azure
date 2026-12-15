"""
make_database.py - creates data/shopnest.db, a small FICTIONAL order system.

Run once (and again any time you want to reset it):  python make_database.py
Dates are relative to the day you run it, so the 30-day return rule always
behaves the same way in the tests.
"""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).parent / "data" / "shopnest.db"

PRODUCTS = [  # same catalogue as M2
    ("SN-1001", "Cast Iron Tawa", "Cookware", 1299),
    ("SN-1002", "Airtight Glass Jar Set", "Storage", 1499),
    ("SN-1003", "Copper Water Bottle", "Tableware", 899),
    ("SN-1004", "Bamboo Cutlery Organiser", "Storage", 749),
    ("SN-1005", "Ceramic Dinner Plate Set", "Tableware", 2199),
    ("SN-1006", "Microfibre Cleaning Cloths", "Cleaning", 399),
]

CUSTOMERS = [
    ("C001", "Priya Nair", "priya.nair@example.com", "Kochi"),
    ("C002", "Kabir Sethi", "kabir.sethi@example.com", "Delhi"),
    ("C003", "Meera Joshi", "meera.joshi@example.com", "Pune"),
]

# (order_id, customer_id, days_ago_ordered, status, days_ago_delivered or None, tracking, [(sku, qty, final_sale)])
ORDERS = [
    ("SN-50021", "C001", 9, "delivered", 5, "DLV7781230", [("SN-1003", 1, 0), ("SN-1006", 2, 0)]),
    ("SN-50034", "C001", 3, "shipped", None, "DLV7790412", [("SN-1005", 1, 0)]),
    ("SN-49870", "C001", 52, "delivered", 47, "DLV7653309", [("SN-1001", 1, 0)]),
    ("SN-50040", "C002", 1, "processing", None, None, [("SN-1002", 1, 0), ("SN-1004", 1, 0)]),
    ("SN-50002", "C002", 20, "delivered", 16, "DLV7720018", [("SN-1004", 1, 1)]),
    ("SN-49991", "C003", 14, "delivered", 10, "DLV7712456", [("SN-1002", 1, 0), ("SN-1006", 1, 0)]),
]


def iso(days_ago: int | None) -> str | None:
    return None if days_ago is None else (date.today() - timedelta(days=days_ago)).isoformat()


def main() -> None:
    DB.parent.mkdir(exist_ok=True)
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript("""
        CREATE TABLE products (sku TEXT PRIMARY KEY, name TEXT, category TEXT, price_inr INTEGER);
        CREATE TABLE customers (customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, city TEXT);
        CREATE TABLE orders (order_id TEXT PRIMARY KEY, customer_id TEXT REFERENCES customers,
                             ordered_on TEXT, status TEXT, delivered_on TEXT, tracking_id TEXT);
        CREATE TABLE order_items (order_id TEXT REFERENCES orders, sku TEXT REFERENCES products,
                                  quantity INTEGER, final_sale INTEGER, PRIMARY KEY (order_id, sku));
        CREATE TABLE returns (return_id TEXT PRIMARY KEY, order_id TEXT, sku TEXT, reason TEXT,
                              created_on TEXT, status TEXT);
    """)
    con.executemany("INSERT INTO products VALUES (?,?,?,?)", PRODUCTS)
    con.executemany("INSERT INTO customers VALUES (?,?,?,?)", CUSTOMERS)
    for order_id, customer, ordered, status, delivered, tracking, items in ORDERS:
        con.execute("INSERT INTO orders VALUES (?,?,?,?,?,?)", (order_id, customer, iso(ordered), status, iso(delivered), tracking))
        con.executemany("INSERT INTO order_items VALUES (?,?,?,?)", [(order_id, *item) for item in items])
    con.commit()
    con.close()
    print(f"Created {DB} with {len(CUSTOMERS)} customers and {len(ORDERS)} orders.")


if __name__ == "__main__":
    main()
