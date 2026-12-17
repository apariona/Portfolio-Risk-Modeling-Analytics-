"""Model Intelligence (M5): which risk models hold up, under which conditions, and why they fail."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import state
import theme
from blackswan import intelligence as mi

LABELS = {"Gaussian": "Rolling normal", "V1C0": "Fast volatility only", "V0C1": "Fast correlation only",
          "EWMA Gaussian": "Fast normal (EWMA)", "Historical": "Historical simulation",
          "FHS": "Filtered historical (FHS)"}
COLORS = {"Gaussian": theme.SLOTS[0], "Historical": theme.SLOTS[1], "EWMA Gaussian": theme.SLOTS[2],
          "V1C0": theme.SLOTS[3], "V0C1": theme.SLOTS[4], "FHS": theme.SLOTS[6]}
DESCRIPTIONS = {
    "Gaussian": "Normal distribution; volatility and correlation from the last 500 days, equally weighted (slow).",
    "V1C0": "Industry volatilities updated quickly (EWMA), correlations kept slow. Shows what fast volatility adds on its own.",
    "V0C1": "Volatilities kept slow, correlations updated quickly. Shows what fast correlation adds on its own.",
    "EWMA Gaussian": "Normal distribution; volatility and correlation both updated quickly (EWMA, λ = 0.94).",
    "Historical": "The 496th-smallest of the last 500 actual losses. No distributional assumption, slow to adapt.",
    "FHS": "Historical losses rescaled by current volatility: fast like EWMA, with the real shape of past tails.",
}
CONDITION_HELP = {"vol_state": "Recent (21-day) volatility compared with the 500-day level, measured before each "
                               "forecast: Calm below 0.8×, Turbulent from 1.25×.",
                  "corr_state": "Recent (63-day) average correlation between holdings compared with the 500-day "
                                "level, measured before each forecast: rising or falling by more than 0.10."}


def _ratio_chart(var):
    order = var.sort_values("ratio").index
    fig = go.Figure()
    for model in order:
        row = var.loc[model]
        lo, hi = mi.clopper_pearson(int(row["breaches"]), int(row["days"]))
        lo, hi = lo / 0.01, hi / 0.01
        fig.add_trace(go.Scatter(
            x=[row["ratio"]], y=[LABELS[model]], mode="markers", marker=dict(size=13, color=COLORS[model],
                                                                           line=dict(color=theme.SURFACE, width=2)),
            error_x=dict(type="data", symmetric=False, array=[hi - row["ratio"]], arrayminus=[row["ratio"] - lo],
                         color=theme.INK_2, thickness=1.5, width=0),
            showlegend=False,
            hovertemplate=(f"{LABELS[model]}<br>{int(row['breaches'])} breaches vs {row['expected']:.0f} expected"
                           f"<br>{row['ratio']:.2f}× (95% binomial reference interval {lo:.2f}–{hi:.2f}; "
                           "assumes independent breaches)<extra></extra>")))
    fig.add_vline(x=1, line=dict(color=theme.INK, width=1, dash="dot"))
    fig.add_annotation(x=1, y=1.02, yref="paper", text="as often as it should", showarrow=False,
                       font=dict(color=theme.INK_2, size=11), yanchor="bottom")
    fig.update_layout(title="How often each 99% risk figure was exceeded, relative to the 1-in-100 it promises",
                      xaxis=dict(title="Breaches ÷ expected breaches (1987–2020)", ticksuffix="×",
                                 range=[0, max(3.0, var["ratio"].max() * 1.15)]),
                      hovermode="closest", margin=dict(l=190))
    theme.chart(fig, 330)


def _heatmap(table, conditions):
    models = mi.VAR_MODELS
    z, text, hover = [], [], []
    for model in models:
        rz, rt, rh = [], [], []
        for cond in conditions:
            row = table[(table["model"] == model) & (table["condition"] == cond)]
            if row.empty:
                rz.append(None); rt.append(""); rh.append("No days in this condition")
                continue
            r = row.iloc[0]
            rz.append(np.log2(max(r["ratio"], 0.125)) if r["judged"] else None)
            rt.append(f"{r['ratio']:.1f}×" if r["judged"] else "too few days")
            rh.append(f"{LABELS[model]} · {cond}<br>{int(r['breaches'])} breaches vs {r['expected']:.1f} expected "
                      f"over {int(r['days']):,} days<br>{r['ratio']:.2f}× (95% binomial reference interval "
                      f"{r['ratio_lower']:.2f}–{r['ratio_upper']:.2f}; assumes independent breaches)")
        z.append(rz); text.append(rt); hover.append(rh)
    fig = go.Figure(go.Heatmap(
        z=z, x=conditions, y=[LABELS[m] for m in models], text=text, texttemplate="%{text}",
        textfont=dict(color=theme.INK, size=13), customdata=hover, hovertemplate="%{customdata}<extra></extra>",
        colorscale=theme.DIVERGING, zmid=0, zmin=-3, zmax=3, xgap=3, ygap=3,
        colorbar=dict(title="", tickvals=[-3, -2, -1, 0, 1, 2, 3],
                      ticktext=["⅛×", "¼×", "½×", "1×", "2×", "4×", "8×"], thickness=12)))
    fig.update_layout(title="Breaches ÷ expected, by market condition measured before each forecast",
                      yaxis=dict(autorange="reversed"), hovermode="closest", margin=dict(l=190))
    theme.chart(fig, 340)
    st.caption("Blue: the model was more cautious than needed. Red: it was exceeded more often than promised. "
               "1× is ideal. Cells with fewer than 5 expected breaches are not judged. Intervals on hover assume "
               "independent breaches and may understate uncertainty when breaches cluster. Each condition is "
               "looked at on its own (rising correlation often coincides with rising volatility).")


def _anatomy_chart(a):
    total = a["base_breaches"]
    parts = [("Step 1: removed by updating volatility", a["removed_by_volatility"], theme.SLOTS[3]),
             ("Step 2: then removed by also updating correlation", a["removed_only_by_correlation"], theme.SLOTS[4]),
             ("Survive both; FHS would have covered them", a["not_removed_but_fhs_holds"], theme.SLOTS[6]),
             ("Survive every model", a["not_removed"] - a["not_removed_but_fhs_holds"], theme.LOSS_COLOR)]
    fig = go.Figure()
    for name, count, color in parts:
        fig.add_trace(go.Bar(x=[count], y=[""], orientation="h", name=name, marker=dict(color=color,
                                                                                        line=dict(color=theme.SURFACE,
                                                                                                  width=2)),
                             text=[f"{count} ({count / total:.0%})" if count / total >= 0.1 else ""], textposition="inside",
                             textangle=0,
                             insidetextanchor="middle",
                             hovertemplate=f"{name}: {count} of {total}<extra></extra>"))
    fig.update_layout(barmode="stack", title=f"What fixes the {total} breaches of the rolling normal model?",
                      xaxis=dict(range=[0, total]), hovermode="closest",
                      legend=dict(orientation="h", x=0, xanchor="left", y=-0.35, yanchor="top", traceorder="normal"),
                      margin=dict(b=90, t=60))
    theme.chart(fig, 230)
    st.caption(f"An ordered comparison of models, not a list of causes: volatility is updated first. Updating "
               f"correlation first would remove {a['correlation_alone_removes']} of the {total} breaches on its own.")


def _contrast_chart(c):
    names = {"V": "Updating volatility", "C": "Updating correlation", "I": "Interaction"}
    fig = go.Figure()
    for key, label in names.items():
        r = c.loc[key]
        fig.add_trace(go.Bar(x=[r["estimate"]], y=[label], orientation="h", showlegend=False,
                             marker=dict(color={"V": theme.SLOTS[3], "C": theme.SLOTS[4], "I": theme.LOSS_COLOR}[key],
                                         cornerradius=4),
                             error_x=dict(type="data", symmetric=False, array=[r["upper_95"] - r["estimate"]],
                                          arrayminus=[r["estimate"] - r["lower_95"]], color=theme.INK, thickness=1.5),
                             hovertemplate=(f"{label}: %{{x:.2f}} bp (95% interval {r['lower_95']:.2f} to "
                                            f"{r['upper_95']:.2f})<extra></extra>")))
    fig.add_vline(x=0, line=dict(color=theme.AXIS, width=1))
    fig.update_layout(title="Daily gain in forecast accuracy, basis points",
                      xaxis_title="Improvement (positive = the update helped)", hovermode="closest",
                      margin=dict(l=170))
    theme.chart(fig, 230)


def _es_chart(es):
    fig = go.Figure()
    for model in mi.ES_MODELS:
        r = es.loc[model]
        fig.add_trace(go.Bar(x=[r["severity_ratio"]], y=[LABELS[model]], orientation="h", showlegend=False,
                             marker=dict(color=COLORS[model], cornerradius=4),
                             text=[f"{r['severity_ratio']:.2f}×"], textposition="outside",
                             hovertemplate=(f"{LABELS[model]}<br>{int(r['breaches'])} breaches at 97.5% vs "
                                            f"{r['expected']:.0f} expected<br>actual losses averaged "
                                            f"{r['severity_ratio']:.2f}× the predicted shortfall<extra></extra>")))
    fig.add_vline(x=1, line=dict(color=theme.INK, width=1, dash="dot"))
    fig.update_layout(title="On breach days: actual loss ÷ predicted Expected Shortfall (97.5%)",
                      xaxis=dict(range=[0, max(1.5, es["severity_ratio"].max() * 1.2)], ticksuffix="×"),
                      hovermode="closest", margin=dict(l=190))
    theme.chart(fig, 250)


def _takeaways(r, cond_table):
    var, es, a = r["var"], r["es"], r["anatomy"]
    out = []
    best = (var["ratio"] - 1).abs().idxmin()
    out.append(f"Over 1987–2020 the rolling normal model was exceeded <b>{var.loc['Gaussian', 'ratio']:.1f}×</b> as "
               f"often as a 99% figure promises; <b>{LABELS[best]}</b> came closest to the promise "
               f"(<b>{var.loc[best, 'ratio']:.2f}×</b>).")
    get = lambda m, c: cond_table[(cond_table.model == m) & (cond_table.condition == c)]  # noqa: E731
    g_calm, g_turb = get("Gaussian", "Calm"), get("Gaussian", "Turbulent")
    e_calm = get("EWMA Gaussian", "Calm")
    if len(g_calm) and len(g_turb) and len(e_calm) and g_turb.iloc[0]["judged"] and g_calm.iloc[0]["judged"]:
        turb, calm, fast = g_turb.iloc[0]["ratio"], g_calm.iloc[0]["ratio"], e_calm.iloc[0]["ratio"]
        calm_text = (f"in calm spells it was more cautious than needed ({calm:.1f}×)" if calm < 1
                     else f"in calm spells it was still exceeded {calm:.1f}× as often")
        line = (f"After recent volatility had risen, the rolling normal model was exceeded <b>{turb:.1f}×</b> as "
                f"often as promised, while {calm_text}.")
        if e_calm.iloc[0]["judged"]:
            line += (f" Fast EWMA models behaved differently: after calm spells they were exceeded "
                     f"<b>{fast:.1f}×</b> as often" + (", consistent with their cutting the risk figure quickly when "
                                                       "markets go quiet." if fast > 1 else "."))
        out.append(line)
    total = a["base_breaches"]
    if total:
        out.append(f"Taking volatility first: of the rolling normal model's {total} breaches, updating volatility "
                   f"would have removed <b>{a['removed_by_volatility'] / total:.0%}</b>, and updating correlation "
                   f"as well <b>{a['removed_only_by_correlation'] / total:.0%}</b> more. "
                   f"<b>{a['not_removed'] / total:.0%}</b> survive both; FHS would have covered "
                   f"{a['not_removed_but_fhs_holds']} of those, consistent with a role for tail modelling (FHS also "
                   "tracks volatility differently, so this is not proof).")
    g, f = es.loc["Gaussian"], es.loc["FHS"]
    line = (f"When losses broke through the 97.5% level, they averaged <b>{g['severity_ratio']:.2f}×</b> the normal "
            f"model's Expected Shortfall, versus <b>{f['severity_ratio']:.2f}×</b> for FHS.")
    if g["severity_ratio"] > 1:
        line += " Over this period the normal-distribution shortfall understated how bad bad days were."
    out.append(line)
    if var.loc[best, "p_ind"] < 0.05:
        out.append(f"Even the best-calibrated model's breaches clustered (independence test p = "
                   f"{var.loc[best, 'p_ind']:.2g}): historically, breaches tended to arrive together, so one breach "
                   "was a warning for the following days.")
    theme.note("<br>".join(f"• {line}" for line in out))


def _hypotheses():
    results = state.preregistered()
    main, sens = results[20], results[60]
    rows, fragile = [], ""
    for hid in main.index:
        r, s = main.loc[hid], sens.loc[hid]
        scale, unit = (100, " pp") if hid == "H2" else (1, " bp")
        fmt = lambda v: "–" if pd.isna(v) else f"{v * scale:.3f}{unit}"  # noqa: E731
        outcome = r["outcome"]
        if hid == "H2" and r["outcome"] == "supported" and s["outcome"] != "supported":
            outcome = "supported (not robust; see note)"
            fragile = ("<b>H2: supported under the pre-specified 20-day block bootstrap; inconclusive with 60-day "
                       "blocks. The estimated difference is not robust to that sensitivity check.</b><br>")
        rows.append({"": hid, "Pre-specified statement": r["statement"],
                     "Estimate and interval": f"{fmt(r['estimate'])} ({r['interval']}: {fmt(r['lower'])} to "
                                              f"{fmt(r['upper'])})",
                     "Outcome": outcome, "60-day-block check": s["outcome"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"": st.column_config.TextColumn(width=40),
                                "Pre-specified statement": st.column_config.TextColumn(width="large")})
    theme.note(fragile + "<b>Pre-specified for the Phase I-B comparisons before any of these results were computed</b> "
               "(protocol 0.2.0-draft, commit 8484817; drafted after the Phase 0 baseline work). Evaluated on the "
               "development period 1987–2020 only and reported whatever the outcome. V and C are in basis points of "
               "daily quantile loss for H1 and H3; H2 compares the shares C/T, in percentage points. H1 and H2 use "
               "two-sided 97.5% intervals (1.25th–98.75th percentiles), H3 a 95% interval with no direction predicted. "
               "Where the 60-day sensitivity disagrees, the result is fragile. The reserved 2021–2024 period stays "
               "locked. Mathematics and implementation checked independently by ChatGPT; the real-data figures were "
               "reproduced by Claude only (D-006).")


def render():
    name, role, weights, key = state.selection()
    theme.header("Model Intelligence", "Which risk model can you trust, and when?",
                 f"{name}: six one-day risk models run every trading day from 1987 to 2020, each using only "
                 "information available at the time. Where they hold up, where they fail, and why.")
    r = state.intelligence(key)
    _ratio_chart(r["var"])
    multi = r["corr"]["condition"].nunique() > 1
    options = {"vol_state": "Volatility regime"} | ({"corr_state": "Correlation regime"} if multi else {})
    by = st.segmented_control("Market condition", list(options), format_func=options.get, default="vol_state",
                              key="mi_condition") or "vol_state"
    st.caption(CONDITION_HELP[by])
    table = r["vol"] if by == "vol_state" else r["corr"]
    conditions = ["All conditions"] + (mi.VOL_STATES if by == "vol_state" else mi.CORR_STATES)
    _heatmap(table, [c for c in conditions if c in set(table["condition"])])
    st.subheader("What an analyst can take from this")
    _takeaways(r, r["vol"])

    st.subheader("Why models fail: speed, co-movement or tail shape?")
    left, right = st.columns(2)
    with left:
        _anatomy_chart(r["anatomy"])
    with right:
        _contrast_chart(r["contrasts"])
    c = r["contrasts"]
    theme.note(f"Averaged over 1987–2020, updating volatility improved forecast accuracy by "
               f"<b>{c.loc['V', 'estimate']:.2f} bp</b> a day and updating correlation by "
               f"<b>{c.loc['C', 'estimate']:.2f} bp</b>. The interaction of {c.loc['I', 'estimate']:.2f} bp is "
               f"{'negative: the two updates partly overlap, so doing both gains less than the sum' if c.loc['I', 'estimate'] < 0 else 'positive: the two updates reinforce each other'}. "
               "These are associations in historical forecast accuracy, not evidence of contagion.")

    st.subheader("When a model fails, how bad is the miss?")
    _es_chart(r["es"])
    es = r["es"].copy()
    es.index = [LABELS[m] for m in es.index]
    st.dataframe(pd.DataFrame({
        "Breaches at 97.5%": es["breaches"].astype(int), "Expected": es["expected"].round(1),
        "Coverage p": es["p_uc"].map(lambda v: f"{v:.2g}"),
        "Joint VaR/ES score vs normal (FZ0, lower is better)": [
            "baseline" if m == LABELS["Gaussian"] else f"{v:+.3f} ({lo:+.3f} to {hi:+.3f})"
            for m, v, lo, hi in zip(es.index, es["fz0_minus_gaussian"], es["fz0_lower"], es["fz0_upper"])],
        "Shortfall test p (McNeil–Frey, approximate)": es["p_value"].map(
            lambda v: "≤ 0.00025" if v <= 1 / 4000 else f"{v:.2g}")}),
        width="stretch")
    st.caption("A small shortfall-test p-value means losses beyond the risk figure were systematically larger than "
               "the model's Expected Shortfall. The p-value is approximate: it assumes independent exceedances, and "
               "with 4,000 resamples it cannot go below 0.00025. Historical simulation is scaled by the rolling "
               "normal volatility for this test. FZ0 intervals compare each model with the rolling normal model, "
               "not with each other. Not a regulatory (FRTB) calculation.")

    st.subheader("Pre-specified research findings")
    _hypotheses()
    _methodology()


def _methodology():
    with st.expander("Models, conditions and tests"):
        st.markdown("\n".join(f"- **{LABELS[m]}**: {DESCRIPTIONS[m]}" for m in mi.VAR_MODELS) + """

