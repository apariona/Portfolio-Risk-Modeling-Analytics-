"""Model Intelligence (M5): which risk models are reliable, under which ex-ante conditions, and why they fail.

Implements the approved Phase I-B design (SPECS_PHASE1B, D-011, D-015):
* the 2x2 volatility/correlation grid V0C0, V1C0, V0C1, V1C1 from zero-mean industry second moments;
* filtered historical simulation (FHS) with a recursive EWMA initialized on 250 days (B2a);
* 97.5% VaR/ES for Gaussian, EWMA, Historical and FHS. Empirical 97.5% VaR is rank ceil(n x 0.975) = 488 of
  500 (D-016), so it is coherent with the 12.5-observation fractional-tail ES (ES >= VaR always);
  the 99% empirical VaR keeps the frozen baseline rank ceil(501 x 0.99) = 496;
* FZ0 joint scoring and the McNeil-Frey exceedance-residual test;
* the pre-registered contrasts V, C, I, T and hypotheses H1-H3;
* an exploratory, ex-ante market-condition classification (thresholds fixed before results; D-015).

Every function works on development data only (to 31 Dec 2020).
"""
from dataclasses import dataclass
from functools import lru_cache
from math import ceil, floor
from statistics import NormalDist

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from .analytics import WARMUP_START, development_panel, weight_vector
from .backtests import christoffersen, kupiec
from .holdout import HOLDOUT_START, check_dates
from .risk import CONFIDENCE, DECAY, END, START, WINDOW, portfolio_loss, quantile_loss, validate_scoring_frame

ES_LEVEL = 0.975
FHS_INIT = 250
STATE_WINDOW = 21
CORR_WINDOW = 63
CALM, TURBULENT = 0.8, 1.25            # ex-ante volatility-ratio thresholds, fixed before any results
CORR_SHIFT = 0.10                       # ex-ante correlation-change threshold, fixed before any results
MIN_EXPECTED = 5.0                      # condition cells with fewer expected breaches are not judged
BINDING_BLOCK, SENSITIVITY_BLOCK = 20, 60
REPETITIONS, SEED = 4000, 20261214
H12_PERCENTILES = (0.0125, 0.9875)      # two-sided 97.5% intervals for H1 and H2
H3_PERCENTILES = (0.025, 0.975)         # two-sided 95% interval for H3
VAR_MODELS = ["Gaussian", "V1C0", "V0C1", "EWMA Gaussian", "Historical", "FHS"]
CELLS = {"V0C0": "Gaussian", "V1C0": "V1C0", "V0C1": "V0C1", "V1C1": "EWMA Gaussian"}
ES_MODELS = ["Gaussian", "EWMA Gaussian", "Historical", "FHS"]
VOL_STATES = ["Calm", "Normal", "Turbulent"]
CORR_STATES = ["Correlations falling", "Correlations stable", "Correlations rising"]


@dataclass
class ModelSet:
    var99: pd.DataFrame        # loss plus 99% VaR of the six models, target dates 1987-2020
    es: pd.DataFrame           # per ES model: "<m> VaR", "<m> ES" (97.5%) and "<m> sigma" (scale)
    states: pd.DataFrame       # ex-ante conditions known at the close of t-1


def _ewma_weights(window=WINDOW, decay=DECAY):
    weights = decay ** np.arange(window - 1, -1, -1, dtype=float)   # oldest first
    return weights / weights.sum()


def tail_mean(windows, alpha=ES_LEVEL):
    """Row-wise mean of the worst n(1 - alpha) values with a fractional last observation
    (500 values at 97.5%: the largest 12 at full weight plus the 13th at weight 0.5)."""
    n = windows.shape[1]
    mass = n * (1 - alpha)
    full, frac = floor(mass + 1e-9), mass - floor(mass + 1e-9)
    ordered = -np.sort(-windows, axis=1)
    total = ordered[:, :full].sum(axis=1)
    if frac > 1e-9:
        total = total + frac * ordered[:, full]
    return total / mass


def _rank(confidence, window=WINDOW):
    """99% empirical VaR rank: the frozen Phase 0 plotting-position rule ceil((n + 1) p) (496 of 500)."""
    return ceil((window + 1) * confidence)


