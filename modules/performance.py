"""Calculations for the Sales Performance Analysis page."""
import sqlite3

import pandas as pd
import streamlit as st

from modules.database import DB_FILE


def period_rows(df, start, end):
    return df[(df["invoice_date"] >= pd.Timestamp(start)) &
              (df["invoice_date"] < pd.Timestamp(end) + pd.Timedelta(days=1))]


def period_label(start, end):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start.is_month_start and end.is_month_end and start.year == end.year:
        if start.month == end.month:
            return f"{start:%b %Y}"
        return f"{start:%b}–{end:%b %Y}"
    return f"{start:%d %b %Y} – {end:%d %b %Y}"


@st.cache_data
def first_purchases(_full):
    """Date of each identified customer's first purchase in the whole dataset."""
    sales = _full[_full["is_cancellation"] == 0]
    return sales.dropna(subset=["customer_id"]).groupby("customer_id")[
        "invoice_date"].min()


def customer_mix(df, first_dates, start):
    """Count active customers as new or returning for the period."""
    active = df.loc[df["is_cancellation"] == 0, "customer_id"].dropna().unique()
    returning = int((first_dates.reindex(active) < pd.Timestamp(start)).sum())
    return returning, len(active) - returning


def rfm_mix(df):
    """RFM segment of the customers who are active in the current selection."""
    conn = sqlite3.connect(DB_FILE)
    try:
        rfm = pd.read_sql("SELECT customer_id, segment FROM rfm", conn)
    except pd.errors.DatabaseError:
        return None   # src/04_rfm.py has not been run
    finally:
        conn.close()
    active = df.loc[df["is_cancellation"] == 0, "customer_id"].dropna().unique()
    return rfm[rfm["customer_id"].isin(active)]["segment"].value_counts()


def product_revenue(df):
    revenue = df.groupby("category", observed=True)["revenue"].sum()
    return revenue[revenue > 0].sort_values(ascending=False)


def growth_table(current, previous, column, minimum, top=None):
    """Growth by product or country, only where last year's base is large enough."""
    before = previous.groupby(column)["revenue"].sum()
    before = before[before >= minimum].sort_values(ascending=False)
    if top:
        before = before.head(top)
    now = current.groupby(column)["revenue"].sum().reindex(before.index,
                                                          fill_value=0)
    growth = ((now - before) / before * 100).sort_values(ascending=False)
    if len(growth) > 6:   # three strongest and three weakest
        growth = pd.concat([growth.head(3), growth.tail(3)])
    return growth


def most_returned(df, n=5):
    sales = df[df["is_cancellation"] == 0].groupby("description")["quantity"].sum()
    returned = -df[df["is_cancellation"] == 1].groupby("description")[
        "quantity"].sum()
    table = returned.nlargest(n).to_frame("units")
    table["rate"] = table["units"] / sales.reindex(table.index) * 100
    return table
def without_reissued(df):
    """Drop cancellations that were billed again within 24 hours, with the rebill."""
    keys = ["customer_id", "stock_code", "quantity"]
    known = df.dropna(subset=["customer_id"])
    cancels = known[known["is_cancellation"] == 1]
    cancels = cancels.assign(quantity=-cancels["quantity"])
    sales = known[known["is_cancellation"] == 0]
    pairs = cancels[keys + ["invoice_date"]].reset_index().merge(
        sales[keys + ["invoice_date"]].reset_index(), on=keys,
        suffixes=("_cancel", "_sale"))
    gap = pairs["invoice_date_sale"] - pairs["invoice_date_cancel"]
    pairs = pairs[(gap >= pd.Timedelta(0)) & (gap <= pd.Timedelta(days=1))]
    # Each cancellation and each rebill can be matched once only
    pairs = pairs.drop_duplicates("index_cancel").drop_duplicates("index_sale")
    return df.drop(index=[*pairs["index_cancel"], *pairs["index_sale"]])