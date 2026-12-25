"""Plotly charts."""
import plotly.graph_objects as go

from modules.insights import money

BLUE, TEAL, CORAL = "#4361EE", "#14B8A6", "#F43F5E"


def _style(fig, height):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8),
                      paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(color="#0F172A"), showlegend=False)
    return fig


def monthly_revenue(monthly):
       # Leave out December 2011: the data stops on 9 December
    if len(monthly) > 1 and str(monthly.index[-1]) == "2011-12":
        monthly = monthly.iloc[:-1]
    x = monthly.index.to_timestamp()
    y = monthly["net"].astype(float)
    partial = monthly["partial"].astype(bool)
    fig = go.Figure(go.Scatter(
        x=x, y=y.where(~partial), mode="lines+markers", fill="tozeroy",
        line=dict(color=BLUE, width=3), fillcolor="rgba(67,97,238,0.15)",
        hovertemplate="%{x|%b %Y}<br>£%{y:,.0f}<extra></extra>"))

    # Partial months: hollow marker and dashed line, so no false decline
    for pos in [i for i, flag in enumerate(partial) if flag]:
        near = [i for i in (pos - 1, pos) if i >= 0]
        fig.add_scatter(x=x[near], y=y.iloc[near], mode="lines", hoverinfo="skip",
                        line=dict(color=BLUE, dash="dot", width=2))
        fig.add_scatter(x=[x[pos]], y=[y.iloc[pos]], mode="markers",
                        marker=dict(size=10, color="white",
                                    line=dict(color=BLUE, width=2)),
                        hovertemplate="%{x|%b %Y} (partial)<br>£%{y:,.0f}"
                                      "<extra></extra>")
        fig.add_annotation(x=x[pos], y=y.iloc[pos], ax=-30, ay=-40,
                           text=f"{x[pos]:%b %Y} partial",
                           bordercolor=BLUE, bgcolor="white")
    fig.update_yaxes(tickprefix="£", tickformat="~s", gridcolor="#E2E8F0",
                     rangemode="tozero")
    fig.update_xaxes(tickformat="%b %y", showgrid=False)
    return _style(fig, 230)


def top_products_chart(products):
    data = products.iloc[::-1]
    names = data["description"].str.title().str.slice(0, 34)
    ranks = range(len(data), 0, -1)
    labels = [f"{rank}. {name}" for rank, name in zip(ranks, names)]
    fig = go.Figure(go.Bar(
        x=data["revenue"], y=labels, orientation="h", marker_color=TEAL,
        text=[money(v) for v in data["revenue"]], textposition="outside",
        cliponaxis=False, customdata=data["stock_code"],
        hovertemplate="%{y} (%{customdata})<br>£%{x:,.0f}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, data["revenue"].max() * 1.18])
    fig.update_layout(bargap=0.45)
    return _style(fig, 200)


def revenue_waterfall(k):
    values = [k["gross"], -k["returns"], k["net"]]
    fig = go.Figure(go.Waterfall(
        x=["Gross Revenue", "Returns", "Net Revenue"], y=values,
        measure=["relative", "relative", "total"],
        text=[money(v) for v in values], textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x}<br>%{text}<extra></extra>",
        increasing_marker_color=BLUE, decreasing_marker_color=CORAL,
        totals_marker_color=TEAL,
        connector_line=dict(color="#94A3B8", dash="dot")))
    fig.update_yaxes(visible=False, range=[0, max(k["gross"], 1) * 1.18])
    return _style(fig, 200)