def _es_var_rank(alpha=ES_LEVEL, window=WINDOW):
    """97.5% empirical VaR rank ceil(n p) (488 of 500; D-016). Every observation in the fractional ES tail is
    at or above it, so ES >= VaR by construction."""
    return ceil(window * alpha - 1e-9)


def _guard(frame, columns, authorization=None):
    """Scoring entry points: development dates only unless a holdout authorization is passed (holdout lock), and
    complete, ordered, finite inputs."""
    check_dates(frame.index, authorization)
    validate_scoring_frame(frame, columns)


def _second_moment_paths(returns, window=WINDOW, decay=DECAY, weights=None, refresh=250):
    """Portfolio variances of the four 2x2 cells and ex-ante average correlations for each target t >= window.

    Incremental updates of the equal-weight sum M and the truncated EWMA sum U, refreshed exactly every
    `refresh` steps to remove rounding drift."""
    t_total, k = returns.shape
    lam_tail = decay ** window
    ew = _ewma_weights(window, decay)
    scale = (decay ** np.arange(window - 1, -1, -1, dtype=float)).sum()
    w = weights
    out = np.empty((t_total - window, 6))

    def exact(t):
        block = returns[t - window:t]
        recent = returns[t - CORR_WINDOW:t]
        return block.T @ block, (block * (ew * scale)[:, None]).T @ block, recent.T @ recent

    def average_corr(matrix):
        if k < 2:
            return np.nan
        d = np.sqrt(np.diag(matrix))
        corr = matrix / np.outer(d, d)
        return (corr.sum() - k) / (k * (k - 1))

    for i, t in enumerate(range(window, t_total)):
        if i % refresh == 0:
            m_sum, u_sum, r_sum = exact(t)
        m = m_sum / window
        e = u_sum / scale
        sm, se = np.sqrt(np.diag(m)), np.sqrt(np.diag(e))
        if (sm <= 0).any() or (se <= 0).any():
            raise ValueError("An industry has zero variance in a calibration window.")
        u, v = w * se / sm, w * sm / se
        out[i] = (w @ m @ w, u @ m @ u, v @ e @ v, w @ e @ w, average_corr(m_sum), average_corr(r_sum))
        if t < t_total - 1:
            new, old, old63 = returns[t], returns[t - window], returns[t - CORR_WINDOW]
            m_sum += np.outer(new, new) - np.outer(old, old)
            u_sum = decay * u_sum + np.outer(new, new) - lam_tail * np.outer(old, old)
            r_sum += np.outer(new, new) - np.outer(old63, old63)
    return out


def _fhs(loss, decay=DECAY, init=FHS_INIT, window=WINDOW, confidence=CONFIDENCE, alpha=ES_LEVEL):
    """Filtered historical simulation (B2a). sigma_s from a recursive EWMA started with the mean square of the
    first `init` losses; residuals u_s = L_s / sigma_s; forecast = sigma_t x residual quantile / tail mean."""
    t_total = len(loss)
    s2 = np.full(t_total + 1, np.nan)
    s2[init] = np.mean(loss[:init] ** 2)
    for s in range(init, t_total):
        s2[s + 1] = decay * s2[s] + (1 - decay) * loss[s] ** 2
    sigma = np.sqrt(s2[:t_total])
    resid = loss / sigma
    first = init + window
    windows = sliding_window_view(resid[init:t_total - 1], window)     # row j ends just before t = first + j
    target_sigma = sigma[first:t_total]
    r99, r975 = _rank(confidence, window), _es_var_rank(alpha, window)
    var99 = target_sigma * np.partition(windows, r99 - 1, axis=1)[:, r99 - 1]
    var975 = target_sigma * np.partition(windows, r975 - 1, axis=1)[:, r975 - 1]
    es975 = target_sigma * tail_mean(windows, alpha)
    return first, var99, var975, es975, target_sigma


