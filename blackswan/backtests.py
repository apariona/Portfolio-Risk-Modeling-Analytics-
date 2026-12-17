"""Formal VaR exception backtests: Kupiec, Christoffersen and a Basel-style traffic light.

All tests take a sequence of exception indicators (True when the realized loss is
strictly greater than the forecast threshold) and the nominal exception probability
p = 1 - confidence. Log-likelihoods use the convention 0 * ln(0) = 0. Chi-square tail
probabilities are asymptotic; each result carries warnings where they are weak.
"""
from math import erfc, exp, isnan, lgamma, log, nan, sqrt

import numpy as np
import pandas as pd

from .holdout import check_dates

MIN_EXPECTED = 5          # Rule of thumb below which chi-square p-values are flagged.
BASEL_WINDOW = 250
BASEL_CONFIDENCE = 0.99
BASEL_YELLOW, BASEL_RED = 5, 10   # Basel Committee (1996) zones for 250 observations at 99%.


def _xlogy(x, y):
    return 0.0 if x == 0 else x * log(y)


def chi2_sf(statistic, df):
    """Upper-tail chi-square probability for 1 or 2 degrees of freedom (closed forms)."""
    if isnan(statistic):
        return nan
    statistic = max(statistic, 0.0)
    if df == 1:
        return erfc(sqrt(statistic / 2))
    if df == 2:
        return exp(-statistic / 2)
    raise ValueError("Only 1 or 2 degrees of freedom are supported.")


def _binomial_mass(terms, n, p):
    logs = [lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p)
            for i in terms]
    top = max(logs)
    return min(1.0, exp(top) * sum(exp(v - top) for v in logs))