**Forecasts.** One-day 99% Value-at-Risk for a portfolio rebalanced daily, zero mean, 500-day windows, every trading
day from 2 Jan 1987 to 31 Dec 2020, each made with data up to the previous close. A breach is a loss strictly greater
than the forecast. 97.5% VaR and Expected Shortfall are evaluated separately for four models.

**Correlation here** means zero-mean second-moment correlation (the same convention as the risk models), not the
ordinary demeaned correlation used on the Dependence and Crisis Replay pages. **FHS** uses one recursive volatility
estimate started on the first 250 days of data, not a new start in each window. Its 97.5% VaR is the 488th of 500
scaled losses, so its Expected Shortfall is never below its VaR (D-016).

**Market conditions** are measured *before* each forecast, so they describe what an analyst could see at the time.
Thresholds were fixed before any result was computed (D-015). They are exploratory and each is looked at on its own.

**Tests.** Breach ratios with 95% binomial reference intervals (Clopper–Pearson; they assume independent breaches and
may understate uncertainty when breaches cluster); Kupiec coverage and Christoffersen independence tests; quantile
(pinball) loss; FZ0 joint VaR/ES score (Patton, Ziegel and Chen, 2019) with paired 20-day block-bootstrap intervals
against the rolling normal model; McNeil–Frey shortfall test (one-sided iid bootstrap, approximate; Historical
simulation is scaled by the rolling normal volatility). Contrasts V, C, I and T follow the pre-specified 2×2 design.
The breach breakdown is an ordered comparison of models, not a list of causes.

**Limits.** Development period only, also used to design the project: not out-of-sample evidence. Results describe
historical forecast accuracy; they do not show that one model will be better in future or that markets transmit
shocks causally. Mathematics and implementation checked independently by ChatGPT; real-data figures reproduced by
Claude only (D-006).
""")