def model_set(panel, weights, window=WINDOW, start=START, end=END, authorization=None):
    """All M5 forecasts on every target date in [start, end]; by default the development period (1987-01-02 to
    2020-12-31). Forecasts use data from WARMUP_START up to each target date's previous day, so earlier data acts
    as warm-up. A target period reaching the reserved holdout needs a HoldoutAuthorization (holdout.authorize),
    checked before any forecast is computed (D-019, Stage 1)."""
    if pd.Timestamp(end) >= HOLDOUT_START:
        check_dates(pd.DatetimeIndex([pd.Timestamp(end)]), authorization)
        research = panel.loc[WARMUP_START:end]
    else:
        research = development_panel(panel).loc[:end]
    w = weight_vector(research, weights)
    returns = research[w.index].to_numpy()
    loss_series = portfolio_loss(research, weights)
    loss = loss_series.to_numpy()
    dates = research.index
    paths = _second_moment_paths(returns, window, weights=w.to_numpy())
    z99, z975 = NormalDist().inv_cdf(CONFIDENCE), NormalDist().inv_cdf(ES_LEVEL)
    es_factor = NormalDist().pdf(z975) / (1 - ES_LEVEL)
    sig = {cell: np.sqrt(paths[:, j]) for j, cell in enumerate(CELLS)}
    history = sliding_window_view(loss[:-1], window)
    idx = dates[window:]
    r99, r975 = _rank(CONFIDENCE, window), _es_var_rank(ES_LEVEL, window)
    var99 = pd.DataFrame({"loss": loss[window:], **{CELLS[c]: z99 * sig[c] for c in CELLS},
                          "Historical": np.partition(history, r99 - 1, axis=1)[:, r99 - 1]},
                         index=idx)
    first, f99, f975, fes, fsig = _fhs(loss, window=window)
    fhs = lambda values: pd.Series(values, index=dates[first:]).reindex(idx)  # noqa: E731
    var99["FHS"] = fhs(f99)
    var99 = var99[["loss"] + VAR_MODELS]
    es = pd.DataFrame({
        "Gaussian VaR": z975 * sig["V0C0"], "Gaussian ES": es_factor * sig["V0C0"], "Gaussian sigma": sig["V0C0"],
        "EWMA Gaussian VaR": z975 * sig["V1C1"], "EWMA Gaussian ES": es_factor * sig["V1C1"],
        "EWMA Gaussian sigma": sig["V1C1"],
        "Historical VaR": np.partition(history, r975 - 1, axis=1)[:, r975 - 1],
        "Historical ES": tail_mean(history), "Historical sigma": sig["V0C0"],
    }, index=idx)
    es["FHS VaR"], es["FHS ES"], es["FHS sigma"] = fhs(f975), fhs(fes), fhs(fsig)
    es.insert(0, "loss", loss[window:])
    recent = np.sqrt(pd.Series(loss ** 2).rolling(STATE_WINDOW).mean().shift(1).to_numpy()[window:])
    ratio = recent / sig["V0C0"]
    corr_change = paths[:, 5] - paths[:, 4]
    states = pd.DataFrame({"vol_ratio": ratio, "corr_change": corr_change}, index=idx)
    states["vol_state"] = np.select([ratio < CALM, ratio >= TURBULENT], ["Calm", "Turbulent"], "Normal")
    states["corr_state"] = np.where(np.isnan(corr_change), "n/a",
                                    np.select([corr_change > CORR_SHIFT, corr_change < -CORR_SHIFT],
                                              ["Correlations rising", "Correlations falling"],
                                              "Correlations stable"))
    out = ModelSet(var99.loc[start:end], es.loc[start:end], states.loc[start:end])
    expected = research.loc[start:end].index
    for frame in (out.var99, out.es, out.states):
        check_dates(frame.index, authorization)
        if not frame.index.equals(expected):
            raise ValueError("Forecasts do not cover every target date; warm-up is insufficient.")
        if frame.drop(columns=[c for c in ("corr_change", "corr_state") if c in frame]).isna().any().any():
            raise ValueError("Missing forecasts on target dates; warm-up is insufficient.")
    return out


# ---------- scoring --------------------------------------------------------------------------------------

