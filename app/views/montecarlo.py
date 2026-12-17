"""Monte Carlo scenarios: simulated portfolio outcomes, stress tests and tail attribution (M4)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import state
import theme
from blackswan import montecarlo as mc
from blackswan.industries import display_name

GENERATOR_LABELS = {"bootstrap": "Historical replay", "student_t": "Fat tails", "gaussian": "Normal (textbook)"}
GENERATOR_HELP = {"bootstrap": "replays blocks of 10 real trading days from the calibration period",
                  "student_t": "a smooth distribution with extra probability of extreme days for all industries at once",
                  "gaussian": "the bell-curve assumption behind most textbook risk numbers"}
GENERATOR_COLORS = {"gaussian": theme.SLOTS[0], "bootstrap": theme.SLOTS[1], "student_t": theme.SLOTS[3]}
HORIZONS = {1: "1 day", 5: "1 week", 10: "2 weeks", 21: "1 month", 42: "2 months", 63: "1 quarter"}
LOSS, GAIN = theme.DIVERGING[3][1], theme.DIVERGING[1][1]
FAN = "152,135,239"   # accent as RGB for translucent bands


def money(x, signed=False):
    sign = "−" if x < 0 else ("+" if signed and x > 0 else "")
    return f"{sign}${abs(x):,.0f}"


def _controls():
    top = st.columns([1.1, 1.4, 1.2, 1.6])
    initial = top[0].number_input("Portfolio value ($)", min_value=1_000, max_value=10_000_000_000, value=1_000_000,
                                  step=100_000, format="%d", key="mc_value")
    horizon = top[1].select_slider("Time horizon", options=list(HORIZONS), value=21, format_func=HORIZONS.get,
                                   key="mc_horizon")
    generator = top[2].selectbox("Market behaviour", list(GENERATOR_LABELS), format_func=GENERATOR_LABELS.get,
                                 key="mc_generator", help="; ".join(f"{GENERATOR_LABELS[g]}: {h}"
                                                                     for g, h in GENERATOR_HELP.items()))
    regime = top[3].selectbox("Calibrated on", list(mc.REGIMES), key="mc_regime",
                              help="The period whose volatility and co-movement drive the simulation. "
                                   "All periods end on or before 31 Dec 2020.")
    stress = st.columns(2)
    vol = stress[0].slider("Volatility shock", 1.0, 3.0, 1.0, 0.25, format="%.2f×", key="mc_vol",
                           help="Multiplies the volatility of every industry's daily log returns (for daily moves, practically "
                                "the same as ordinary percentage volatility). 1.00× = as calibrated.")
    corr = stress[1].slider("Diversification breakdown", 0, 100, 0, 10, format="%d%%", key="mc_corr",
                            help="Pulls every correlation of daily log returns toward 1. 0% = as calibrated; 100% = industries move "
                                 "in lockstep and diversification disappears.")
    with st.expander("Advanced settings"):
        adv = st.columns(5)
        paths = adv[0].selectbox("Simulated paths", [5_000, 10_000, 25_000, 50_000], index=1, key="mc_paths",
                                 help="More paths = smaller sampling error, slower. 50,000 paths over a quarter "
                                      "for all 49 industries takes about 2–3 seconds.")
        rebalancing = adv[1].radio("Rebalancing", ["daily", "buy_and_hold"], key="mc_rebal",
                                   format_func={"daily": "Daily to target weights",
                                                "buy_and_hold": "Buy and hold"}.get)
        annual = adv[2].number_input("Assumed annual return (%)", -50.0, 50.0, 0.0, 1.0, key="mc_mu",
                                     help="An assumption, never estimated from data. Sets the average daily log growth of every "
                                          "industry, identically for each market behaviour. It equals the expected "
                                          "return exactly under Normal, approximately under Historical replay; under "
                                          "Fat tails the expected return is mathematically undefined, so it acts as "
                                          "the matching normal-equivalent assumption.")
        threshold = adv[3].number_input("Loss threshold (%)", 1.0, 90.0, 10.0, 1.0, key="mc_threshold",
                                        help="Used for the 'chance of losing more than' figure.")
        seed = adv[4].number_input("Random seed", 0, 2**31 - 1, 20261215, 1, key="mc_seed",
                                   help="The same seed and settings always reproduce the same simulation.")
    return dict(initial=float(initial), horizon=int(horizon), generator=generator, regime=regime, vol=float(vol),
                corr=corr / 100, paths=int(paths), rebalancing=rebalancing, annual=annual / 100,
                threshold=threshold / 100, seed=int(seed))


def _settings(c, generator=None, vol=None, corr=None):
    return (generator or c["generator"], c["horizon"], c["paths"], c["seed"], c["rebalancing"],
            c["vol"] if vol is None else vol, c["corr"] if corr is None else corr, None)


def _fan_chart(sim, c):
    bands = mc.percentile_bands(sim) * c["initial"]
    days = np.arange(c["horizon"] + 1)
    fig = go.Figure()
    sample = sim.values[np.random.default_rng(0).choice(len(sim.values), 60, replace=False)]
    for row in sample:
        fig.add_trace(go.Scatter(x=days, y=row, mode="lines", line=dict(color="rgba(239,239,239,0.07)", width=1),
                                 hoverinfo="skip", showlegend=False))
    for low, high, alpha, name in [(0.01, 0.99, 0.14, "98% of outcomes"), (0.05, 0.95, 0.22, "90% of outcomes"),
                                   (0.25, 0.75, 0.38, "Middle 50%")]:
        fig.add_trace(go.Scatter(x=days, y=bands[high], mode="lines", line=dict(width=0), hoverinfo="skip",
                                 showlegend=False))
        fig.add_trace(go.Scatter(x=days, y=bands[low], mode="lines", line=dict(width=0), fill="tonexty",
                                 fillcolor=f"rgba({FAN},{alpha})", name=name, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=days, y=bands[0.5], mode="lines", line=dict(color=theme.INK, width=2), name="Median",
                             customdata=np.stack([bands[q] for q in (0.01, 0.05, 0.95, 0.99)], axis=1),
                             hovertemplate="Median %{y:$,.0f}<br>5th–95th pct %{customdata[1]:$,.0f} – "
                                           "%{customdata[2]:$,.0f}<br>1st–99th pct %{customdata[0]:$,.0f} – "
                                           "%{customdata[3]:$,.0f}<extra></extra>"))
    fig.update_layout(title="Range of portfolio values", xaxis_title="Trading days from scenario start",
                      yaxis=dict(tickprefix="$", tickformat=",.0f"), hovermode="x",
                      legend=dict(orientation="h", x=0, xanchor="left", y=-0.16, yanchor="top"),
                      margin=dict(b=80))
    theme.chart(fig, 400)


def _distribution(sim, c, summary):
    pnl = (sim.values[:, -1] - c["initial"])
    fig = go.Figure(go.Histogram(x=pnl, nbinsx=90, marker=dict(color=theme.SLOTS[0], line=dict(color=theme.SURFACE,
                                                                                               width=1)),
                                 hovertemplate="%{x:$,.0f}: %{y:,} paths<extra></extra>", name="Outcomes"))
    for (key, label, dash), y in zip([("var_95", "1-in-20 loss", "dot"), ("es_97.5", "Worst-2.5% average", "solid"),
                                      ("var_99", "1-in-100 loss", "dash")], (0.98, 0.86, 0.74)):
        x = -summary[key] * c["initial"]
        fig.add_vline(x=x, line=dict(color=theme.INK, width=1.5, dash=dash))
        fig.add_annotation(x=x, y=y, yref="paper", text=f"{label} {money(-x)} ", showarrow=False, xanchor="right",
                           yanchor="top", font=dict(color=theme.INK_2, size=11), bgcolor=theme.SURFACE)
    fig.update_layout(title=f"Gain or loss after {HORIZONS[c['horizon']]}", xaxis=dict(tickprefix="$", tickformat=",.0f"),
                      yaxis_title="Simulated paths", showlegend=False, bargap=0.02, hovermode="closest")
    theme.chart(fig, 400)


def _attribution(sim, c, weights):
    contrib = mc.tail_attribution(sim, 0.01) * c["initial"]
    loss = -contrib
    order = loss.abs().sort_values(ascending=False)
    top = list(order.index[:12])
    shown = loss[top].sort_values()
    labels = [display_name(k) for k in shown.index]
    fig = go.Figure(go.Bar(x=shown.values, y=labels, orientation="h",
                           marker=dict(color=[LOSS if v > 0 else GAIN for v in shown.values], cornerradius=4),
                           customdata=[weights.get(k, np.nan) for k in shown.index],
                           hovertemplate="%{y}<br>Loss contribution %{x:$,.0f}<br>Capital weight "
                                         "%{customdata:.1%}<extra></extra>"))
    fig.update_layout(title="Average contribution to the loss in the worst 1% of outcomes",
                      xaxis=dict(tickprefix="$", tickformat=",.0f", title="Loss contribution (gains shown left)"),
                      hovermode="closest", margin=dict(l=220))
    theme.chart(fig, max(260, 34 * len(shown) + 90))
    if len(order) > 12:
        rest = loss.drop(top)
        st.caption(f"Showing the 12 largest of {len(order)} holdings. The other {len(rest)} together contribute "
                   f"{money(rest.sum())} ({theme.pct(rest.sum() / loss.sum(), 0)} of the average tail loss).")
    return loss


def _comparison(key, c):
    rows, curves = [], {}
    for generator in mc.GENERATORS:
        sim = state.mc_simulation(key, c["regime"], c["annual"], _settings(c, generator), c["initial"])
        s = mc.summarize(sim, threshold=c["threshold"])
        rows.append({"generator": generator, "var_99": s["var_99"], "es_97.5": s["es_97.5"],
                     "prob": s["prob_loss_over_threshold"]})
        curves[generator] = -sim.horizon_return
    top = max(np.quantile(l, 0.9999) for l in curves.values())
    grid = np.linspace(0, max(top, 0.01), 200)
    fig = go.Figure()
    for generator, loss in curves.items():
        p = np.array([np.mean(loss > g) for g in grid])
        mask = p > 0
        fig.add_trace(go.Scatter(x=grid[mask] * c["initial"], y=p[mask], mode="lines", name=GENERATOR_LABELS[generator],
                                 line=dict(color=GENERATOR_COLORS[generator], width=2),
                                 hovertemplate=f"{GENERATOR_LABELS[generator]}: %{{y:.2%}}<extra></extra>"))
    fig.update_layout(title=f"Chance of losing more than a given amount over {HORIZONS[c['horizon']]}",
                      xaxis=dict(tickprefix="$", tickformat=",.0f", title="Loss"),
                      yaxis=dict(type="log", title="Chance (log scale)", tickvals=[0.5, 0.1, 0.01, 0.001, 0.0001],
                                 ticktext=["1 in 2", "1 in 10", "1 in 100", "1 in 1,000", "1 in 10,000"]))
    theme.chart(fig, 380)
    return pd.DataFrame(rows).set_index("generator")


def _chance(probability, paths):
    """A simulated frequency; zero is reported as '0 of N paths', never as an impossibility."""
    return f"0 of {paths:,} paths" if probability == 0 else theme.pct(probability, 1)


def _interpretation(c, summary, loss_attr, weights, name):
    v0, h = c["initial"], HORIZONS[c["horizon"]]
    text = (f"Over <b>{h}</b>, half of the {summary['paths']:,} simulated outcomes for this {money(v0)} portfolio end "
            f"above <b>{money(v0 * (1 + summary['median_return']))}</b>. In 1 outcome in 20 it loses more than "
            f"<b>{money(summary['var_95'] * v0)}</b> ({theme.pct(summary['var_95'], 1)}); in the worst 2.5% the "
            f"average loss is <b>{money(summary['es_97.5'] * v0)}</b> ({theme.pct(summary['es_97.5'], 1)}). The chance "
            f"of losing more than {theme.pct(c['threshold'], 0)} is <b>{_chance(summary['prob_loss_over_threshold'], summary['paths'])}"
            f"</b>.")
    expected = (1 + c["annual"]) ** (c["horizon"] / 252) - 1
    if summary["median_return"] > expected + 0.001:
        text += f" The typical outcome is above the assumed return ({theme.pct(expected, 1)})"
        text += ("; the simulated outcomes are lopsided (negatively skewed), with many modest gains and a few large "
                 "losses, which can produce this." if summary["log_skewness"] < -0.1 else ".")
    total = loss_attr.sum()
    if len(loss_attr) > 1 and total > 0:
        lead = loss_attr.idxmax()
        text += (f" In the worst 1% of outcomes, <b>{display_name(lead)}</b> accounts for "
                 f"{theme.pct(loss_attr[lead] / total, 0)} of the loss with {theme.pct(weights[lead], 0)} of the "
                 f"capital.")
    stressed = []
    if c["vol"] != 1:
        stressed.append(f"volatility ×{c['vol']:.2f}")
    if c["corr"] > 0:
        stressed.append(f"diversification breakdown {c['corr']:.0%}")
    if stressed:
        text += f" These figures include a hypothetical stress ({', '.join(stressed)}); they are not a forecast."
    theme.note(text)


def render():
    name, role, weights, key = state.selection()
    theme.header("Monte Carlo scenarios", "What could happen to this portfolio next?",
                 f"{name}: thousands of simulated futures, built from how these industries actually behaved "
                 "in the period you choose, with optional stress applied. Scenarios, not predictions.")
    c = _controls()
    try:
        cal = state.mc_calibration(key, c["regime"], c["annual"])
    except ValueError as error:
        st.error(str(error))
        return
    w = dict(zip(cal.labels, cal.weights))
    try:
        sim = state.mc_simulation(key, c["regime"], c["annual"], _settings(c), c["initial"])
    except ValueError as error:                     # stress unreachable or numerical overflow: refused, not clipped
        st.error(str(error))
        return
    summary = mc.summarize(sim, threshold=c["threshold"])
    v0 = c["initial"]

    theme.cards([
        ("Typical outcome", money(v0 * summary["median_return"], signed=True),
         f"Median after {HORIZONS[c['horizon']]}"),
        ("1-in-20 loss", money(summary["var_95"] * v0), f"95% VaR · {theme.pct(summary['var_95'], 1)} · "
                                                        f"±{money(summary['var_95_se'] * v0)}"),
        ("1-in-100 loss", money(summary["var_99"] * v0), f"99% VaR · {theme.pct(summary['var_99'], 1)} · "
                                                         f"±{money(summary['var_99_se'] * v0)}"),
        ("Worst-2.5% average", money(summary["es_97.5"] * v0),
         f"Expected Shortfall · ±{money(summary['es_97.5_se'] * v0)}"),
        (f"Chance of >{theme.pct(c['threshold'], 0)} loss", _chance(summary["prob_loss_over_threshold"], summary["paths"]),
         f"Loss above {money(c['threshold'] * v0)}"),
    ])
    st.caption("± is the simulation's own sampling error (re-run with another seed to see it). It does not cover "
               "uncertainty about the calibration period or the market-behaviour assumption; see below.")
    for message in cal.notes:
        st.warning(message)
    if sim.nu is not None:
        if sim.nu_boundary == "upper":
            st.info(f"Fat-tail fit reached the upper limit of its search (ν = {sim.nu:.0f}): this period shows no "
                    "detectable excess of extreme days. That is a boundary result, not proof of normality.")
        elif sim.nu_boundary == "lower":
            st.warning(f"Fat-tail fit reached the lower limit of its search (ν = {sim.nu:.1f}): extremely heavy tails; "
                       "treat results with caution.")

    left, right = st.columns([1.25, 1])
    with left:
        _fan_chart(sim, c)
    with right:
        _distribution(sim, c, summary)

    st.subheader("Where the losses come from")
    loss_attr = _attribution(sim, c, w)
    _interpretation(c, summary, loss_attr, w, name)

    st.subheader("Volatility shock or diversification breakdown?")
    if c["vol"] == 1 and c["corr"] == 0:
        theme.note("Move the <b>Volatility shock</b> or <b>Diversification breakdown</b> sliders above to see which "
                   "kind of market stress hurts this portfolio more.")
    else:
        table = state.mc_stress(key, c["regime"], c["annual"], _settings(c), v0).set_index("case")
        es = table["es"] * v0
        fig = go.Figure(go.Bar(x=es.values, y=list(es.index), orientation="h",
                               marker=dict(color=[theme.LOSS_COLOR, theme.SLOTS[4], theme.SLOTS[6], LOSS],
                                           cornerradius=4),
                               text=[money(v) for v in es.values], textposition="outside",
                               hovertemplate="%{y}: %{x:$,.0f}<extra></extra>"))
        fig.update_layout(title="Average loss in the worst 2.5% of outcomes", yaxis=dict(autorange="reversed"),
                          xaxis=dict(tickprefix="$", tickformat=",.0f", range=[0, es.max() * 1.18]),
                          hovermode="closest", margin=dict(l=180))
        theme.chart(fig, 260)
        base = es["Baseline"]
        vol_add, corr_add, both_add = es["Volatility shock"] - base, es["Diversification breakdown"] - base, \
            es["Both"] - base
        parts = []
        if c["vol"] != 1:
            parts.append(f"a {c['vol']:.2f}× volatility shock adds <b>{money(vol_add)}</b>")
        if c["corr"] > 0:
            parts.append(f"a {c['corr']:.0%} diversification breakdown adds <b>{money(corr_add)}</b>")
        text = "Relative to the calibrated baseline, " + " and ".join(parts) + "."
        if c["vol"] != 1 and c["corr"] > 0:
            interaction = both_add - vol_add - corr_add
            text += f" Together they add <b>{money(both_add)}</b>, "
            text += (f"{money(interaction)} more than the two separately: the shocks compound each other."
                     if interaction >= 0 else f"{money(-interaction)} less than the two separately.")
        theme.note(text + " All four scenarios use the same random draws, which reduces, but does not remove, "
                          "simulation noise in these differences.")

    st.subheader("How much does the market-behaviour assumption matter?")
    comparison = _comparison(key, c)
    spread = comparison["es_97.5"] * v0
    theme.note(f"Under the same calibration and stress, the average loss in the worst 2.5% ranges from "
               f"<b>{money(spread.min())}</b> ({GENERATOR_LABELS[spread.idxmin()]}) to <b>{money(spread.max())}</b> "
               f"({GENERATOR_LABELS[spread.idxmax()]}). This spread is model uncertainty: no amount of extra "
               "simulation removes it.")

    _validation(key, c)
    _methodology(cal, sim, c, summary)


def _validation(key, c):
    st.subheader("Has this approach held up historically?")
    if not st.toggle(f"Run the 1987–2020 check for {GENERATOR_LABELS[c['generator']]} (takes 5–20 seconds)",
                     key="mc_validate"):
        st.caption("Re-runs the simulation every two weeks from 1987 to 2020 using only the previous 500 trading days, "
                   "and counts how often the actual two-week loss exceeded the simulated risk figure.")
        return
    frame, summary = state.mc_validation(key, c["generator"])
    theme.cards([(f"{level:.0%} two-week VaR", f"{int(b)} breaches",
                  f"{e:.1f} expected in {int(n)} windows · coverage p = {p:.2g} · clustering p = {q:.2g}")
                 for level, b, e, n, p, q in summary[["level", "breaches", "expected", "windows", "p_uc",
                                                      "p_ind"]].itertuples(index=False)])
    hits = frame["realized_loss"] > frame["var_99"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=frame.index, y=frame["realized_loss"] * 100, name="Actual two-week loss",
                         marker_color=theme.LOSS_COLOR, hovertemplate="%{x|%d %b %Y}: %{y:.2f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=frame.index, y=frame["var_99"] * 100, name="Simulated 99% VaR", mode="lines",
                             line=dict(color=GENERATOR_COLORS[c["generator"]], width=1.5, shape="hv")))
    fig.add_trace(go.Scatter(x=frame.index[hits], y=frame["realized_loss"][hits] * 100, mode="markers",
                             name="Breach", marker=dict(symbol="x", size=9, color=theme.STATUS["critical"])))
    fig.update_layout(title="Actual two-week losses against the simulated 99% risk figure",
                      yaxis_title="Loss, % of portfolio", hovermode="closest")
    theme.chart(fig, 340)
    theme.note("<b>Development-period validation, not out-of-sample evidence.</b> Every window ends on or before "
               "31 Dec 2020, and these years also informed the project's design. The reserved 2021–2024 period stays "
               "locked. The check uses zero assumed return, daily rebalancing and no stress. More breaches than "
               "expected means the simulation understated risk. A breach count close to expectation shows good "
               "<i>unconditional coverage</i> only: it does not show that the risk figure tracked changing "
               "conditions, that breaches were spread out rather than clustered, or how large the misses were. This diagnostic is independently unreviewed "
               "(D-006).")


def _methodology(cal, sim, c, summary):
    with st.expander("How this is calculated"):
        mean, sd = mc.lognormal_one_day_moments(cal, c["vol"], c["corr"])
        check = mc.simulate(cal, mc.Settings("gaussian", 1, 20000, c["seed"], vol_multiplier=c["vol"],
                                             corr_stress=c["corr"]))
        st.markdown(f"""