def binomial_cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), summed in log space."""
    if k < 0:
        return 0.0
    return 1.0 if k >= n else _binomial_mass(range(k + 1), n, p)


def binomial_sf(k, n, p):
    """P(X >= k), summed directly so that very small tail probabilities keep their precision."""
    if k <= 0:
        return 1.0
    return 0.0 if k > n else _binomial_mass(range(k, n + 1), n, p)


def _indicators(hits, authorization):
    if isinstance(hits, pd.Series):
        check_dates(hits.index, authorization)
    values = np.asarray(hits)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("Supply a non-empty one-dimensional exception sequence.")
    if values.dtype != bool:
        if not np.isin(values, [0, 1]).all():
            raise ValueError("Exception indicators must be boolean or 0/1.")
        values = values.astype(bool)
    return values


def _check_p(p):
    if not 0 < p < 1:
        raise ValueError("Nominal exception probability must lie strictly between 0 and 1.")


def kupiec(hits, p=1 - BASEL_CONFIDENCE, authorization=None):
    """Kupiec (1995) proportion-of-failures likelihood-ratio test of unconditional coverage."""
    _check_p(p)
    h = _indicators(hits, authorization)
    n, x = int(h.size), int(h.sum())
    rate = x / n
    ll_null = _xlogy(n - x, 1 - p) + _xlogy(x, p)
    ll_alt = _xlogy(n - x, 1 - rate) + _xlogy(x, rate)
    lr = max(2 * (ll_alt - ll_null), 0.0)
    warnings = []
    if x == 0:
        warnings.append("no exceptions")
    if x == n:
        warnings.append("every observation is an exception")
    if n * p < MIN_EXPECTED:
        warnings.append(f"expected exceptions {n * p:.2f} < {MIN_EXPECTED}: chi-square p-value is unreliable")
    return {"n": n, "exceptions": x, "expected": n * p, "rate": rate, "lr_uc": lr,
            "p_uc": chi2_sf(lr, 1),
            "binom_p_at_most": binomial_cdf(x, n, p),
            "binom_p_at_least": binomial_sf(x, n, p),
            "warnings": "; ".join(warnings)}


def transition_counts(hits):
    h = np.asarray(hits, dtype=bool)
    a, b = h[:-1], h[1:]
    return {"n00": int((~a & ~b).sum()), "n01": int((~a & b).sum()),
            "n10": int((a & ~b).sum()), "n11": int((a & b).sum())}


def christoffersen(hits, p=1 - BASEL_CONFIDENCE, authorization=None):
    """Christoffersen (1998) first-order Markov tests on the n - 1 consecutive transitions.

    lr_ind tests independence (H0: pi01 = pi11). lr_cc tests conditional coverage
    (H0: pi01 = pi11 = p) on the same transitions, so lr_cc = lr_uc_transitions + lr_ind
    holds exactly. lr_uc_transitions is the Kupiec statistic on observations 2..n; the
    stand-alone kupiec() result uses all n observations and can differ slightly.
    """
    _check_p(p)
    h = _indicators(hits, authorization)
    if h.size < 2:
        raise ValueError("At least two observations are required for transition tests.")
    c = transition_counts(h)
    n00, n01, n10, n11 = c["n00"], c["n01"], c["n10"], c["n11"]
    from_calm, from_hit = n00 + n01, n10 + n11
    total = from_calm + from_hit
    warnings = []
    pi01 = n01 / from_calm if from_calm else nan
    pi11 = n11 / from_hit if from_hit else nan
    pi = (n01 + n11) / total
    ll_markov = _xlogy(n00, 1 - pi01) + _xlogy(n01, pi01) + _xlogy(n10, 1 - pi11) + _xlogy(n11, pi11) \
        if from_calm and from_hit else nan
    ll_iid = _xlogy(n00 + n10, 1 - pi) + _xlogy(n01 + n11, pi)
    ll_p = _xlogy(n00 + n10, 1 - p) + _xlogy(n01 + n11, p)
    lr_uc_t = max(2 * (ll_iid - ll_p), 0.0)
    if not from_hit:
        warnings.append("no exception before the final date: independence is not testable")
    elif not from_calm:
        warnings.append("no non-exception before the final date: independence is not testable")
    lr_ind = max(2 * (ll_markov - ll_iid), 0.0) if not isnan(ll_markov) else nan
    lr_cc = lr_uc_t + lr_ind
    if from_hit and from_hit < MIN_EXPECTED:
        warnings.append(f"only {from_hit} transitions out of an exception: independence inference is weak")
    if total * p < MIN_EXPECTED:
        warnings.append(f"expected exceptions {total * p:.2f} < {MIN_EXPECTED}: chi-square p-values are unreliable")
    return {**c, "pi01": pi01, "pi11": pi11, "pi": pi,
            "lr_uc_transitions": lr_uc_t, "lr_ind": lr_ind, "p_ind": chi2_sf(lr_ind, 1),
            "lr_cc": lr_cc, "p_cc": chi2_sf(lr_cc, 2), "warnings": "; ".join(warnings)}


def basel_zone(exceptions):
    return "red" if exceptions >= BASEL_RED else "yellow" if exceptions >= BASEL_YELLOW else "green"


def traffic_light(hits, confidence=BASEL_CONFIDENCE, window=BASEL_WINDOW, authorization=None):
    """Rolling 250-observation exception counts and Basel-style zones for 99% VaR.

    A diagnostic modelled on the Basel Committee's 1996 backtesting framework. It is
    not a regulatory compliance determination: it uses a hypothetical research
    portfolio, not a bank's trading-desk P&L, and ignores supervisory discretion."""
    if not np.isclose(confidence, BASEL_CONFIDENCE) or window != BASEL_WINDOW:
        raise ValueError("Traffic-light zones are defined only for 99% VaR over 250 observations.")
    h = _indicators(hits, authorization)
    if h.size < window:
        raise ValueError(f"At least {window} observations are required.")
    counts = np.convolve(h.astype(int), np.ones(window, dtype=int), mode="valid")
    index = hits.index[window - 1:] if isinstance(hits, pd.Series) else pd.RangeIndex(window - 1, h.size)
    return pd.DataFrame({"exceptions": counts, "zone": [basel_zone(int(c)) for c in counts]}, index=index)


def traffic_light_summary(rolling):
    zones = rolling["zone"].value_counts(normalize=True)
    red = rolling.index[rolling["zone"] == "red"]
    return {"windows": len(rolling), "max_exceptions": int(rolling["exceptions"].max()),
            **{f"share_{z}": float(zones.get(z, 0.0)) for z in ("green", "yellow", "red")},
            "first_red_window_end": str(red[0].date()) if len(red) and hasattr(red[0], "date") else None}


def backtest_table(frame, confidence=BASEL_CONFIDENCE, authorization=None):
    """One row per forecast column of `frame` (which also holds the realized `loss`)."""
    check_dates(frame.index, authorization)
    p = 1 - confidence
    rows = []
    for model, threshold in frame.drop(columns="loss").items():
        hits = frame["loss"] > threshold
        uc, mc = kupiec(hits, p, authorization), christoffersen(hits, p, authorization)
        row = {"model": model, **{k: v for k, v in uc.items() if k != "warnings"},
               **{k: v for k, v in mc.items() if k != "warnings"},
               "warnings": "; ".join(w for w in (uc["warnings"], mc["warnings"]) if w)}
        if np.isclose(confidence, BASEL_CONFIDENCE) and len(hits) >= BASEL_WINDOW:
            row.update({f"tl_{k}": v for k, v in traffic_light_summary(traffic_light(hits, authorization=authorization)).items()})
        rows.append(row)
    return pd.DataFrame(rows)