def fz0(loss, var, es, alpha=ES_LEVEL):
    """FZ0 loss of Patton, Ziegel and Chen (2019) for the (VaR, ES) pair, daily values; lower is better.

    With returns y = -L, v = -VaR, e = -ES < 0 and tail probability a = 1 - alpha:
    FZ0 = -(1 / (a e)) 1{y <= v} (v - y) + v / e + ln(-e) - 1."""
    loss, var, es = (np.asarray(x, dtype=float) for x in (loss, var, es))
    if not (np.isfinite(es).all() and np.isfinite(var).all()) or (es <= 0).any():
        raise ValueError("FZ0 requires finite forecasts and a strictly positive ES (a loss).")
    if (es < var).any():
        raise ValueError(f"FZ0 requires ES >= VaR; {int((es < var).sum())} incoherent pairs. No value is altered.")
    y, v, e, a = -loss, -var, -es, 1 - alpha
    return -(1 / (a * e)) * (y <= v) * (v - y) + v / e + np.log(-e) - 1


def mcneil_frey(loss, var, es, sigma, repetitions=REPETITIONS, seed=SEED):
    """One-sided exceedance-residual test: on days with L > VaR, xi = (L - ES) / sigma should average zero.
    H1: mean > 0 (ES understates losses beyond VaR). Centred iid bootstrap of the mean, so the p-value is
    approximate and assumes independent exceedance residuals; sigma must be a positive scale known ex ante.
    p = (1 + #{bootstrap means >= observed}) / (B + 1): never exactly zero; its floor is 1 / (B + 1)."""
    loss, var, es, sigma = (np.asarray(x, dtype=float) for x in (loss, var, es, sigma))
    hits = loss > var
    if not (np.isfinite(sigma[hits]).all() and (sigma[hits] > 0).all()):
        raise ValueError("McNeil-Frey needs a finite positive scale on every exceedance day.")
    xi = (loss[hits] - es[hits]) / sigma[hits]
    n = int(hits.sum())
    if n < 2:
        return {"exceedances": n, "mean_xi": np.nan, "p_value": np.nan, "severity_ratio": np.nan}
    rng = np.random.default_rng(seed)
    centred = xi - xi.mean()
    boot = centred[rng.integers(0, n, size=(repetitions, n))].mean(axis=1)
    return {"exceedances": n, "mean_xi": float(xi.mean()), "p_value": float((1 + np.sum(boot >= xi.mean())) / (repetitions + 1)),
            "severity_ratio": float(loss[hits].mean() / es[hits].mean())}


def block_bootstrap_means(values, block=BINDING_BLOCK, repetitions=REPETITIONS, seed=SEED):
    """Circular block bootstrap of column means; the same dates are drawn for every column (paired)."""
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    n = len(values)
    full, tail = divmod(n, block)
    doubled = np.concatenate([values, values[:block]], axis=0)
    prefix = np.vstack([np.zeros(values.shape[1]), np.cumsum(doubled, axis=0)])
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(repetitions, full))
    sums = (prefix[starts + block] - prefix[starts]).sum(axis=1)
    if tail:
        last = rng.integers(0, n, size=repetitions)
        sums += prefix[last + tail] - prefix[last]
    return sums / n


@lru_cache(maxsize=64)
def _log_choose(n):
    logfact = np.concatenate([[0.0], np.cumsum(np.log(np.arange(1, n + 1)))])
    return logfact[n] - logfact - logfact[::-1]


def _binomial_tail(x, n, p, upper):
    """P(X >= x) if upper else P(X <= x) for X ~ Binomial(n, p), vectorized in log space."""
    k = np.arange(n + 1)
    with np.errstate(divide="ignore"):
        logpmf = _log_choose(n) + k * np.log(p) + (n - k) * np.log1p(-p)
    part = logpmf[x:] if upper else logpmf[:x + 1]
    top = part.max()
    return float(np.exp(top) * np.exp(part - top).sum())


def clopper_pearson(x, n, level=0.95):
    """Exact binomial interval for a rate, by bisection on the binomial tails."""
    tail = (1 - level) / 2

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lower = 0.0 if x == 0 else solve(lambda p: _binomial_tail(x, n, p, upper=True) < tail)
    upper = 1.0 if x == n else solve(lambda p: _binomial_tail(x, n, p, upper=False) > tail)
    return lower, upper


