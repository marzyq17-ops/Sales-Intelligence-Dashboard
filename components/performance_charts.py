"""Plotly charts for the Sales Performance Analysis page."""
import plotly.graph_objects as go

TEAL, PURPLE, CORAL = "#14B8A6", "#8B5CF6", "#F43F5E"


def _style(fig, height):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8),
                      paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(color="#0F172A"))
    return fig


def _short(names, length=24):
    return [n.title() if len(n) <= length else n.title()[:length - 1] + "…"
            for n in names]


def pareto(revenue, n):
    """Top n products as bars, cumulative share of ALL product revenue as a line."""
    top = revenue.head(n)
    share = top.cumsum() / revenue.sum() * 100
    names = _short(top.index, 16)
    full = [name.title() for name in top.index]
    fig = go.Figure(go.Bar(
        x=names, y=top, name="Product Revenue", marker_color=TEAL,
        customdata=full,
        hovertemplate="%{customdata}<br>£%{y:,.0f}<extra></extra>"))
    fig.add_scatter(x=names, y=share, name="Cumulative Revenue %", yaxis="y2",
                    mode="lines+markers+text", line=dict(color=PURPLE, width=3),
                    marker=dict(size=9, color="white",
                                line=dict(color=PURPLE, width=2)),
                    text=[f"{v:.1f}%" for v in share], textposition="top center",
                    hovertemplate="%{y:.1f}% of revenue<extra></extra>")
    limit = (int(share.max() * 1.25) // 5 + 1) * 5   # tidy right-axis steps
    fig.update_layout(
        yaxis=dict(tickprefix="£", tickformat="~s", gridcolor="#E2E8F0"),
        yaxis2=dict(overlaying="y", side="right", ticksuffix="%",
                    range=[0, limit], dtick=limit / 5, showgrid=False),
        legend=dict(orientation="h", y=1.12, x=0))
    return _style(fig, 290)


def donut(labels, values, colours, total):
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.6, sort=False,
        marker_colors=colours, textinfo="percent",
        hovertemplate="%{label}: %{value:,} customers<extra></extra>"))
    fig.add_annotation(text=f"<b>{total:,}</b><br>Customers", showarrow=False,
                       font_size=15)
    fig.update_layout(legend=dict(y=0.5, x=1))
    return _style(fig, 230)


def growth_bars(growth):
    data = growth.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=data, y=_short(data.index), orientation="h",
        marker_color=[TEAL if v >= 0 else CORAL for v in data],
        text=[f"{v:+.0f}%" for v in data], textposition="outside",
        cliponaxis=False,
        hovertemplate="%{y}<br>%{x:+.1f}%<extra></extra>"))
    low, high = min(data.min(), 0), max(data.max(), 0)
    pad = (high - low) * 0.22 or 10
    fig.update_xaxes(visible=False, range=[low - pad, high + pad])
    fig.update_yaxes(ticklabelstandoff=4)
    return _style(fig, 210)


def returns_bars(table):
    data = table.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=data["units"], y=_short(data.index), orientation="h",
        marker_color=CORAL, text=[f"{v:,.0f} units" for v in data["units"]],
        textposition="outside", cliponaxis=False,
        customdata=["N/A" if r != r else f"{r:.1f}%" for r in data["rate"]],
        hovertemplate="%{y}<br>%{x:,} units<br>Return rate: %{customdata}"
                      "<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, data["units"].max() * 1.45])
    return _style(fig, 210)