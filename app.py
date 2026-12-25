"""Sales Intelligence dashboard. Run with: streamlit run app.py"""
import streamlit as st

from components.sidebar import render_sidebar
from components.styles import apply_styles
from modules.database import load_sales

st.set_page_config(page_title="Sales Intelligence", layout="wide",
                   initial_sidebar_state="expanded")
apply_styles()

overview = st.Page("views/overview.py", title="Overview", default=True)
performance = st.Page("views/performance.py", title="Performance")
forecast = st.Page("views/forecast.py", title="Forecast")

current = st.navigation([overview, performance, forecast], position="hidden")

data, subtitle = render_sidebar(
    load_sales(),
    [(overview, ":material/home:"),
     (performance, ":material/bar_chart:"),
     (forecast, ":material/trending_up:")],
    current.title)

st.session_state["data"] = data
st.session_state["subtitle"] = subtitle
current.run()