def var_scorecard(var99, confidence=CONFIDENCE, authorization=None):
    """99% VaR: breaches, coverage and clustering tests, and mean quantile loss for each model."""
    _guard(var99, ["loss"] + VAR_MODELS, authorization)
    rows = []
    for model in VAR_MODELS:
        hits = (var99["loss"] > var99[model]).to_numpy()
        uc, ind = kupiec(hits, 1 - confidence), christoffersen(hits, 1 - confidence)
        rows.append({"model": model, "days": len(hits), "breaches": int(hits.sum()), "expected": uc["expected"],
                     "ratio": hits.sum() / uc["expected"], "p_uc": uc["p_uc"], "p_ind": ind["p_ind"],
                     "quantile_loss_bp": 10000 * quantile_loss(var99["loss"], var99[model], confidence).mean()})
    return pd.DataFrame(rows).set_index("model")


def es_scorecard(es, alpha=ES_LEVEL, block=BINDING_BLOCK, repetitions=REPETITIONS, seed=SEED, authorization=None):
    """97.5% VaR/ES: coverage, FZ0 (with a paired block-bootstrap interval against Gaussian), McNeil-Frey."""
    _guard(es, ["loss"] + [f"{m} {part}" for m in ES_MODELS for part in ("VaR", "ES", "sigma")], authorization)
    daily = {m: fz0(es["loss"], es[f"{m} VaR"], es[f"{m} ES"], alpha) for m in ES_MODELS}
    gaps = np.column_stack([daily[m] - daily["Gaussian"] for m in ES_MODELS])
    boot = block_bootstrap_means(gaps, block, repetitions, seed)
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    rows = []
    for j, m in enumerate(ES_MODELS):
        hits = (es["loss"] > es[f"{m} VaR"]).to_numpy()
        uc = kupiec(hits, 1 - alpha)
        mf = mcneil_frey(es["loss"], es[f"{m} VaR"], es[f"{m} ES"], es[f"{m} sigma"], repetitions, seed)
        rows.append({"model": m, "breaches": int(hits.sum()), "expected": uc["expected"], "p_uc": uc["p_uc"],
                     "fz0": float(daily[m].mean()), "fz0_minus_gaussian": float(gaps[:, j].mean()),
                     "fz0_lower": float(lo[j]), "fz0_upper": float(hi[j]), **mf})
    return pd.DataFrame(rows).set_index("model")


def reliability(var99, states, by="vol_state", confidence=CONFIDENCE, min_expected=MIN_EXPECTED, authorization=None):
    """Breach ratio (observed / expected) per model and ex-ante condition, with a 95% binomial reference
    interval (Clopper-Pearson). It assumes independent breaches, so it may understate uncertainty when
    breaches cluster. Exploratory and univariate: no adjustment for the other condition."""
    _guard(var99, ["loss"] + VAR_MODELS, authorization)
    if not states.index.equals(var99.index):
        raise ValueError("Conditions and forecasts must share the same dates.")
    rows = []
    groups = [("All conditions", np.ones(len(var99), dtype=bool))] + \
             [(s, (states[by] == s).to_numpy()) for s in (VOL_STATES if by == "vol_state" else CORR_STATES)]
    for state, mask in groups:
        n = int(mask.sum())
        if n == 0:
            continue
        expected = n * (1 - confidence)
        for model in VAR_MODELS:
            x = int((var99["loss"].to_numpy()[mask] > var99[model].to_numpy()[mask]).sum())
            lo, hi = clopper_pearson(x, n)
            rows.append({"condition": state, "model": model, "days": n, "breaches": x, "expected": expected,
                         "ratio": x / expected, "ratio_lower": lo / (1 - confidence),
                         "ratio_upper": hi / (1 - confidence), "judged": expected >= min_expected,
                         "quantile_loss_bp": 10000 * quantile_loss(var99["loss"].to_numpy()[mask],
                                                                   var99[model].to_numpy()[mask],
                                                                   confidence).mean()})
    return pd.DataFrame(rows)


