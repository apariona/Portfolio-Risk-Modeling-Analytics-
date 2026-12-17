"""Crisis Replay page: how the portfolio and its risk models behaved through a historical episode."""
import datetime as dt

import plotly.graph_objects as go
import streamlit as st

import state
import theme
from blackswan.analytics import EPISODES

CUSTOM = "Custom window"
CONTEXT = {
    "October 1987": "Includes the 19 October crash, the largest one-day fall in U.S. stock market history.",
    "Dot-com years": "The three-year unwinding of the technology bubble, a slow bear market rather than a single shock.",
    "GFC autumn": "Lehman Brothers' failure and the most acute phase of the global financial crisis.",
    "COVID onset": "The pandemic sell-off of February–March 2020, one of the fastest declines on record.",
}


def render():
    name, _, _, key = state.selection()
    theme.header("Crisis Replay", "How would this portfolio have lived through a crisis?",
                 f"{name}, replayed through a historical episode with the forecasts each model made at the time. "
                 "Episodes were chosen with hindsight for illustration and play no part in model selection.")

    episode = st.segmented_control("Episode", list(EPISODES) + [CUSTOM], default="GFC autumn") or "GFC autumn"
    if episode == CUSTOM:
        start, end = st.slider("Window", dt.date(1987, 1, 2), dt.date(2020, 12, 31),
                               (dt.date(2011, 7, 1), dt.date(2011, 10, 31)), format="MMM YYYY")
        start, end = str(start), str(end)
    else:
        start, end = EPISODES[episode]
        st.caption(CONTEXT[episode])

    try:
        result = state.replay(key, start, end)
    except ValueError as error:
        st.warning(str(error))
        return
    frame, scores = result["frame"], result["scores"].set_index("model")
    worst = result["worst_day"]

    theme.cards([
        ("Total return", theme.pct(result["total_return"], 1), f"{frame.index[0].date()} → {frame.index[-1].date()}"),
        ("Maximum drawdown", theme.pct(result["max_drawdown"], 1), "Peak-to-trough, daily rebalanced"),
        ("Worst day", theme.pct(-worst["loss"], 2), worst["date"]),
        ("Trading days", f"{len(frame)}", f"Expected breaches at 99% ≈ {0.01 * len(frame):.1f}"),
    ])
    st.write("")

    path = result["path"]
    left, right = st.columns(2)
    with left:
        fig = go.Figure(go.Scatter(x=path.index, y=path["wealth"], mode="lines", name="Value of 1 invested",
                                   line=dict(color=theme.INK, width=2), hovertemplate="%{y:.3f}<extra></extra>"))
        fig.add_hline(y=1, line=dict(color=theme.AXIS, width=1))
        fig.update_layout(title="Growth of 1 invested", showlegend=False)
        theme.chart(fig, height=320)
    with right:
        fig = go.Figure(go.Scatter(x=path.index, y=100 * path["drawdown"], mode="lines", fill="tozeroy",
                                   line=dict(color=theme.STATUS["critical"], width=2),
                                   fillcolor="rgba(220,60,61,0.18)", hovertemplate="%{y:.1f}%<extra></extra>"))
        fig.update_layout(title="Drawdown from running peak, %", showlegend=False)
        theme.chart(fig, height=320)

    fig = go.Figure()
    fig.add_bar(x=frame.index, y=100 * frame["loss"], name="Realized loss",
                marker=dict(color=theme.LOSS_COLOR, line=dict(width=0)), hovertemplate="%{y:.2f}%")
    for model, color in theme.MODEL_COLORS.items():
        fig.add_scatter(x=frame.index, y=100 * frame[model], name=theme.MODEL_LABELS[model], mode="lines",
                        line=dict(color=color, width=2, shape="hv"), hovertemplate="%{y:.2f}%")
    fig.update_layout(title="Daily loss against each model's 99% VaR, forecast the day before",
                      yaxis_title="Loss, % of portfolio", bargap=0.15)
    theme.chart(fig, height=380)

    theme.cards([(theme.MODEL_LABELS[m], f"{int(scores.loc[m, 'breaches'])} breaches",
                  f"VaR on worst day {theme.pct(worst[m])} · quantile loss {scores.loc[m, 'mean_quantile_loss_bp']:.1f} bp")
                 for m in theme.MODEL_COLORS])

    st.subheader("Diversification: episode versus the preceding window")
    div = result["diversification"].set_index("segment")
    pre, ev = div.loc["Preceding"], div.loc["Event"]
    theme.cards([
        ("Diversification ratio", f"{pre['diversification_ratio']:.2f} → {ev['diversification_ratio']:.2f}",
         "Closer to 1 = less volatility reduction from holding several industries"),
        ("Average pairwise correlation", "n/a" if ev["mean_pair_correlation"] != ev["mean_pair_correlation"]
         else f"{pre['mean_pair_correlation']:.2f} → {ev['mean_pair_correlation']:.2f}",
         f"Preceding: {pre['first_date']} → {pre['last_date']}"),
    ])
    theme.note("<b>Interpretation.</b> A falling diversification ratio means this allocation lost volatility reduction "
               "when it mattered. Measured correlation can also rise when a shock common to all industries grows relative to "
               "industry-specific moves, even without any change in the underlying dependence, so a higher number here "
               "does <i>not</i> by itself show that the dependence between industries changed, and it says nothing "
               "about causal contagion.")
