"""Sales Performance Analysis: what is driving our performance?"""
import html

import pandas as pd
import streamlit as st

from components.kpi_cards import ICONS, kpi_row
from components.performance_charts import (donut, growth_bars, pareto,
                                           returns_bars)
from components.sidebar import filter_data
from components.styles import page_header
from modules.calculations import comparison_periods
from modules.database import load_sales
from modules.insights import money
from modules.performance import (customer_mix, first_purchases, growth_table,
                                 most_returned, period_label, period_rows,
                                 product_revenue, rfm_mix)
from modules.performance import without_reissued

CHART = {"displayModeBar": False}
ICONS["pin"] = ('<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/>'
                '<path d="M12 10h.01"/>')
SEGMENT_COLOURS = {"Champions": "#14B8A6", "Loyal": "#4361EE",
                   "New or occasional": "#8B5CF6", "Needs attention": "#F59E0B",
                   "At risk": "#F43F5E", "Inactive": "#94A3B8"}


def card(column, key, title, height):
    box = column.container(border=True, key=f"card_{key}", height=height)
    box.markdown(f'<p class="card-title">{title}</p>', unsafe_allow_html=True)
    return box


def long_text(text):
    return (f'<span style="font-size:1.1rem;line-height:1.3;display:block;'
            f'min-height:2.6rem">{html.escape(text)}</span>')


full = load_sales()
first_date = full["invoice_date"].min()
history = filter_data(full, first_date, full["invoice_date"].max(),
                      st.session_state["country"], st.session_state["product"])

# "All periods" has no earlier year, so this page then compares Jan-Nov
all_periods = st.session_state["period_type"] == "All periods"
start, end = st.session_state["period"]
comparison = comparison_periods(start, end, first_date, all_periods)
if all_periods:
    start, end = "2011-01-01", "2011-11-30"

data = period_rows(history, start, end)
previous = None
subtitle = f"{period_label(start, end)} • No comparable previous period"
if comparison:
    previous = period_rows(history, *comparison[1])
    subtitle = f"{period_label(start, end)} vs {period_label(*comparison[1])}"

page_header("Sales Performance Analysis", subtitle, data)

sales = data[data["is_cancellation"] == 0]
returns = data[data["is_cancellation"] == 1]
first_dates = first_purchases(full)
returning, new = customer_mix(data, first_dates, start)
active = returning + new

# ---------- KPI cards ----------
month = data["invoice_date"].dt.to_period("M")
full_month = month.dt.end_time.dt.normalize() <= full["invoice_date"].max()
complete = data[full_month]

units = data.groupby("description")["quantity"].sum()   # returns deducted
best = units.idxmax()
markets = data.groupby("country")["revenue"].sum()
market = markets.idxmax()


def monthly(rows, column, how="sum"):
    return rows.groupby(rows["invoice_date"].dt.to_period("M"))[column].agg(how)


old = complete[complete["customer_id"].map(first_dates) < pd.Timestamp(start)]
return_value = -returns["revenue"].sum()
return_note, return_colour = "&nbsp;", "teal"
if previous is not None:
    last_year = -previous.loc[previous["is_cancellation"] == 1, "revenue"].sum()
    if last_year > 0:
        change = (return_value - last_year) / last_year * 100
        css, arrow = ("down", "▲") if change > 0 else ("up", "▼")
        return_colour = "coral" if change > 0 else "teal"
        return_note = (f'<span class="{css}">{arrow} {abs(change):.1f}%</span> '
                       '<span class="muted">vs last year</span>')

kpi_row([
    dict(icon="trophy", colour="teal", label="Best Seller by Units",
         value=long_text(best.title()),
         note=f'<span class="muted">{units.max():,} units</span>',
         trend=monthly(complete[complete["description"] == best], "quantity"),
         help="Most units sold after deducting returns."),
    dict(icon="users", colour="teal", label="Returning Customers",
         value="N/A" if not active else f"{returning / active * 100:.1f}%",
         note=f'<span class="muted">{returning:,} of {active:,}</span>',
         trend=monthly(old, "customer_id", "nunique"),
         help="Active customers who also bought before this period."),
    dict(icon="return", colour=return_colour, label="Total Return Value",
         value=money(return_value), note=return_note,
         trend=-monthly(complete.assign(
             r=complete["revenue"].where(complete["is_cancellation"] == 1, 0)),
             "r"),
         help="Value of cancelled invoice lines."),
    dict(icon="pin", colour="teal", label="Top Market",
         value=long_text(market),
         note=f'<span class="muted">{money(markets.max())} net revenue</span>',
         trend=monthly(complete[complete["country"] == market], "revenue"),
         help="Country with the highest net revenue."),
])

# ---------- Pareto and customer mix ----------
left, right = st.columns([60, 40])
box = card(left, "pareto", "Category Revenue Contribution", 440)
revenue = product_revenue(data)
if revenue.empty:
    box.info("No positive category revenue for this selection.")
else:
    box.plotly_chart(pareto(revenue, len(revenue)), config=CHART)
    to_80 = int((revenue.cumsum() < revenue.sum() * 0.8).sum()) + 1
    box.caption(f"{to_80} of {len(revenue)} categories generate 80% of "
                "revenue.")

box = card(right, "mix", "Customer Mix", 440)
tab_new, tab_rfm = box.tabs(["New vs Returning", "RFM Segments"])
with tab_new:
    if active:
        st.plotly_chart(donut(["Returning", "New"], [returning, new],
                              ["#14B8A6", "#8B5CF6"], active), config=CHART)
    else:
        st.info("No identified customers in this selection.")
    st.caption("Excludes sales without a Customer ID. History starts Dec 2009.")
with tab_rfm:
    segments = rfm_mix(data)
    if segments is None:
        st.info("Run src/04_rfm.py first.")
    elif not segments.empty:
        st.plotly_chart(donut(list(segments.index), list(segments),
                              [SEGMENT_COLOURS[s] for s in segments.index],
                              int(segments.sum())), config=CHART)
        st.caption("Segments are based on each customer's full history.")

# ---------- Three analytical charts ----------
one, two, three = st.columns(3)
for column, key, title, field, minimum, top in [
        (one, "pgrowth", "Category Revenue Growth", "category", 1000, None),
        (two, "mgrowth", "Market Growth", "country", 5000, None)]:
    box = card(column, key, title, 300)
    growth = (pd.Series(dtype=float) if previous is None else
              growth_table(data, previous, field, minimum, top))
    if growth.empty:
        box.info("N/A: no comparable previous period for this selection.")
    else:
        box.plotly_chart(growth_bars(growth), config=CHART)
        box.caption("Categories with at least £1,000 last year."
                    if field == "category" else
                    f"Markets with at least £{minimum:,} last year.")

box = card(three, "returned", "Most Returned Products", 300)
# Affects this chart only: totals and forecast are unchanged
HIDDEN = "MEDIUM CERAMIC TOP STORAGE JAR"
shown = without_reissued(data[data["description"] != HIDDEN])
table = most_returned(shown)
hidden_units = -returns.loc[returns["description"] == HIDDEN, "quantity"].sum()
if table.empty:
    box.info("No other returns in this selection.")
else:
    box.plotly_chart(returns_bars(table), config=CHART)
    box.caption("Excludes cancellations billed again within 24 hours.")
if hidden_units > 0:
    box.caption(f"Not shown: Medium Ceramic Top Storage Jar "
                f"({hidden_units:,} returned units).")
