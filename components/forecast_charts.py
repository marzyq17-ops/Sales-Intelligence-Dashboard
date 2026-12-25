"""Plotly charts for the Forecast page."""
import plotly.graph_objects as go

from modules.insights import money

BLUE, PURPLE = "#4361EE", "#8B5CF6"


def _line(series, name, colour, dash=None, labels=True):
    return go.Scatter(
        x=[f"{m:%b %y}" for m in series.index], y=series, name=name,
        mode="lines+markers+text" if labels else "lines+markers",
        line=dict(color=colour, width=3, dash=dash),
        marker=dict(size=9, color="white", line=dict(color=colour, width=2)),
        text=[money(v) for v in series], textposition="top center",
        hovertemplate="%{x}<br>£%{y:,.0f}<extra>" + name + "</extra>")


def _style(fig, height):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8),
                      paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(color="#0F172A"),
                      legend=dict(orientation="h", y=-0.15, x=0.5,
                                  xanchor="center"))
    fig.update_yaxes(tickprefix="£", tickformat="~s", gridcolor="#E2E8F0",
                     rangemode="tozero")
    return fig


def forecast_chart(series, future):
    recent = series.iloc[-12:]
    fig = go.Figure()
    fig.add_trace(_line(recent, "Actual", BLUE))
    fig.data[0].update(fill="tozeroy", fillcolor="rgba(67,97,238,0.12)")
    # Dashed link from the last actual month to the first forecast month
    fig.add_scatter(x=[f"{recent.index[-1]:%b %y}", f"{future.index[0]:%b %y}"],
                    y=[recent.iloc[-1], future.iloc[0]], mode="lines",
                    line=dict(color=PURPLE, dash="dash", width=2),
                    showlegend=False, hoverinfo="skip")
    fig.add_trace(_line(future, "Forecast", PURPLE, "dash"))
    fig.update_yaxes(range=[0, max(recent.max(), future.max()) * 1.2])
    fig.update_xaxes(range=[-0.5, len(recent) + len(future) - 0.5])
    fig = _style(fig, 330)
    fig.update_layout(legend=dict(y=1.12))
    return fig


def test_chart(actual, predicted):
    fig = go.Figure([_line(actual, "Actual", BLUE, labels=False),
                     _line(predicted, "Predicted", PURPLE, "dash", labels=False)])
    return _style(fig, 220)