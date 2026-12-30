"""Load dashboard data from SQLite."""
import gzip
import shutil
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from modules.categories import category_of

DB_FILE = Path(__file__).resolve().parents[1] / "data" / "retail.db"
ZIP_FILE = DB_FILE.with_name("retail.db.gz")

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
    if not DB_FILE.exists() and ZIP_FILE.exists():   # online deployment
        with gzip.open(ZIP_FILE, "rb") as source, open(DB_FILE, "wb") as target:
            shutil.copyfileobj(source, target)
    if not DB_FILE.exists():
        st.error("data/retail.db not found. Run src/02_build_database.py first.")
        st.stop()
    conn = sqlite3.connect(DB_FILE)
    try:
        # Reading in parts uses much less memory than reading all at once
        parts = pd.read_sql(QUERY, conn, parse_dates=["invoice_date"],
                            chunksize=50_000)
        df = pd.concat(parts, ignore_index=True)
        # Repeated text takes far less memory when stored as categories
        for column in ["invoice", "country", "stock_code", "description"]:
            df[column] = df[column].astype("category")
        lookup = {n: category_of(n) for n in df["description"].cat.categories}
        df["category"] = (df["description"].astype(str).map(lookup)
                          .astype("category"))
    finally:
        conn.close()
    return df