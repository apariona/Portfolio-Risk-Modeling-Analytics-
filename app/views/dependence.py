"""Industry Dependence & Diversification page: how co-movement and diversification change over time and in stress."""
import plotly.graph_objects as go
import streamlit as st

import state
import theme
from blackswan import analytics as an
from blackswan.analytics import EPISODES


def _timeline(series, title, fmt, color):
    fig = go.Figure(go.Scatter(x=series.index, y=series, mode="lines", line=dict(color=color, width=2),
                               hovertemplate=f"%{{y:{fmt}}}<extra></extra>"))
    for start, end in EPISODES.values():
        fig.add_vrect(x0=start, x1=end, fillcolor="rgba(255,255,255,0.06)", line_width=0)
    fig.update_layout(title=title, showlegend=False, margin=dict(t=40, b=30))
    return fig


def _heatmap(matrix, title):
    labels = list(matrix.columns)
    fig = go.Figure(go.Heatmap(z=matrix.to_numpy(), x=labels, y=labels, zmin=-1, zmax=1, colorscale=theme.DIVERGING,
                               xgap=1, ygap=1, colorbar=dict(title="ρ", thickness=10, tickfont=dict(color=theme.INK_2)),
                               hovertemplate="%{y} · %{x}<br>ρ = %{z:.2f}<extra></extra>"))
    fig.update_layout(title=title, hovermode="closest", yaxis=dict(autorange="reversed", showgrid=False),
                      xaxis=dict(showgrid=False, tickangle=-60))
    return fig


def render():
    name, _, weights, key = state.selection()
    panel, _ = state.panel()
    held = list(an.weight_vector(panel, weights).index)
    theme.header("Industry Dependence & Diversification", "When does diversification stop working?",
                 f"{name}: rolling co-movement among the held industries and the volatility reduction the allocation "
                 "actually delivered. Shaded bands mark the four replay episodes.")
    if len(held) < 2:
        st.info("A single-industry portfolio has no diversification to measure.")
        return

    window = st.segmented_control("Rolling window", [21, 63, 126, 252], default=63,
                                  format_func=lambda d: {21: "1 month", 63: "3 months", 126: "6 months", 252: "1 year"}[d]) or 63
    rolling = state.rolling_dependence(key, window)
    latest = rolling.iloc[-1]
    theme.cards([
        ("Average pairwise correlation", f"{latest['mean_pair_correlation']:.2f}",
         f"Range {rolling['mean_pair_correlation'].min():.2f} – {rolling['mean_pair_correlation'].max():.2f}"),
        ("Diversification ratio", f"{latest['diversification_ratio']:.2f}",
         f"Range {rolling['diversification_ratio'].min():.2f} – {rolling['diversification_ratio'].max():.2f}"),
        ("Portfolio daily volatility", theme.pct(latest["portfolio_vol"]), f"Window ending {rolling.index[-1].date()}"),
    ])
    st.write("")
    theme.chart(_timeline(rolling["mean_pair_correlation"], "Average pairwise correlation among held industries", ".2f",
                          theme.SLOTS[0]), height=260)
    theme.chart(_timeline(rolling["diversification_ratio"], "Diversification ratio (1 = no volatility reduction)", ".2f",
                          theme.SLOTS[2]), height=260)
    theme.chart(_timeline(100 * rolling["portfolio_vol"], "Portfolio daily volatility, %", ".2f", theme.SLOTS[1]),
                height=260)
    theme.note("<b>Why the panels move together.</b> When volatility surges, measured correlation tends to rise even if "
               "the underlying relationship is unchanged, so the top and bottom panels often spike together. Phase I-B "
               "will test whether updating correlations improves risk forecasts beyond updating volatility. Nothing on "
               "this page identifies causal contagion or measures systemic risk in the regulatory sense.")

    st.subheader("Calm versus stress")
    episode = st.segmented_control("Stress episode", list(EPISODES), default="GFC autumn") or "GFC autumn"
    replay = state.replay(key, *EPISODES[episode])
    div = replay["diversification"].set_index("segment")
    columns = tuple(held)
    left, right = st.columns(2)
    with left:
        theme.chart(_heatmap(state.correlation(columns, div.loc["Preceding", "first_date"], div.loc["Preceding", "last_date"]),
                             f"Preceding window · {div.loc['Preceding', 'first_date']} → {div.loc['Preceding', 'last_date']}"),
                    height=520 if len(held) > 12 else 420)
    with right:
        theme.chart(_heatmap(state.correlation(columns, div.loc["Event", "first_date"], div.loc["Event", "last_date"]),
                             f"{episode} · {div.loc['Event', 'first_date']} → {div.loc['Event', 'last_date']}"),
                    height=520 if len(held) > 12 else 420)
