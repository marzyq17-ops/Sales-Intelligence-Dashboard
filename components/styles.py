"""Custom CSS and the page header."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700;800&display=swap');
.stApp p, .stApp h1, .kpi, .insight {font-family:'Inter', "Source Sans Pro", sans-serif;}
.block-container {padding: 1.5rem 2rem; max-width: 100%;}
header[data-testid="stHeader"] {background: transparent;}
section[data-testid="stSidebar"][data-collapsed="false"] {min-width: 250px;}

.brand {display:flex; align-items:center; gap:12px; font-size:1.35rem;
        font-weight:700; line-height:1.2; margin-bottom:1.2rem;}
.bars {display:flex; align-items:flex-end; gap:4px; height:34px;}
.bars i {display:block; width:8px; background:#4361EE; border-radius:2px;}
.bars i:nth-child(1) {height:40%;}
.bars i:nth-child(2) {height:68%;}
.bars i:nth-child(3) {height:100%;}

[class*="st-key-nav_"] a {border-radius:10px; padding:0.55rem 0.8rem;}
[class*="st-key-nav_active"] a {background:#2563EB !important;}
[class*="st-key-nav_"] a * {color:#FFFFFF !important;}

.filter-title {font-weight:700; letter-spacing:0.06em; margin:0;}
.latest {margin-top:1.5rem; font-size:0.85rem; color:#94A3B8;}

.page-title {font-size:2rem !important; font-weight:800; color:#0F172A; margin:0;}
.page-subtitle {color:#64748B; margin:0;}

[class*="st-key-card_"] {background:#FFFFFF; border-color:#E2E8F0;
    border-radius:14px; box-shadow:0 2px 8px rgba(15,23,42,0.05);}
.card-title {font-size:1.15rem !important; font-weight:700; margin:0;}

.kpi-grid {display:grid; gap:12px; margin-bottom:0.5rem;
    grid-template-columns:repeat(auto-fit, minmax(130px, 1fr));}
.kpi {background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px;
    padding:12px 10px; box-shadow:0 2px 8px rgba(15,23,42,0.05);
    transition:box-shadow 0.2s;}
.kpi:hover {box-shadow:0 6px 16px rgba(15,23,42,0.10);}
.kpi-head {display:flex; align-items:center; gap:8px; font-weight:600;
    font-size:0.85rem; color:#0F172A;}
.kpi-value {font-size:1.45rem; font-weight:800; color:#0F172A;}
.kpi-note {font-size:0.75rem;}
.spark {width:100%; height:32px; display:block;}
.up {color:#10B981; font-weight:700;}
.down {color:#F43F5E; font-weight:700;}
.muted {color:#64748B;}
.ico {display:inline-flex; flex:none; width:32px; height:32px;
    border-radius:8px; align-items:center; justify-content:center;}
.ico svg {width:19px; height:19px;}
.insight {display:flex; align-items:center; gap:12px; padding:14px 0;
    border-bottom:1px solid #E2E8F0; color:#0F172A;}
    [data-testid="stCaptionContainer"] {display:none !important;}
</style>
"""


def apply_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title, subtitle, data):
    left, right = st.columns([5, 1], vertical_alignment="center")
    left.markdown(f'<p class="page-title">{title}</p>'
                  f'<p class="page-subtitle">{subtitle}</p>',
                  unsafe_allow_html=True)
    # The CSV is only built when the button is clicked
    box = right.container(horizontal=True, horizontal_alignment="right")
    box.download_button("Export CSV",
                        data=lambda: data.to_csv(index=False).encode("utf-8"),
                        file_name="sales_data.csv", mime="text/csv",
                        icon=":material/download:", type="primary",
                        disabled=data.empty)
    if data.empty:
        st.warning("No transactions match these filters. Try Reset filters.")
        st.stop()