"""Seasonal naive forecast (the model selected in src/03_forecast.py)."""
import sqlite3

import numpy as np
import pandas as pd

from modules.database import DB_FILE
from modules.insights import money

FIRST_MONTH, LAST_MONTH = "2009-12", "2011-11"   # complete months only
HORIZON = 12
MIN_ACTIVE_MONTHS = 18


def monthly_series(df):
    months = pd.period_range(FIRST_MONTH, LAST_MONTH, freq="M")
    totals = df.groupby(df["invoice_date"].dt.to_period("M"))["revenue"].sum()
    return totals.reindex(months, fill_value=0.0).to_timestamp()


def seasonal_naive(train, h=HORIZON):
    """Repeat the value of the same month one year earlier."""
    return train.iloc[-12:].to_numpy()[:h]


def has_enough_history(series):
    return (series > 0).sum() >= MIN_ACTIVE_MONTHS and (series.iloc[-3:] > 0).all()


def evaluate(series):
    """Out-of-sample errors: last 3 months, then a rolling backtest."""
    test = series.iloc[-HORIZON:]
    predicted = pd.Series(seasonal_naive(series.iloc[:-HORIZON]), index=test.index)
    error = (test - predicted).abs()
    mapes = []
    for end in range(13, len(series) - HORIZON + 1):
        actual = series.iloc[end:end + HORIZON].to_numpy()
        if (actual > 0).all():
            diff = np.abs(actual - seasonal_naive(series.iloc[:end]))
            mapes.append((diff / actual).mean() * 100)
    return {"actual": test, "predicted": predicted, "mae": error.mean(),
            "rmse": float(np.sqrt((error ** 2).mean())),
            "mape": (error / test).mean() * 100,
            "backtest": np.mean(mapes) if mapes else None,
            "windows": len(mapes)}


def forecast(series):
    months = pd.date_range(series.index[-1], periods=HORIZON + 1, freq="MS")[1:]
    return pd.Series(seasonal_naive(series), index=months)


def at_risk(df):
    """Number and past revenue of At Risk customers in the selection."""
    conn = sqlite3.connect(DB_FILE)
    try:
        rfm = pd.read_sql("SELECT customer_id, segment, monetary FROM rfm", conn)
    except pd.errors.DatabaseError:
        return None
    finally:
        conn.close()
    rows = rfm[rfm["customer_id"].isin(df["customer_id"].dropna().unique()) &
               (rfm["segment"] == "At risk")]
    return len(rows), rows["monetary"].sum()


def recommendations(series, future, history):
    """Three actions, each tied to a measured result."""
    last, nxt = series.iloc[-1], future.iloc[0]
    month = future.index[0]
    change = (nxt - last) / last * 100
    booked = history.loc[history["invoice_date"].dt.to_period("M") ==
                         month.to_period("M"), "revenue"].sum()
    word = "below" if change < 0 else "above"
    first = (f"Plan stock for about {money(nxt)} in {month:%B}, "
             f"{abs(change):.0f}% {word} {series.index[-1]:%B}.")
    if booked > 0 and nxt > 0:
        first += f" {money(booked)} ({booked / nxt * 100:.0f}%) is already booked."

    later = future.iloc[1:]
    if later.mean() < nxt:
        second = (f"Plan offers for {later.index[0]:%B}–{later.index[-1]:%B}, "
                  f"forecast at {money(later.iloc[0])} and {money(later.iloc[1])}.")
    else:
        second = (f"Check product availability for {later.index[0]:%B}–"
                  f"{later.index[-1]:%B}, forecast to rise to {money(later.max())}.")

    result = [("cart", first), ("tag", second)]
    risk = at_risk(history)
    if risk and risk[0]:
        result.append(("users",
                       f"Win back {risk[0]:,} At Risk customers, who spent "
                       f"{money(risk[1])} in the past."))
    return result