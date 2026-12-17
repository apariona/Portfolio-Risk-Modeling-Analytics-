"""Risk Models page: realized losses against three walk-forward 99% VaR forecasts, with formal backtests."""
import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import state
import theme

FIRST, LAST = dt.date(1987, 1, 2), dt.date(2020, 12, 31)


def _loss_chart(frame, models):
    fig = go.Figure()
    fig.add_scattergl(x=frame.index, y=100 * frame["loss"], name="Realized loss", mode="lines",
                      line=dict(color=theme.LOSS_COLOR, width=1), hovertemplate="%{y:.2f}%")
    for model in models:
        fig.add_scattergl(x=frame.index, y=100 * frame[model], name=f"{theme.MODEL_LABELS[model]} VaR", mode="lines",
                          line=dict(color=theme.MODEL_COLORS[model], width=2), hovertemplate="%{y:.2f}%")
    for model in models:
        hits = frame[frame["loss"] > frame[model]]
        fig.add_scattergl(x=hits.index, y=100 * hits["loss"], mode="markers", name=f"Breach · {theme.MODEL_LABELS[model]}",
                          marker=dict(color=theme.MODEL_COLORS[model], size=8, symbol="x-thin-open",
                                      line=dict(width=2, color=theme.MODEL_COLORS[model])),
                          hovertemplate="Breach %{y:.2f}%", showlegend=len(models) == 1)
    fig.update_layout(title="Daily portfolio loss versus forecast 99% Value-at-Risk", yaxis_title="Loss, % of portfolio")
    return fig


def _zone_strip(rolling):
    codes = rolling.apply(lambda s: np.select([s >= 10, s >= 5], [2, 1], 0)).T
    labels = [theme.MODEL_LABELS[m] for m in rolling.columns]
    scale = [[0, theme.ZONE_COLORS["green"]], [0.333, theme.ZONE_COLORS["green"]],
             [0.334, theme.ZONE_COLORS["yellow"]], [0.666, theme.ZONE_COLORS["yellow"]],
             [0.667, theme.ZONE_COLORS["red"]], [1, theme.ZONE_COLORS["red"]]]
    fig = go.Figure(go.Heatmap(z=codes.to_numpy(), x=rolling.index, y=labels, zmin=0, zmax=2, colorscale=scale,
                               showscale=False, customdata=rolling.T.to_numpy(), xgap=0, ygap=3,
                               hovertemplate="%{y}<br>%{x|%d %b %Y}<br>%{customdata} breaches in last 250 days<extra></extra>"))
    fig.update_layout(title="Basel-style traffic light · rolling 250 trading days", hovermode="closest",
                      yaxis=dict(autorange="reversed", showgrid=False), xaxis=dict(showgrid=False))
    return fig


def render():
    name, _, _, key = state.selection()
    theme.header("Risk Models", "Did yesterday's risk estimate hold?",
                 f"{name}: each day, three models forecast tomorrow's 99% one-day loss using only the previous 500 "
                 "trading days. A breach is a realized loss above the forecast. At 99%, about 1 day in 100 should breach.")

    left, right = st.columns([3, 2])
    with left:
        start, end = st.slider("Evaluation window", min_value=FIRST, max_value=LAST, value=(FIRST, LAST),
                               format="MMM YYYY")
    with right:
        models = st.pills("Models", list(theme.MODEL_COLORS), default=list(theme.MODEL_COLORS),
                          format_func=theme.MODEL_LABELS.get, selection_mode="multi") or list(theme.MODEL_COLORS)

    frame = state.forecast_frame(key).loc[str(start):str(end)]
    if len(frame) < 20:
        st.warning("Select a window of at least 20 trading days.")
        return
    result = state.evaluation(key, str(start), str(end))
    scores = result["scores"].set_index("model")
    tests = result["backtests"].set_index("model")

    expected = 0.01 * len(frame)
    theme.cards([(theme.MODEL_LABELS[m], f"{int(scores.loc[m, 'breaches'])} breaches",
                  f"{scores.loc[m, 'breach_rate_pct']:.2f}% of {len(frame):,} days · expected ≈ {expected:.0f}")
                 for m in theme.MODEL_COLORS])
    st.write("")
    theme.chart(_loss_chart(frame, models), height=430)

    if "rolling_exceptions" in result and len(result["rolling_exceptions"]):
        theme.chart(_zone_strip(result["rolling_exceptions"][list(theme.MODEL_COLORS)]), height=210)
        st.markdown(" &nbsp; ".join(theme.zone_chip(z) + f" <span style='color:{theme.INK_2}'>{r}</span>"
                                    for z, r in (("green", "0–4 breaches"), ("yellow", "5–9"), ("red", "10+"))),
                    unsafe_allow_html=True)

    st.subheader("Model scorecard")
    rows = []
    for m in theme.MODEL_COLORS:
        t = tests.loc[m]
        rows.append({"Model": theme.MODEL_LABELS[m], "Breaches": int(t["exceptions"]), "Expected": round(t["expected"], 1),
                     "Breach rate": t["rate"], "Mean VaR": scores.loc[m, "mean_VaR_pct"] / 100,
                     "Quantile loss (bp)": scores.loc[m, "mean_quantile_loss_bp"],
                     "Coverage test p": t["p_uc"], "Clustering test p": t["p_ind"],
                     "P(breach | breach yesterday)": t["pi11"],
                     "Red-zone share": t.get("tl_share_red", np.nan), "Warnings": t["warnings"] or ""})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={
        "Breach rate": st.column_config.NumberColumn(format="percent"),
        "Mean VaR": st.column_config.NumberColumn(format="percent"),
        "Quantile loss (bp)": st.column_config.NumberColumn(format="%.2f"),
        "Coverage test p": st.column_config.NumberColumn(format="%.2e", help="Kupiec: is the breach rate 1%?"),
        "Clustering test p": st.column_config.NumberColumn(format="%.2e", help="Christoffersen: do breaches cluster?"),
        "P(breach | breach yesterday)": st.column_config.NumberColumn(format="percent"),
        "Red-zone share": st.column_config.NumberColumn(format="percent")})
    theme.note("<b>How to read it.</b> Fewer breaches and a lower quantile loss can point to different models: "
               "quantile loss rewards a tight threshold that rarely misses badly, while breach counts reward caution. "
               "Small p-values reject correct coverage or independence. The formal tests are independently "
               "unreviewed (D-006); the traffic light is a diagnostic in the style of the Basel framework, "
               "not a regulatory determination.")