**Calibration.** {len(cal.labels)} held industries, {cal.days} trading days from {cal.start} to {cal.end}
{'(covariance nearly singular: some stress settings may be refused rather than approximated)' if cal.regularized else ''}.
Only data to 31 Dec 2020 is used. Covariances are population covariances of daily log returns, so historical replay
reproduces them exactly.

**Market behaviours.** All three simulate daily industry *log* returns and convert them with r = eˣ − 1, so no
simulated return can fall below −100% and no truncation is ever applied. In this run, simulated single-day industry
returns ranged from {theme.pct(sim.min_simple_return, 1)} to {theme.pct(sim.max_simple_return, 1)}.
- *Normal*: multivariate normal with the calibration covariance.
- *Fat tails*: multivariate Student-t with the same covariance; one shared shock per day makes extreme days hit all
  industries together. Degrees of freedom ν are fitted by maximum likelihood over [3, 100]{f' (this run: ν = {sim.nu:.1f})' if sim.nu else ''}.
  Because its upside is unbounded in log terms, the page reports
  medians and percentiles, never averages of outcomes.
- *Historical replay*: blocks of 10 consecutive real days, drawn with wrap-around from the calibration period.

**Centering.** Historical average returns are removed. Every market behaviour then gets the same mean
daily *log* return, ln(1 + R)/252 − ½σᵢ², and the same log-return covariance, so the three differ in the shape of
their distribution and in dependence through time: Normal and Fat-tails days are independent, while historical replay
keeps the day-to-day pattern inside each 10-day block. What that means for the assumed annual return R: under Normal it is exactly the expected
return; under Historical replay it is the expected return to a close approximation; under Fat tails the expected
return of an exponentiated Student-t is infinite, so R is a normal-equivalent location rather than an expected
return. This is one reason the page reports medians and percentiles, never averages of outcomes. R is an input, not a
forecast. Under stress the log mean shifts by −½ of the added variance so that R keeps the same meaning. The median
usually sits slightly below R (volatility drag); negatively skewed historical data can push it above.

