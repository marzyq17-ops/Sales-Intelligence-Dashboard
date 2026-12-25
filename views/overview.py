"""Executive Sales Overview: how are we performing?"""
import streamlit as st

from components.charts import (monthly_revenue, revenue_waterfall,
                               top_products_chart)
from components.kpi_cards import insight_list, kpi_row
from components.sidebar import filter_data
from components.styles import page_header
from modules.calculations import (comparison_periods, kpis, monthly_kpis,
                                  revenue_growth, top_products)
from modules.database import load_sales
from modules.insights import executive_insights, money

CHART = {"displayModeBar": False}

data = st.session_state["data"]
start, end = st.session_state["period"]
page_header("Executive Sales Overview", st.session_state["subtitle"], data)

# Same country and product filters, all dates: needed for last year's figures
full = load_sales()
first_date, last_date = full["invoice_date"].min(), full["invoice_date"].max()
history = filter_data(full, first_date, last_date,
                      st.session_state["country"], st.session_state["product"])

k = kpis(data)
monthly = monthly_kpis(data, start, end, last_date)
complete = monthly[~monthly["partial"].astype(bool)]
comparison = comparison_periods(
    start, end, first_date,
    st.session_state["period_type"] == "All periods")
growth = revenue_growth(history, comparison)
products = top_products(data)

if growth is None:
    note = '<span class="muted">No comparable period</span>'
else:
    css, arrow = ("up", "▲") if growth >= 0 else ("down", "▼")
    note = (f'<span class="{css}">{arrow} {abs(growth):.1f}%</span> '
            f'<span class="muted">{comparison[2]}</span>')

kpi_row([
    dict(icon="wallet", colour="blue", label="Net Revenue",
         value=money(k["net"]), note=note, trend=complete["net"],
         help="Gross sales minus returns (cancelled invoices)."),
    dict(icon="cart", colour="teal", label="Total Orders",
         value=f"{k['orders']:,}", trend=complete["orders"],
         help="Distinct sales invoices, cancellations excluded."),
    dict(icon="users", colour="purple", label="Total Customers",
         value=f"{k['customers']:,}", trend=complete["customers"],
         help="Distinct purchasing customers with a Customer ID."),
    dict(icon="tag", colour="blue", label="Avg. Order Value",
         value="N/A" if k["aov"] is None else f"£{k['aov']:,.0f}",
         trend=complete["aov"], help="Gross sales divided by sales orders."),
    dict(icon="return", colour="coral", label="Total Return Value",
         value=money(k["returns"]), trend=complete["returns"],
         help="Value of cancelled invoice lines."),
    dict(icon="refresh", colour="coral", label="Return Rate",
         value="N/A" if k["return_rate"] is None else f"{k['return_rate']:.1f}%",
         trend=complete["return_rate"],
         help="Returned units divided by units sold."),
])

left, right = st.columns([65, 35])
with left.container(border=True, key="card_trend", height=300):
    st.markdown('<p class="card-title">Monthly Net Revenue</p>',
                unsafe_allow_html=True)
    st.plotly_chart(monthly_revenue(monthly), config=CHART)
with right.container(border=True, key="card_insights", height=300):
    st.markdown('<p class="card-title">Executive Insights</p>',
                unsafe_allow_html=True)
    insight_list(executive_insights(k, growth, comparison, products))

left, right = st.columns(2)
with left.container(border=True, key="card_products", height=270):
    st.markdown('<p class="card-title">Top 5 Products by Revenue</p>',
                unsafe_allow_html=True)
    if products.empty:
        st.info("No product has positive net revenue for this selection.")
    else:
        st.plotly_chart(top_products_chart(products), config=CHART)
with right.container(border=True, key="card_waterfall", height=270):
    st.markdown('<p class="card-title">Revenue Breakdown</p>',
                unsafe_allow_html=True)
    st.plotly_chart(revenue_waterfall(k), config=CHART)