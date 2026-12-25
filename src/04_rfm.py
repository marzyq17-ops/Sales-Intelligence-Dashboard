"""Section 3.2: RFM customer segmentation."""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_FILE = ROOT / "data" / "retail.db"

RFM_QUERY = """
SELECT i.customer_id,
       MAX(CASE WHEN i.is_cancellation = 0 THEN i.invoice_date END) AS last_purchase,
       COUNT(DISTINCT CASE WHEN i.is_cancellation = 0
                           THEN i.invoice END) AS frequency,
       ROUND(SUM(l.revenue), 2) AS monetary
FROM invoices AS i
JOIN invoice_lines AS l ON l.invoice = i.invoice
WHERE i.customer_id IS NOT NULL
GROUP BY i.customer_id
"""


def score(values):
    """Score 1 (lowest) to 5 (highest). Equal values get equal scores."""
    return np.ceil(values.rank(pct=True) * 5).astype(int)


def segment(row):
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal"
    if r >= 4:
        return "New or occasional"
    if r <= 2 and f >= 3:
        return "At risk"
    if r <= 2:
        return "Inactive"
    return "Needs attention"


def build_rfm(data, snapshot):
    # Keep customers who bought something and spent more than zero overall
    rfm = data[(data["frequency"] > 0) & (data["monetary"] > 0)].copy()
    last = pd.to_datetime(rfm["last_purchase"]).dt.normalize()
    rfm["recency"] = (snapshot - last).dt.days
    rfm["r_score"] = score(-rfm["recency"])   # fewer days = higher score
    rfm["f_score"] = score(rfm["frequency"])
    rfm["m_score"] = score(rfm["monetary"])
    rfm["segment"] = rfm.apply(segment, axis=1)
    return rfm


def summarise(rfm):
    out = (rfm.groupby("segment")
           .agg(customers=("customer_id", "count"),
                median_recency=("recency", "median"),
                median_orders=("frequency", "median"),
                revenue=("monetary", "sum"))
           .sort_values("revenue", ascending=False))
    out["customer_%"] = (out["customers"] / out["customers"].sum() * 100).round(1)
    out["revenue_%"] = (out["revenue"] / out["revenue"].sum() * 100).round(1)
    out["revenue"] = out["revenue"].round(0).astype(int)
    return out.reset_index()


def main():
    conn = sqlite3.connect(DB_FILE)
    try:
        data = pd.read_sql(RFM_QUERY, conn)
        last_date = conn.execute("SELECT MAX(invoice_date) FROM invoices").fetchone()[0]
        snapshot = pd.to_datetime(last_date).normalize() + pd.Timedelta(days=1)

        rfm = build_rfm(data, snapshot)
        summary = summarise(rfm)

        print(f"Snapshot date     : {snapshot:%Y-%m-%d}")
        print(f"Customers analysed: {len(rfm):,}")
        print(f"Excluded          : {len(data) - len(rfm):,}")
        print()
        print(summary.to_string(index=False))

        rfm.to_sql("rfm", conn, if_exists="replace", index=False)
        summary.to_sql("rfm_summary", conn, if_exists="replace", index=False)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()