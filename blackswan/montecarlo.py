"""Monte Carlo scenario engine (M4). Pure functions; no interface code.

Conventions (DECISIONS D-014):
* Every generator simulates daily industry LOG returns x and converts them with r = exp(x) - 1,
  so a simple return below -100% cannot occur. No truncation is ever applied.
* Centering (the same rule for every generator): historical means are discarded and each industry's
  daily LOG return is given mean m_i = ln(1 + R) / 252 - S'_ii / 2, where R is the assumed annual
  return and S' the (stressed) log-return covariance. All generators therefore share the first two
  moments of log returns and differ only in distribution shape. What this implies for simple returns
  differs by generator:
    gaussian   E[1 + r_i] = (1 + R)^(1/252) exactly (lognormal identity);
    bootstrap  E[x_i] = m_i exactly over the pool; E[1 + r_i] matches only to second order;
    student_t  E[x_i] = m_i exactly, but E[1 + r_i] is infinite (no moment generating function),
               so R is a Gaussian-equivalent location, not an expected simple return.
  Outputs therefore use medians and percentiles, never means of simple outcomes.
* Stress: vol multiplier k and correlation stress lam act on the log-return covariance,
  S' = D_k [(1 - lam) R + lam 11'] D_k. Bootstrap rows are mapped by the minimum-displacement linear
  covariance map T = S^-1/2 (S^1/2 S' S^1/2)^1/2 S^-1/2, which takes the pool covariance exactly to S',
  is order-invariant, and is T = I without stress and T = k I for a pure volatility shock. If a stress
  cannot be reached exactly (rank-deficient calibration), the run is refused; nothing is approximated.
* Covariance convention: the population covariance (ddof = 0) of log returns over the calibration window,
  so the bootstrap pool reproduces S (and, after stress, S') exactly (D-014 addendum, 2026-12-16).
* Generators also differ in dependence through time: Gaussian and Student-t days are iid; historical
  replay keeps the serial structure inside each 10-day block.
* Only the held industries are simulated, one day at a time (memory O(paths x holdings)).
* Calibration and validation use development data only (to 31 Dec 2020).
"""
from dataclasses import dataclass, field
from math import ceil, lgamma, log, pi

import numpy as np
import pandas as pd

from .analytics import development_panel, weight_vector
from .backtests import christoffersen, kupiec
from .risk import START

TRADING_DAYS = 252
BLOCK = 10
NU_GRID = np.exp(np.linspace(np.log(3.0), np.log(100.0), 80))
MIN_FULL_PRECISION_DAYS = 250
GENERATORS = ("gaussian", "student_t", "bootstrap")
REGIMES = {
    "Recent: last 500 trading days": None,
    "Full history, 1984–2020": ("1984-01-01", "2020-12-31"),
    "1987 crash, Aug 1987 – Jan 1988": ("1987-08-01", "1988-01-31"),
    "Dot-com bust, 2000–2002": ("2000-01-01", "2002-12-31"),
    "Financial crisis, Sep 2008 – Mar 2009": ("2008-09-01", "2009-03-31"),
    "Pandemic shock, Feb – Jun 2020": ("2020-02-01", "2020-06-30"),
}


def minimum_days(holdings):
    """Shortest calibration window accepted: at least 60 days and twice the number of holdings."""
    return max(60, 2 * holdings)


def daily_log_center(annual_return):
    if annual_return <= -1:
        raise ValueError("Assumed annual return must exceed -100%.")
    return log(1 + annual_return) / TRADING_DAYS


@dataclass(frozen=True)
class Calibration:
    labels: tuple
    weights: np.ndarray
    center: float                 # ln(1 + R) / 252: assumed daily log growth before the variance term
    cov: np.ndarray               # population covariance of log returns (ddof = 0)
    rows: np.ndarray              # calibration log-return deviations from their mean (bootstrap pool)
    start: str
    end: str
    days: int
    regularized: bool
    notes: tuple = field(default_factory=tuple)


def _cholesky(matrix):
    """Cholesky factor with a minimal diagonal ridge if the matrix is not numerically positive definite."""
    scale = float(np.mean(np.diag(matrix))) or 1.0
    for ridge in (0.0, 1e-12, 1e-10, 1e-8, 1e-6, 1e-4):
        try:
            return np.linalg.cholesky(matrix + ridge * scale * np.eye(len(matrix))), ridge > 0
        except np.linalg.LinAlgError:
            continue
    raise ValueError("Covariance matrix is too close to singular to simulate.")


