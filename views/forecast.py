"""Sales Forecast & Recommendations: what should we do next?"""
import pandas as pd
import streamlit as st

from components.forecast_charts import forecast_chart, test_chart
from components.kpi_cards import ICONS, insight_list, kpi_row
from components.sidebar import filter_data
from components.styles import page_header
from modules.database import load_sales
from modules.forecasting import (MIN_ACTIVE_MONTHS, evaluate, forecast,
                                 has_enough_history, monthly_series,
                                 recommendations)
from modules.insights import money

CHART = {"displayModeBar": False}
ICONS["calendar"] = '<path d="M4 6h16v14H4zM4 10h16M8 3v5M16 3v5"/>'
ICONS["layers"] = '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>'
ICONS["arrow"] = '<path d="M3 17l6-6 4 4 8-8M15 7h6v6"/>'
ICONS["target"] = ('<path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z'
                   'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"/>')


def card(column, key, title, height):
    box = column.container(border=True, key=f"card_{key}", height=height)
    box.markdown(f'<p class="card-title">{title}</p>', unsafe_allow_html=True)
    return box


# Country and product filters apply; the forecast always uses all complete months
full = load_sales()
history = filter_data(full, full["invoice_date"].min(), full["invoice_date"].max(),
                      st.session_state["country"], st.session_state["product"])
series = monthly_series(history)
future = forecast(series)
period = f"{future.index[0]:%b %Y} – {future.index[-1]:%b %Y}"
enough = has_enough_history(series)

export = pd.DataFrame({"month": future.index.strftime("%Y-%m"),
                       "forecast_gbp": future.round(2).to_numpy(),
                       "model": "Seasonal naive",
                       "country": st.session_state["country"],
                       "product": st.session_state["product"]})
if not enough:
    st.markdown('<p class="page-title">Sales Forecast & Recommendations</p>',
                unsafe_allow_html=True)
    st.warning("Not enough history to forecast this selection. It needs sales in "
               f"at least {MIN_ACTIVE_MONTHS} of 24 months, including the last "
               "three. Choose a wider country or product filter.")
    st.stop()

page_header("Sales Forecast & Recommendations", f"Forecast period • {period}",
            export)

result = evaluate(series)
last = series.iloc[-1]
growth = (future.iloc[0] - last) / last * 100
css, arrow = ("up", "▲") if growth >= 0 else ("down", "▼")

kpi_row([
    dict(icon="calendar", colour="purple",
         label=f"{future.index[0]:%B} Forecast", value=money(future.iloc[0]),
         trend=series.iloc[-12:], help="Forecast net revenue for next month."),
    dict(icon="layers", colour="purple", label="3-Month Forecast",
         value=money(future.sum()), trend=series.iloc[-12:],
         help="Total of the three forecast months."),
    dict(icon="arrow", colour="purple", label="Expected Growth",
         value=f"{growth:+.1f}%",
         note=(f'<span class="{css}">{arrow}</span> <span class="muted">'
               f'vs {series.index[-1]:%b %Y}</span>'), trend=[],
         help="Next month forecast compared with the last complete month."),
    dict(icon="target", colour="purple", label="Forecast MAE",
         value=money(result["mae"]),
         note='<span class="muted">Sep–Nov 2011 test</span>', trend=[],
         help="Average absolute error on months the model did not see."),
])

box = card(st, "forecast", "Monthly Net Revenue", 380)
box.plotly_chart(forecast_chart(series, future), config=CHART)

one, two, three = st.columns(3)
box = card(one, "test", "Actual vs Predicted", 310)
box.plotly_chart(test_chart(result["actual"], result["predicted"]), config=CHART)

box = card(two, "reliability", "Forecast Reliability", 310)
rows = [("Method", "Seasonal naive"),
        ("Test error, Sep–Nov 2011 (MAE)", money(result["mae"])),
        ("Test error (MAPE)", f"{result['mape']:.2f}%"),
        ("RMSE", money(result["rmse"]))]
if result["backtest"] is not None:
    rows.append((f"Average over {result['windows']} past periods (MAPE)",
                 f"{result['backtest']:.2f}%"))
table = "".join(f'<tr><td style="padding:3px 8px">{a}</td>'
                f'<td style="padding:3px 8px;text-align:right"><b>{b}</b></td></tr>'
                for a, b in rows)
box.markdown(f'<table style="width:100%;font-size:0.85rem">{table}</table>',
             unsafe_allow_html=True)
if max(result["mape"], result["backtest"] or 0) > 20:
    box.warning("Low reliability for this selection: use with caution.")
else:
    box.caption("No prediction range is shown: two years of data are too few.")

box = card(three, "summary", "Forecast Summary", 310)
body = "".join(f'<tr><td>{m:%b %Y}</td><td style="text-align:right">'
               f'{money(v)}</td></tr>' for m, v in future.items())
box.markdown(
    f'<table style="width:100%"><tr><th>Period</th>'
    f'<th style="text-align:right">Forecast</th></tr>{body}'
    f'<tr style="background:#EDE9FE;font-weight:700"><td>Total</td>'
    f'<td style="text-align:right">{money(future.sum())}</td></tr></table>',
    unsafe_allow_html=True)
box.caption("Uses all complete months. The date filter does not apply here.")