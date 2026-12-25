"""Load dashboard data from SQLite."""
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_FILE = Path(__file__).resolve().parents[1] / "data" / "retail.db"

QUERY = """
SELECT i.invoice, i.invoice_date, i.customer_id, i.country, i.is_cancellation,
       l.stock_code, p.description, l.quantity, l.price, l.revenue
FROM invoice_lines AS l
JOIN invoices AS i ON i.invoice = l.invoice
JOIN products AS p ON p.stock_code = l.stock_code
"""


@st.cache_resource(show_spinner="Loading sales data...")
def load_sales():
    """Read the data once and reuse it. Do not modify the returned table."""
    if not DB_FILE.exists():
        st.error("data/retail.db not found. Run src/02_build_database.py first.")
        st.stop()
    conn = sqlite3.connect(DB_FILE)
    try:
        df = pd.read_sql(QUERY, conn, parse_dates=["invoice_date"])
    finally:
        conn.close()
    return df