def calibrate(panel, weights, start=None, end="2020-12-31", window=500, annual_return=0.0):
    """Estimate the log-return covariance and bootstrap pool for the held industries.

    With start=None the window is the last `window` trading days up to `end`."""
    w = weight_vector(panel, weights)
    data = development_panel(panel)[w.index]
    data = data.loc[:end].tail(window) if start is None else data.loc[start:end]
    holdings = len(w)
    if len(data) < minimum_days(holdings):
        raise ValueError(f"Calibration window has {len(data)} days; at least {minimum_days(holdings)} are needed "
                         f"for {holdings} holdings. Choose a longer window.")
    if data.isna().any().any() or (data <= -1).any().any() or not np.isfinite(data.to_numpy()).all():
        raise ValueError("Calibration window contains missing or impossible returns.")
    logs = np.log1p(data.to_numpy())
    center = daily_log_center(annual_return)
    rows = logs - logs.mean(axis=0)
    cov = np.atleast_2d(np.cov(logs, rowvar=False, ddof=0))
    if (np.diag(cov) <= 0).any():
        raise ValueError("A holding has zero variance in the calibration window; it cannot be simulated.")
    _, regularized = _cholesky(cov)
    notes = []
    if len(data) < MIN_FULL_PRECISION_DAYS:
        notes.append(f"Short calibration window ({len(data)} days): estimates are imprecise.")
    if regularized:
        notes.append("Covariance is nearly singular (holdings move almost in lockstep). Simulation uses an exact square root; the fat-tail calibration adds a minimal ridge, and some stress settings may be refused.")
    return Calibration(tuple(w.index), w.to_numpy(), center, cov, rows, str(data.index[0].date()),
                       str(data.index[-1].date()), len(data), regularized, tuple(notes))


def stressed_covariance(cov, vol_multiplier=1.0, corr_stress=0.0):
    """S' = D_k [(1 - lam) R + lam 11'] D_k: scale volatilities by k and pull correlations toward one."""
    if not np.isfinite(vol_multiplier) or vol_multiplier <= 0 or not 0 <= corr_stress <= 1:
        raise ValueError("Volatility multiplier must be positive and correlation stress in [0, 1].")
    sd = np.sqrt(np.diag(cov))
    corr = cov / np.outer(sd, sd)
    stressed = (1 - corr_stress) * corr + corr_stress * np.ones_like(corr)
    return np.outer(sd, sd) * vol_multiplier ** 2 * stressed


def drift(cal, stressed_cov):
    """Per-industry mean of daily log returns, m_i = center - S'_ii / 2 (see module notes)."""
    return cal.center - np.diag(stressed_cov) / 2


STRESS_TOLERANCE = 1e-8      # maximum relative (Frobenius) error of an achieved covariance


def _psd_sqrt(matrix, inverse=False, floor=1e-12):
    """Symmetric square root via eigendecomposition. The forward root clips only round-off negatives to zero,
    so it is exact for singular PSD matrices (e.g. 100% diversification breakdown). The inverse root floors
    eigenvalues at floor x the largest; whether the result is usable is checked by the caller."""
    values, vectors = np.linalg.eigh((matrix + matrix.T) / 2)
    if inverse:
        roots = 1 / np.sqrt(np.clip(values, floor * max(values.max(), 1e-300), None))
    else:
        roots = np.sqrt(np.clip(values, 0.0, None))
    return (vectors * roots) @ vectors.T


def _relative_error(achieved, target):
    return float(np.linalg.norm(achieved - target) / max(np.linalg.norm(target), 1e-300))


def covariance_factor(target):
    """A factor F with F F' = target: Cholesky when the matrix is positive definite without any ridge,
    otherwise the exact symmetric PSD root (singular targets, e.g. 100% breakdown). Raises if neither
    reproduces the target within STRESS_TOLERANCE."""
    try:
        factor = np.linalg.cholesky(target)
    except np.linalg.LinAlgError:
        factor = _psd_sqrt(target)
    if _relative_error(factor @ factor.T, target) > STRESS_TOLERANCE:
        raise ValueError("The requested covariance cannot be reproduced exactly; the run was refused.")
    return factor