**Stress.** Both stress controls act on the covariance of daily *log* returns (not simple returns). Volatility
shock k and diversification breakdown λ change it to
D [(1 − λ)C + λ·11ᵀ] D, with volatilities scaled by k. For historical replay, each real day is transformed by the
smallest linear change that reaches the stressed covariance exactly (the minimum-displacement linear map
T = S^-½(S^½ S′ S^½)^½ S^-½). It does not depend on the order of industries, leaves the replay untouched when there
is no stress, and simply scales every day by k for a pure volatility shock. If a stress cannot be reached exactly
(industries moving in near-lockstep), the run is refused rather than approximated. It blends industries' shocks, so each industry's
tail shape and the dependence beyond correlation change too; only the variances and correlations are controlled.

**Loss attribution.** With daily rebalancing, industry i contributes Σₜ Vₜ₋₁ wᵢ rᵢₜ; with buy and hold, the change in
the value of its holding. Contributions add up exactly to the portfolio's gain or loss on every path.

**Risk figures.** VaR is the empirical loss quantile (the ⌈Nα⌉-th smallest loss). Expected Shortfall averages the
losses beyond VaR, with fractional weight on ties at the VaR (Acerbi and Tasche, 2002).

**Three kinds of uncertainty.**
- *Simulation noise*: the ± values (approximate batch means over 20 sub-samples), e.g. ±{money(summary['es_97.5_se'] * c['initial'])}
  on the Expected Shortfall here.
- *Parameter uncertainty*: the calibration period. Switch "Calibrated on" to see how much it moves the answer.
- *Model uncertainty*: the market-behaviour assumption; see the comparison above.

**Exactness check.** For the normal behaviour over one day, the portfolio return's standard deviation is known in
closed form: {theme.pct(sd, 3)}. A 20,000-path simulation gives {theme.pct(float(np.std(check.horizon_return)), 3)}.
No truncation is involved, so the gap is pure sampling error.
""")
