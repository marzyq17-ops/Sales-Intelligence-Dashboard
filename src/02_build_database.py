"""Section 2.2: store the cleaned data in a relational SQLite database."""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV_FILE = ROOT / "data" / "processed" / "clean_sales.csv"
DB_FILE = ROOT / "data" / "retail.db"

SCHEMA = """
DROP TABLE IF EXISTS invoice_lines;
DROP TABLE IF EXISTS invoices;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS monthly_sales;

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY
);
CREATE TABLE products (
    stock_code  TEXT PRIMARY KEY,
    description TEXT
);
CREATE TABLE invoices (
    invoice         TEXT PRIMARY KEY,
    invoice_date    TEXT NOT NULL,
    customer_id     INTEGER REFERENCES customers(customer_id),
    country         TEXT NOT NULL,
    is_cancellation INTEGER NOT NULL
);
CREATE TABLE invoice_lines (
    line_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice    TEXT NOT NULL REFERENCES invoices(invoice),
    stock_code TEXT NOT NULL REFERENCES products(stock_code),
    quantity   INTEGER NOT NULL,
    price      REAL NOT NULL,
    revenue    REAL NOT NULL
);
"""

MONTHLY_QUERY = """
CREATE TABLE monthly_sales AS
SELECT substr(i.invoice_date, 1, 7) AS year_month,
       ROUND(SUM(l.revenue), 2)     AS net_revenue,
       COUNT(DISTINCT CASE WHEN i.is_cancellation = 0
                           THEN i.invoice END) AS orders
FROM invoice_lines AS l
JOIN invoices AS i ON i.invoice = l.invoice
GROUP BY year_month
ORDER BY year_month;
"""


def load_csv():
    return pd.read_csv(CSV_FILE, dtype={"Invoice": str, "StockCode": str,
                                        "CustomerID": "Int64"})


def build_tables(df):
    """Split the flat table into four related tables."""
    customers = (df[["CustomerID"]].dropna().drop_duplicates()
                 .rename(columns={"CustomerID": "customer_id"}))

    products = (df.groupby("StockCode", as_index=False)["Description"].first()
                .rename(columns={"StockCode": "stock_code",
                                 "Description": "description"}))

    invoices = (df.groupby("Invoice", as_index=False)
                .agg(invoice_date=("InvoiceDate", "min"),
                     customer_id=("CustomerID", "first"),
                     country=("Country", "first"),
                     is_cancellation=("IsCancellation", "first"))
                .rename(columns={"Invoice": "invoice"}))
    invoices["is_cancellation"] = invoices["is_cancellation"].astype(int)

    lines = df[["Invoice", "StockCode", "Quantity", "Price", "Revenue"]].copy()
    lines.columns = ["invoice", "stock_code", "quantity", "price", "revenue"]

    # Order matters: parent tables are loaded before child tables
    return {"customers": customers, "products": products,
            "invoices": invoices, "invoice_lines": lines}


def main():
    print("Reading clean_sales.csv...")
    df = load_csv()

    conn = sqlite3.connect(DB_FILE)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        for name, table in build_tables(df).items():
            table.to_sql(name, conn, if_exists="append", index=False)
            print(f"{name:<15}{len(table):>10,} rows")

        conn.execute(MONTHLY_QUERY)
        conn.execute("CREATE INDEX idx_lines_invoice ON invoice_lines(invoice)")
        conn.commit()

        total = conn.execute("SELECT SUM(revenue) FROM invoice_lines").fetchone()[0]
        print(f"\nNet revenue in database: £{total:,.2f}")
        print(f"Net revenue in CSV     : £{df['Revenue'].sum():,.2f}")
        print("\nLast 6 months:")
        print(pd.read_sql("SELECT * FROM monthly_sales "
                          "ORDER BY year_month DESC LIMIT 6", conn)
              .to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()