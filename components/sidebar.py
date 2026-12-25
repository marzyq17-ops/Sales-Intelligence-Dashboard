"""Sidebar: logo, navigation and filters shared by all pages."""
import pandas as pd
import streamlit as st

PERIOD_TYPES = ["All periods", "Year", "Quarter", "Month", "Custom range"]
FILTER_KEYS = ["period_type", "year", "quarter", "month", "custom",
               "country", "product"]


def reset_filters():
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)


def keep_filters():
    """Stop Streamlit from forgetting a filter that is temporarily hidden."""
    for key in FILTER_KEYS:
        # The custom dates widget has a default value, so only save it when hidden
        visible = (key == "custom" and
                   st.session_state.get("period_type") == "Custom range")
        if key in st.session_state and not visible:
            st.session_state[key] = st.session_state[key]


@st.cache_data
def filter_options(_df):
    countries = sorted(_df["country"].unique())
    names = (_df[["stock_code", "description"]].drop_duplicates().astype(str)
             .sort_values("description"))
    products = dict(zip(names["stock_code"],
                        names["description"] + " (" + names["stock_code"] + ")"))
    return countries, products


def choose_period(df):
    """Return start date, end date and a label for the selected period."""
    first = df["invoice_date"].min().date()
    last = df["invoice_date"].max().date()
    kind = st.selectbox("Date range", PERIOD_TYPES, key="period_type")
    start, end, label = first, last, "All periods"

    if kind in ("Year", "Quarter", "Month"):
        freq = {"Year": "Y", "Quarter": "Q", "Month": "M"}[kind]
        periods = pd.period_range(first, last, freq=freq)[::-1]
        picked = st.selectbox(kind, [str(p) for p in periods],
                              key=kind.lower())
        period = pd.Period(picked, freq=freq)
        start = max(period.start_time.date(), first)
        end = min(period.end_time.date(), last)
        label = picked
    elif kind == "Custom range":
        dates = st.date_input("Dates", value=(first, last), min_value=first,
                              max_value=last, key="custom")
        if len(dates) == 2:
            start, end = dates
        label = "Custom range"
    return start, end, label


def filter_data(df, start, end, country, product):
    mask = ((df["invoice_date"] >= pd.Timestamp(start)) &
            (df["invoice_date"] < pd.Timestamp(end) + pd.Timedelta(days=1)))
    if country != "All countries":
        mask &= df["country"] == country
    if product != "All products":
        mask &= df["stock_code"] == product
    return df if mask.all() else df[mask]   # avoid a needless copy


def render_sidebar(df, pages, current):
    keep_filters()
    countries, products = filter_options(df)
    with st.sidebar:
        st.markdown('<div class="brand"><span class="bars"><i></i><i></i><i></i>'
                    '</span><span>Sales<br>Intelligence</span></div>',
                    unsafe_allow_html=True)
        for page, icon in pages:
            state = "active" if page.title == current else "idle"
            with st.container(key=f"nav_{state}_{page.title}"):
                st.page_link(page, label=page.title, icon=icon)

        st.markdown('<hr><p class="filter-title">FILTERS</p>',
                    unsafe_allow_html=True)
        start, end, label = choose_period(df)
        country = st.selectbox("Country", ["All countries"] + countries,
                               key="country")
        product = st.selectbox(
            "Product", ["All products"] + list(products), key="product",
            format_func=lambda code: products.get(code, code))
        st.button("Reset filters", icon=":material/refresh:",
                  on_click=reset_filters, type="tertiary")

        latest = df["invoice_date"].max()
        st.markdown(f'<div class="latest">Data up to {latest:%d %b %Y}</div>',
                    unsafe_allow_html=True)

    data = filter_data(df, start, end, country, product)
    subtitle = f"{start:%d %b %Y} – {end:%d %b %Y} • {label}"
    st.session_state["period"] = (start, end)
    return data, subtitle