def breach_anatomy(var99, authorization=None):
    """Ordered, counterfactual classification of rolling-Gaussian (V0C0) breaches (SPECS_PHASE1B section 1). The
    order matters: `correlation_alone_removes` gives the reverse path. These are model comparisons, not causes.
    removed by volatility updating (V1C0 holds); removed only by correlation updating (V1C0 breaches, V1C1
    holds); not removed by either. Also reports how many unremoved breaches FHS would have covered."""
    _guard(var99, ["loss"] + VAR_MODELS, authorization)
    loss = var99["loss"]
    base = loss > var99["Gaussian"]
    vol = base & (loss <= var99["V1C0"])
    corr_only = base & (loss > var99["V1C0"]) & (loss <= var99["EWMA Gaussian"])
    neither = base & (loss > var99["V1C0"]) & (loss > var99["EWMA Gaussian"])
    return {"base_breaches": int(base.sum()), "removed_by_volatility": int(vol.sum()),
            "removed_only_by_correlation": int(corr_only.sum()), "not_removed": int(neither.sum()),
            "not_removed_but_fhs_holds": int((neither & (loss <= var99["FHS"])).sum()),
            "correlation_alone_removes": int((base & (loss <= var99["V0C1"])).sum())}


# ---------- pre-registered contrasts and hypotheses ----------------------------------------------------

def contrasts(var99_by_portfolio, block=BINDING_BLOCK, repetitions=REPETITIONS, seed=SEED, confidence=CONFIDENCE,
              authorization=None):
    """V, C, I, T and V - C per portfolio (mean 99% quantile loss in bp, positive = the upgrade helped),
    with paired circular block-bootstrap draws shared across contrasts and portfolios."""
    keys = list(var99_by_portfolio)
    index = var99_by_portfolio[keys[0]].index
    columns, names = [], []
    for key in keys:
        frame = var99_by_portfolio[key]
        _guard(frame, ["loss"] + list(CELLS.values()), authorization)
        if not frame.index.equals(index):
            raise ValueError("All portfolios must share the same evaluation dates.")
        q = {cell: 10000 * quantile_loss(frame["loss"], frame[col], confidence) for cell, col in CELLS.items()}
        v = 0.5 * ((q["V0C0"] - q["V1C0"]) + (q["V0C1"] - q["V1C1"]))
        c = 0.5 * ((q["V0C0"] - q["V0C1"]) + (q["V1C0"] - q["V1C1"]))
        i = q["V1C0"] + q["V0C1"] - q["V0C0"] - q["V1C1"]
        t = q["V0C0"] - q["V1C1"]
        for name, values in (("V", v), ("C", c), ("I", i), ("T", t), ("V-C", v - c)):
            columns.append(np.asarray(values))
            names.append((key, name))
    data = np.column_stack(columns)
    boot = block_bootstrap_means(data, block, repetitions, seed)
    point = data.mean(axis=0)
    table = pd.DataFrame({"portfolio": [k for k, _ in names], "contrast": [n for _, n in names], "estimate": point,
                          "lower_95": np.quantile(boot, H3_PERCENTILES[0], axis=0),
                          "upper_95": np.quantile(boot, H3_PERCENTILES[1], axis=0),
                          "lower_97_5": np.quantile(boot, H12_PERCENTILES[0], axis=0),
                          "upper_97_5": np.quantile(boot, H12_PERCENTILES[1], axis=0)})
    draws = pd.DataFrame(boot, columns=pd.MultiIndex.from_tuples(names))
    return table, draws, pd.Series(point, index=pd.MultiIndex.from_tuples(names))


def _verdict(lower, upper):
    return "supported" if lower > 0 else "contradicted" if upper < 0 else "inconclusive"


def _percentiles_all_draws(values, q):
    """Percentiles over every draw, none discarded. Finite draws: numpy's linear interpolation, exactly as in the
    development study. Infinite draws are ordered at the extremes; an endpoint whose neighbouring order statistics
    include an infinite draw takes that infinite value. Undefined (NaN) draws cannot be ordered: callers check first."""
    v = np.asarray(values, dtype=float)
    if np.isfinite(v).all():
        return np.quantile(v, q)
    if np.isnan(v).any():
        raise ValueError("Undefined draws cannot be ordered.")
    s = np.sort(v)
    out = []
    for x in q:
        pos = x * (len(s) - 1)
        lo, hi = int(np.floor(pos)), int(np.ceil(pos))
        a, b = s[lo], s[hi]
        out.append(a if lo == hi or a == b or np.isinf(a) else b if np.isinf(b) else a + (pos - lo) * (b - a))
    return np.array(out)


