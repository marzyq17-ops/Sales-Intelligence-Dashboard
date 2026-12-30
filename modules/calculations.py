"""KPI calculations. All values come from the filtered transactions."""
import pandas as pd


def kpis(df):
    sales = df[df["is_cancellation"] == 0]
    returns = df[df["is_cancellation"] == 1]
    gross = sales["revenue"].sum()
    return_value = -returns["revenue"].sum()
    orders = sales["invoice"].nunique()
    units_sold = sales["quantity"].sum()
    return {
        "gross": gross,
        "returns": return_value,
        "net": gross - return_value,
        "orders": orders,
        "customers": sales["customer_id"].nunique(),
        "aov": gross / orders if orders else None,
        "return_rate": (-returns["quantity"].sum() / units_sold * 100
                        if units_sold else None),
    }


def monthly_kpis(df, start, end, last_date):
    """One row per month, marking months that are not fully covered."""
    months = df["invoice_date"].dt.to_period("M")
    table = pd.DataFrame({month: kpis(group)
                          for month, group in df.groupby(months)}).T
    covered_end = min(pd.Timestamp(end), last_date.normalize())
    table["partial"] = [
        m.start_time < pd.Timestamp(start) or m.end_time.normalize() > covered_end
        for m in table.index]
    return table


def comparison_periods(start, end, first_date, all_periods):
    """Return (current, previous, label) or None if there is no fair match."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    label = "YoY"
    if all_periods:   # compare complete months only
        start, end = pd.Timestamp("2011-01-01"), pd.Timestamp("2011-11-30")
        label = "YoY · Jan–Nov"
    year = pd.DateOffset(years=1)
    previous = (start - year, end - year)
    too_long = (end - start).days > 366
    if too_long or previous[0] < first_date.normalize():
        return None
    return (start, end), previous, label


def revenue_growth(history, comparison):
    """Percentage change in net revenue against the same dates last year."""
    if comparison is None:
        return None
    totals = []
    for start, end in comparison[:2]:
        rows = ((history["invoice_date"] >= start) &
                (history["invoice_date"] < end + pd.Timedelta(days=1)))
        totals.append(history.loc[rows, "revenue"].sum())
    current, previous = totals
    if previous <= 0:
        return None
    return (current - previous) / previous * 100


def top_products(df, n=5):
    """Categories ranked by net revenue (returns already deducted)."""
    table = (df.groupby("category", as_index=False, observed=True)["revenue"]
             .sum().query("revenue > 0").nlargest(n, "revenue"))
    name = table["category"].astype(str)
    return table.assign(description=name, stock_code=name)
