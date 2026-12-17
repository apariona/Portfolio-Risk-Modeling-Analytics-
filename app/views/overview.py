"""Portfolio page: composition, concentration, risk contributions and the latest forecasts."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import state
import theme
from blackswan import analytics as an
from blackswan.industries import NAMES, display_name


def _custom_builder():
    with st.expander("Build a custom portfolio", expanded=st.session_state.get("portfolio") == state.CUSTOM):
        current = st.session_state.get("custom_weights") or {"Softw": .5, "Banks": .5}
        table = pd.DataFrame({"Industry": [display_name(k) for k in NAMES], "Label": list(NAMES),
                              "Weight": [100 * current.get(k, 0.0) for k in NAMES]})
        edited = st.data_editor(table, hide_index=True, width="stretch", height=320,
                                disabled=["Industry", "Label"],
                                column_config={"Weight": st.column_config.NumberColumn(
                                    "Weight (relative)", min_value=0.0, max_value=1000.0, step=1.0, format="%.1f")})
        total = edited["Weight"].sum()
        st.caption("Weights are relative and normalized to 100%. Long-only; rebalanced daily.")
        weights = {row.Label: row.Weight / total for row in edited.itertuples() if row.Weight > 0} if total > 0 else {}
        st.button("Apply custom portfolio", type="primary", disabled=total <= 0, on_click=_apply, args=(weights,))


def _apply(weights):
    # Runs before the next script pass, so the sidebar selector can be updated safely.
    st.session_state["custom_weights"] = weights
    st.session_state["portfolio"] = state.CUSTOM


def render():
    name, role, weights, key = state.selection()
    panel, _ = state.panel()
    w = an.weight_vector(panel, weights)
    conc = an.concentration(w)
    table, summary = state.risk_profile(key)
    frame = state.forecast_frame(key)
    latest = frame.iloc[-1]

    theme.header("Portfolio", name,
                 "Composition, concentration and where the risk actually comes from. Exposures use the 500 trading "
                 f"days to {summary['window_end']}, the last development date.")
    theme.cards([
        ("Holdings", f"{conc['holdings']}", f"Effective holdings {conc['effective_holdings']:.1f}"),
        ("Largest position", theme.pct(conc["largest_weight"], 1), display_name(conc["largest_holding"])),
        ("Diversification ratio", f"{summary['diversification_ratio']:.2f}",
         "Weighted standalone vol ÷ portfolio vol"),
        ("Daily volatility", theme.pct(summary["portfolio_vol"]), "Zero-mean, 500-day window"),
    ])
    st.write("")
    theme.cards([(f"99% VaR · {theme.MODEL_LABELS[m]}", theme.pct(latest[m]), f"One-day forecast for {frame.index[-1].date()}")
                 for m in theme.MODEL_COLORS])

    top = table.head(15) if len(table) > 15 else table
    labels = [display_name(i) for i in top.index][::-1]
    fig = go.Figure()
    fig.add_bar(y=labels, x=100 * top["weight"][::-1], orientation="h", name="Capital weight",
                marker=dict(color=theme.SLOTS[6], line=dict(color=theme.SURFACE, width=2)),
                hovertemplate="%{y}<br>Weight %{x:.1f}%<extra></extra>")
    fig.add_bar(y=labels, x=100 * top["risk_contribution"][::-1], orientation="h", name="Share of portfolio risk",
                marker=dict(color=theme.SLOTS[3], line=dict(color=theme.SURFACE, width=2)),
                hovertemplate="%{y}<br>Risk share %{x:.1f}%<extra></extra>")
    fig.update_layout(barmode="group", hovermode="closest", xaxis_title="% of total",
                      title="Capital weight versus contribution to portfolio variance"
                            + (" · top 15" if len(table) > 15 else ""), bargap=0.25)
    theme.chart(fig, height=max(320, 34 * len(top) + 120))
    theme.note("<b>Reading this:</b> a holding whose risk share exceeds its capital weight is more volatile, or more "
               "correlated with the rest of the portfolio, than its weight suggests. Contributions are "
               "w<sub>i</sub>(Σw)<sub>i</sub> / w′Σw and sum to 100%.")
    with st.expander("Full exposure table"):
        shown = table.assign(Industry=[display_name(i) for i in table.index])
        st.dataframe(shown[["Industry", "weight", "standalone_vol", "risk_contribution"]], hide_index=True,
                     width="stretch",
                     column_config={"weight": st.column_config.NumberColumn("Weight", format="percent"),
                                    "standalone_vol": st.column_config.NumberColumn("Daily vol", format="percent"),
                                    "risk_contribution": st.column_config.NumberColumn("Risk share", format="percent")})
    _custom_builder()