def h2_ratio_diagnostics(draws):
    """Counts of nonfinite H2 ratio draws (C/T difference), reported whatever the outcome; no draw is discarded."""
    diff = (draws[("equal_49", "C")] / draws[("equal_49", "T")]
            - draws[("tech_comms", "C")] / draws[("tech_comms", "T")]).to_numpy()
    return {"draws": len(diff), "finite": int(np.isfinite(diff).sum()), "plus_infinite": int((diff == np.inf).sum()),
            "minus_infinite": int((diff == -np.inf).sum()), "undefined": int(np.isnan(diff).sum())}


def hypotheses(table, draws, point):
    """Evaluate H1-H3 exactly as recorded in protocol/protocol.json; report every outcome."""
    get = lambda p, c: table.set_index(["portfolio", "contrast"]).loc[(p, c)]  # noqa: E731
    out = []
    h1 = get("tech_comms", "V-C")
    out.append({"id": "H1", "statement": "Technology & Communications: V - C > 0", "estimate": h1["estimate"],
                "lower": h1["lower_97_5"], "upper": h1["upper_97_5"], "interval": "97.5%",
                "outcome": _verdict(h1["lower_97_5"], h1["upper_97_5"])})
    t_eq, t_tech = get("equal_49", "T"), get("tech_comms", "T")
    excludes = lambda r: r["lower_97_5"] > 0 or r["upper_97_5"] < 0  # noqa: E731
    if excludes(t_eq) and excludes(t_tech):
        ratio_point = (point[("equal_49", "C")] / point[("equal_49", "T")]
                       - point[("tech_comms", "C")] / point[("tech_comms", "T")])
        diff = draws[("equal_49", "C")] / draws[("equal_49", "T")] - draws[("tech_comms", "C")] / draws[("tech_comms", "T")]
        undefined = int(np.isnan(diff.to_numpy()).sum())
        if undefined:                               # protocol holdout_analysis.h2_nonfinite_draws
            lo = hi = np.nan
            outcome = f"not evaluable ({undefined} undefined ratio draws)"
        else:
            lo, hi = _percentiles_all_draws(diff, H12_PERCENTILES)
            outcome = _verdict(lo, hi)
    else:
        ratio_point = lo = hi = np.nan
        outcome = "not evaluable (a T interval includes 0)"
    out.append({"id": "H2", "statement": "C/T larger for the 49-industry benchmark than for Technology & Communications",
                "estimate": ratio_point, "lower": lo, "upper": hi, "interval": "97.5%", "outcome": outcome})
    h3 = get("fin_re", "V-C")
    direction = ("V - C above 0" if h3["lower_95"] > 0 else "V - C below 0" if h3["upper_95"] < 0
                 else "interval includes 0")
    out.append({"id": "H3", "statement": "Financials & Real Estate: V - C (two-sided, no direction predicted)",
                "estimate": h3["estimate"], "lower": h3["lower_95"], "upper": h3["upper_95"], "interval": "95%",
                "outcome": f"reported: {direction}"})
    return pd.DataFrame(out).set_index("id")


def denominator_diagnostics(draws, keys=("equal_49", "tech_comms"), near_zero_bp=0.1):
    """Aggregate checks on the bootstrap draws of T used as H2's denominators (review 2026-12-16). No draw is
    discarded; this only reports whether the ratio is numerically well posed."""
    rows = []
    for key in keys:
        t = draws[(key, "T")].to_numpy()
        finite = t[np.isfinite(t)]
        rows.append({"portfolio": key, "draws": len(t), "nonfinite": int((~np.isfinite(t)).sum()),
                     "zero": int((t == 0).sum()), "nonpositive": int((t <= 0).sum()),
                     f"below_{near_zero_bp:g}bp": int((t < near_zero_bp).sum()), "min": float(finite.min()),
                     "q0.1%": float(np.quantile(finite, 0.001)), "q1.25%": float(np.quantile(finite, 0.0125)),
                     "median": float(np.median(finite))})
    return pd.DataFrame(rows).set_index("portfolio")
