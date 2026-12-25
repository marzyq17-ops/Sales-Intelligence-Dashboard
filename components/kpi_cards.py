"""KPI cards and insight rows drawn with HTML and inline SVG icons."""
import html

import streamlit as st

COLOURS = {"blue": "#4361EE", "teal": "#14B8A6", "purple": "#8B5CF6",
           "coral": "#F43F5E", "green": "#10B981"}

ICONS = {
    "wallet": '<path d="M3 7h16v12H3zM3 7l12-3v3M15 13h4"/>',
    "cart": '<path d="M3 4h3l2 11h10l2-8H7M9 20h.01M17 20h.01"/>',
    "users": '<path d="M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6M3 20c0-4 3-6 6-6s6 2 6 6'
             'M16 5a3 3 0 0 1 0 6M18 15c2 1 3 3 3 5"/>',
    "tag": '<path d="M4 4h8l8 8-8 8-8-8zM8 8h.01"/>',
    "return": '<path d="M9 7L4 12l5 5M4 12h11a5 5 0 0 1 0 10"/>',
    "refresh": '<path d="M20 12a8 8 0 1 1-3-6M17 2v5h-5"/>',
    "trend": '<path d="M4 20v-7M10 20V9M16 20v-5M22 20V4"/>',
    "trophy": '<path d="M7 4h10v5a5 5 0 0 1-10 0zM7 6H4v2a3 3 0 0 0 3 3M17 6h3v2'
              'a3 3 0 0 1-3 3M12 14v4M8 20h8"/>',
    "alert": '<path d="M12 4l9 16H3zM12 10v4M12 17h.01"/>',
}


def icon(name, colour):
    c = COLOURS[colour]
    return (f'<span class="ico" style="background:{c}1F"><svg viewBox="0 0 24 24" '
            f'fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</svg></span>')


def sparkline(values, colour):
    values = [float(v) for v in values if v == v and v is not None]
    if len(values) < 2:
        return '<div class="spark"></div>'
    low, span = min(values), (max(values) - min(values)) or 1
    points = " ".join(f"{i * 100 / (len(values) - 1):.1f},"
                      f"{28 - (v - low) / span * 24:.1f}"
                      for i, v in enumerate(values))
    c = COLOURS[colour]
    return (f'<svg class="spark" viewBox="0 0 100 32" preserveAspectRatio="none">'
            f'<polygon points="0,32 {points} 100,32" fill="{c}" opacity="0.12"/>'
            f'<polyline points="{points}" fill="none" stroke="{c}" '
            f'stroke-width="2" vector-effect="non-scaling-stroke"/></svg>')


def kpi_row(cards):
    """cards: list of dicts with icon, colour, label, value, help, trend, note."""
    blocks = "".join(
        f'<div class="kpi" title="{html.escape(c["help"])}">'
        f'<div class="kpi-head">{icon(c["icon"], c["colour"])}'
        f'<span>{c["label"]}</span></div>'
        f'<div class="kpi-value">{c["value"]}</div>'
        f'<div class="kpi-note">{c.get("note", "&nbsp;")}</div>'
        f'{sparkline(c["trend"], c["colour"])}</div>'
        for c in cards)
    st.markdown(f'<div class="kpi-grid">{blocks}</div>', unsafe_allow_html=True)


def insight_list(items):
    rows = "".join(f'<div class="insight">{icon(name, colour)}'
                   f'<span>{html.escape(text)}</span></div>'
                   for colour, name, text in items)
    st.markdown(rows, unsafe_allow_html=True)