def stress_map(cov, vol_multiplier=1.0, corr_stress=0.0):
    """Minimum-displacement linear covariance map T with T cov T' = stressed covariance (D-014 section 2).

    T = S^-1/2 (S^1/2 S' S^1/2)^1/2 S^-1/2 is symmetric, independent of the order of the industries, equal to
    the identity without stress and to k I for a pure volatility shock, and among linear maps reaching S' it
    changes each historical day the least (minimum E|Tx - x|^2). It is a centered linear covariance map, not a
    transport of the full distribution. If S is rank-deficient the target may be unreachable by any linear
    map; the achieved covariance is checked and the stress is refused rather than approximated."""
    if vol_multiplier == 1.0 and corr_stress == 0.0:
        return np.eye(len(cov))
    target = stressed_covariance(cov, vol_multiplier, corr_stress)
    if corr_stress == 0.0:
        return vol_multiplier * np.eye(len(cov))
    half, inv_half = _psd_sqrt(cov), _psd_sqrt(cov, inverse=True)
    transform = inv_half @ _psd_sqrt(half @ target @ half) @ inv_half
    if _relative_error(transform @ cov @ transform.T, target) > STRESS_TOLERANCE:
        raise ValueError("This stress cannot be reached exactly from the calibration window (its covariance is "
                         "singular or nearly so). Choose a longer window, other holdings or a different stress.")
    return transform


def estimate_nu(rows, cov, grid=NU_GRID):
    """Profile likelihood of the multivariate-t degrees of freedom with covariance fixed at the sample value.

    Returns (nu, boundary) where boundary is 'upper', 'lower' or None. A boundary solution means the
    optimum lies at the edge of the search range, not that the data are Gaussian."""
    x = rows - rows.mean(axis=0)
    n, k = x.shape
    lower, _ = _cholesky(cov)
    solved = np.linalg.solve(lower, x.T)
    distance = np.sum(solved ** 2, axis=0)
    log_det = 2 * np.sum(np.log(np.diag(lower)))
    loglik = [n * (lgamma((v + k) / 2) - lgamma(v / 2) - k / 2 * log((v - 2) * pi)) - n / 2 * log_det
              - (v + k) / 2 * np.sum(np.log1p(distance / (v - 2))) for v in grid]
    best = int(np.argmax(loglik))
    boundary = "upper" if best == len(grid) - 1 else "lower" if best == 0 else None
    return float(grid[best]), boundary


@dataclass(frozen=True)
class Settings:
    generator: str = "gaussian"
    horizon: int = 21
    paths: int = 10000
    seed: int = 20261215
    rebalancing: str = "daily"          # daily | buy_and_hold
    vol_multiplier: float = 1.0
    corr_stress: float = 0.0
    nu: float | None = None             # Student-t only; estimated from the calibration if None

    def __post_init__(self):
        if self.nu is not None and not (np.isfinite(self.nu) and self.nu > 2):
            raise ValueError("Student-t degrees of freedom must be finite and greater than 2.")
        if not np.isfinite(self.vol_multiplier) or self.vol_multiplier <= 0:
            raise ValueError("Volatility multiplier must be a positive finite number.")
        if not 0 <= self.corr_stress <= 1:
            raise ValueError("Correlation stress must be between 0 and 1.")


@dataclass
class Simulation:
    values: np.ndarray                  # paths x (horizon + 1) portfolio value, starting at `initial`
    contributions: np.ndarray           # paths x holdings, additive and summing to value change
    labels: tuple
    initial: float
    nu: float | None
    nu_boundary: str | None
    min_simple_return: float
    max_simple_return: float

    @property
    def horizon_return(self):
        return self.values[:, -1] / self.initial - 1


