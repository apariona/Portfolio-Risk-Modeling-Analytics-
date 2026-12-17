"""Monte Carlo *sampling* uncertainty for simulated risk figures (DECISIONS D-017, DESIGN_SPEC §6.4).

These intervals answer one question only: how much would a figure move if the simulation were rerun with
a different set of paths? They do NOT cover model uncertainty (generator, calibration window, stress
settings) or real-world forecasting uncertainty (whether markets behave like the model).

Status: implemented by Claude, 2026-12-16. Methods reviewed by ChatGPT; its corrections (continuity caveat,
predetermined tail thresholds) were applied by Claude and re-checked and approved by ChatGPT through source review
and synthetic tests, for the local release (2026-12-16). Real-data figures are reproduced by Claude only.
New module, so the validated engine files are untouched.
"""
from math import ceil, lgamma, log, sqrt

import numpy as np

Z95 = 1.959963984540054


def _binomial_cdf(n, p):
    """Exact Binomial(n, p) CDF at 0..n, computed in log space (no SciPy dependency)."""
    k = np.arange(n + 1)
    logpmf = (np.array([lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) for i in k])
              + k * log(p) + (n - k) * log(1 - p))
    pmf = np.exp(logpmf - logpmf.max())
    return np.cumsum(pmf / pmf.sum())


def quantile_interval(losses, alpha, confidence=0.95):
    """Distribution-free interval for the alpha-quantile of the simulated loss distribution.

    For n independent draws from a continuous distribution, the number of draws at or below the true
    quantile q is Binomial(n, alpha). Hence P(L_(l) <= q < L_(u)) = P(l <= B <= u - 1). We take the widest
    l and the narrowest u with at most (1 - confidence)/2 probability excluded on each side, so coverage is
    at least `confidence` (exact order-statistic interval; e.g. Conover, Practical Nonparametric Statistics,
    sec. 3.2). Returns (point, lower, upper, achieved_coverage); a side is None if the sample is too small.
    The coverage statement is exact only for a continuous loss distribution. Historical replay resamples a finite
    set of returns, so its simulated losses can tie; the interval is then approximate (ChatGPT M6 review).
    The point estimate is the engine's VaR convention, L_(ceil(n alpha))."""
    x = np.sort(np.asarray(losses, dtype=float))
    n = len(x)
    if n == 0 or not 0 < alpha < 1 or not 0 < confidence < 1:
        raise ValueError("Need a non-empty sample, 0 < alpha < 1 and 0 < confidence < 1.")
    if not np.all(np.isfinite(x)):
        raise ValueError("Losses must be finite.")
    tail = (1 - confidence) / 2
    cdf = _binomial_cdf(n, alpha)                     # cdf[j] = P(B <= j)
    # lower rank l (1-indexed): largest l with P(B <= l - 1) <= tail
    below = np.nonzero(cdf <= tail)[0]
    lower_rank = int(below[-1]) + 1 if len(below) else None
    # upper rank u: smallest u with P(B >= u) = 1 - P(B <= u - 1) <= tail
    above = np.nonzero(1 - cdf <= tail)[0]
    upper_rank = int(above[0]) + 1 if len(above) and above[0] + 1 <= n else None
    lo_b = (lower_rank or 0)
    hi_b = (upper_rank - 1) if upper_rank else n
    coverage = float(cdf[hi_b] - (cdf[lo_b - 1] if lo_b >= 1 else 0.0))
    point = float(x[max(1, ceil(n * alpha - 1e-9)) - 1])
    return (point,
            float(x[lower_rank - 1]) if lower_rank else None,
            float(x[upper_rank - 1]) if upper_rank else None,
            coverage)


def wilson_interval(count, n, confidence=0.95):
    """Wilson score interval for a binomial proportion; well behaved at count = 0 (lower bound 0)."""
    if n <= 0 or count < 0 or count > n:
        raise ValueError("Need 0 <= count <= n and n > 0.")
    z = Z95 if abs(confidence - 0.95) < 1e-12 else _normal_quantile(1 - (1 - confidence) / 2)
    p = count / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def exceedance_band(losses, grid, confidence=0.95):
    """Modelled probability of a loss larger than each grid value, with a POINTWISE Wilson interval.

    Each grid point has its own interval; the band is not simultaneous. Returns arrays
    (probability, lower, upper, count) aligned with `grid`."""
    x = np.sort(np.asarray(losses, dtype=float))
    n = len(x)
    counts = n - np.searchsorted(x, np.asarray(grid, dtype=float), side="right")
    bounds = np.array([wilson_interval(int(c), n, confidence) for c in counts])
    return counts / n, bounds[:, 0], bounds[:, 1], counts


def _normal_quantile(p):
    """Acklam's rational approximation (|error| < 1.2e-9), used only for non-default confidence levels."""
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    if p < 0.02425:
        q = sqrt(-2 * log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - 0.02425:
        return -_normal_quantile(1 - p)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)
