"""Create the demo SQLite database used by the scaffold example.

    python examples/make_demo_db.py            # writes examples/demo.db
    data-docs scaffold examples/demo.db -o examples/scaffolded.yaml
"""

import sqlite3
from pathlib import Path

DDL = """
CREATE TABLE dim_customer (
    customer_id  INTEGER PRIMARY KEY,
    email        TEXT NOT NULL UNIQUE,
    country_code TEXT,
    signed_up_at TIMESTAMP NOT NULL
);
CREATE TABLE fact_order (
    order_id    INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES dim_customer (customer_id),
    ordered_at  TIMESTAMP NOT NULL,
    total_usd   DECIMAL(10,2) NOT NULL
);
CREATE TABLE fact_order_item (
    order_item_id  INTEGER PRIMARY KEY,
    order_id       INTEGER NOT NULL REFERENCES fact_order (order_id),
    sku            TEXT NOT NULL,
    quantity       INTEGER NOT NULL,
    unit_price_usd DECIMAL(10,2) NOT NULL
);
"""


def main() -> None:
    path = Path(__file__).with_name("demo.db")
    path.unlink(missing_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(DDL)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