def simulate(cal, settings, initial=1.0):
    """Simulate portfolio paths day by day with exact additive industry attribution.

    Daily rebalancing: V_t = V_{t-1}(1 + w'r_t); contribution_i accumulates V_{t-1} w_i r_it.
    Buy-and-hold: holdings h_it = h_i,t-1 (1 + r_it); contribution_i = h_iH - h_i0.
    In both cases sum_i contribution_i = V_H - V_0 exactly."""
    s = settings
    if s.generator not in GENERATORS:
        raise ValueError(f"Unknown generator {s.generator!r}.")
    if not 1 <= s.horizon <= 63 or s.paths < 100:
        raise ValueError("Horizon must be 1-63 trading days and paths at least 100.")
    if s.rebalancing not in ("daily", "buy_and_hold"):
        raise ValueError("Rebalancing must be 'daily' or 'buy_and_hold'.")
    if not np.isfinite(initial) or initial <= 0:
        raise ValueError("Initial portfolio value must be a positive finite number.")
    rng = np.random.default_rng(s.seed)
    n, k, w = s.paths, len(cal.labels), cal.weights
    nu, boundary = None, None
    if s.generator == "bootstrap":
        transform = stress_map(cal.cov, s.vol_multiplier, s.corr_stress)
        pool = cal.rows @ transform.T + drift(cal, stressed_covariance(cal.cov, s.vol_multiplier, s.corr_stress))
        blocks = ceil(s.horizon / BLOCK)
        starts = rng.integers(0, len(pool), size=(n, blocks))
    else:
        target = stressed_covariance(cal.cov, s.vol_multiplier, s.corr_stress)
        factor = covariance_factor(target)
        mu = drift(cal, target)
        if s.generator == "student_t":
            nu, boundary = (s.nu, None) if s.nu else estimate_nu(cal.rows, cal.cov)
    values = np.empty((n, s.horizon + 1))
    values[:, 0] = initial
    contributions = np.zeros((n, k))
    holdings = initial * np.tile(w, (n, 1)) if s.rebalancing == "buy_and_hold" else None
    lowest, highest = np.inf, -np.inf
    for day in range(s.horizon):
        if s.generator == "bootstrap":
            index = (starts[:, day // BLOCK] + day % BLOCK) % len(pool)
            x = pool[index]
        else:
            x = rng.standard_normal((n, k)) @ factor.T
            if s.generator == "student_t":
                x *= np.sqrt((nu - 2) / rng.chisquare(nu, n))[:, None]
            x += mu
        with np.errstate(over="ignore"):
            r = np.expm1(x)
        if not np.isfinite(r).all():
            raise ValueError("A simulated return overflowed. The run was stopped rather than clipped; "
                             "try a lower volatility shock or the Normal generator.")
        lowest, highest = min(lowest, float(r.min())), max(highest, float(r.max()))
        if holdings is None:
            previous = values[:, day]
            contributions += previous[:, None] * w * r
            values[:, day + 1] = previous * (1 + r @ w)
        else:
            contributions += holdings * r
            holdings = holdings * (1 + r)
            values[:, day + 1] = holdings.sum(axis=1)
        if not np.isfinite(values[:, day + 1]).all():
            raise ValueError("Simulated portfolio values became non-finite; the run was stopped.")
    return Simulation(values, contributions, cal.labels, initial, nu, boundary, lowest, highest)


def var_es(losses, alpha):
    """Empirical VaR and Expected Shortfall of a loss sample (losses positive) at level alpha.

    VaR is the lower empirical quantile L_(k), k = ceil(N alpha). ES follows Acerbi and Tasche (2002):
    ES = [sum of losses strictly above VaR + VaR (N(1 - alpha) - #{L > VaR})] / (N(1 - alpha)),
    which gives fractional weight to ties at the VaR and equals the mean of the worst N(1 - alpha)
    losses when N(1 - alpha) is an integer and there are no ties."""
    losses = np.sort(np.asarray(losses, dtype=float))
    n = len(losses)
    if n == 0 or not 0 < alpha < 1:
        raise ValueError("Need a non-empty sample and 0 < alpha < 1.")
    k = max(1, ceil(n * alpha - 1e-9))
    var = losses[k - 1]
    tail = n * (1 - alpha)
    above = losses[losses > var]
    return float(var), float((above.sum() + var * (tail - len(above))) / tail)


def batch_standard_error(losses, alpha, batches=20):
    """Approximate Monte Carlo standard errors of VaR and ES by batch means (sampling error only)."""
    parts = np.array_split(np.asarray(losses), batches)
    estimates = np.array([var_es(part, alpha) for part in parts])
    return tuple(estimates.std(axis=0, ddof=1) / np.sqrt(batches))


def summarize(sim, levels=(0.95, 0.99, 0.975), threshold=0.10):
    """Headline metrics in fractions of initial value. Means are not reported (see module notes)."""
    loss = -sim.horizon_return
    out = {"paths": len(loss), "median_return": float(np.median(sim.horizon_return)),
           "prob_loss": float(np.mean(loss > 0)), "prob_loss_over_threshold": float(np.mean(loss > threshold)),
           "threshold": threshold}
    log_outcome = np.log1p(sim.horizon_return)
    spread = log_outcome.std()
    out["log_skewness"] = float(np.mean((log_outcome - log_outcome.mean()) ** 3) / spread ** 3) if spread > 0 else 0.0
    for alpha in levels:
        var, es = var_es(loss, alpha)
        se_var, se_es = batch_standard_error(loss, alpha)
        tag = f"{alpha * 100:g}"
        out.update({f"var_{tag}": var, f"es_{tag}": es, f"var_{tag}_se": se_var, f"es_{tag}_se": se_es})
    return out


def percentile_bands(sim, quantiles=(0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)):
    return pd.DataFrame(np.quantile(sim.values, quantiles, axis=0).T / sim.initial, columns=list(quantiles))


def tail_attribution(sim, tail=0.01):
    """Average industry contribution (fraction of initial value) over the worst `tail` share of paths."""
    count = max(1, int(round(tail * len(sim.values))))
    worst = np.argsort(sim.values[:, -1])[:count]
    mean = sim.contributions[worst].mean(axis=0) / sim.initial
    return pd.Series(mean, index=list(sim.labels)).sort_values()


def exceedance_curve(sim, grid):
    loss = -sim.horizon_return
    return np.array([np.mean(loss > g) for g in grid])


def stress_comparison(cal, settings, initial=1.0, alpha=0.975):
    """Baseline, volatility-only, correlation-only and combined stress with common random numbers
    (same seed, same draws; only the covariance map differs). Common draws reduce, but do not remove, the
    simulation noise in the differences."""
    cases = {"Baseline": (1.0, 0.0), "Volatility shock": (settings.vol_multiplier, 0.0),
             "Diversification breakdown": (1.0, settings.corr_stress),
             "Both": (settings.vol_multiplier, settings.corr_stress)}
    rows = []
    nu = settings.nu
    if settings.generator == "student_t" and nu is None:
        nu, _ = estimate_nu(cal.rows, cal.cov)
    for name, (k, lam) in cases.items():
        sim = simulate(cal, Settings(settings.generator, settings.horizon, settings.paths, settings.seed,
                                     settings.rebalancing, k, lam, nu), initial)
        var, es = var_es(-sim.horizon_return, alpha)
        rows.append({"case": name, "vol_multiplier": k, "corr_stress": lam, "var": var, "es": es,
                     "median_return": float(np.median(sim.horizon_return))})
    return pd.DataFrame(rows)


def lognormal_one_day_moments(cal, vol_multiplier=1.0, corr_stress=0.0):
    """Exact mean and standard deviation of the one-day portfolio simple return under the Gaussian
    generator. With log drift m_i = c - S_ii/2: E r_i = exp(c) - 1 and Cov(r_i, r_j) = exp(2c)(exp(S_ij) - 1)."""
    s = stressed_covariance(cal.cov, vol_multiplier, corr_stress)
    mean = np.full(len(s), np.exp(cal.center) - 1)
    cov = np.exp(2 * cal.center) * np.expm1(s)
    w = cal.weights
    return float(w @ mean), float(np.sqrt(w @ cov @ w))


def walk_forward_validation(panel, weights, generator, horizon=10, window=500, paths=2000, seed=7,
                            levels=(0.95, 0.99)):
    """Chronological development-period check of horizon-day VaR on non-overlapping windows.

    For each window starting on or after 2 Jan 1987: calibrate on the previous `window` days only,
    simulate (zero drift, daily rebalancing, no stress), and compare with the realized compounded loss.
    All windows end on or before 31 Dec 2020; this is not out-of-sample (holdout) evidence."""
    w = weight_vector(panel, weights)
    data = development_panel(panel)[w.index]
    values = data.to_numpy()
    logs = np.log1p(values)
    dates = data.index
    first = int(np.searchsorted(dates, pd.Timestamp(START)))
    if first < window:
        raise ValueError(f"Validation needs {window} trading days before {START}; only {first} are available.")
    rows = []
    rng = np.random.default_rng(seed)
    for i in range(first, len(dates) - horizon + 1, horizon):
        history = logs[i - window:i]
        cov = np.atleast_2d(np.cov(history, rowvar=False, ddof=0))
        cal = Calibration(tuple(w.index), w.to_numpy(), 0.0, cov, history - history.mean(axis=0), "", "",
                          window, False)
        sim = simulate(cal, Settings(generator, horizon, paths, int(rng.integers(2 ** 31))))
        realized = 1 - np.prod(1 + values[i:i + horizon] @ w.to_numpy())
        row = {"start": dates[i], "end": dates[i + horizon - 1], "realized_loss": realized}
        loss = -sim.horizon_return
        for alpha in levels:
            row[f"var_{alpha * 100:g}"] = var_es(loss, alpha)[0]
        rows.append(row)
    frame = pd.DataFrame(rows).set_index("start")
    summary = []
    for alpha in levels:
        hits = (frame["realized_loss"] > frame[f"var_{alpha * 100:g}"]).to_numpy()
        test, clustering = kupiec(hits, 1 - alpha), christoffersen(hits, 1 - alpha)
        summary.append({"level": alpha, "windows": test["n"], "breaches": test["exceptions"],
                        "expected": test["expected"], "p_uc": test["p_uc"], "p_ind": clustering["p_ind"],
                        "warnings": "; ".join(w for w in (test["warnings"], clustering["warnings"]) if w)})
    return frame, pd.DataFrame(summary)
