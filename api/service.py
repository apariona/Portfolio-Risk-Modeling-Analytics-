"""Engine access for the API: loading, caching and aggregation into screen-ready payloads.

Only development-period data (to 31 Dec 2020) is ever loaded: `development_panel` drops the reserved
2021-2024 period at load time, and no function here accepts a date. Payloads are aggregate statistics only;
no daily return series leaves this module (docs/LICENSING.md)."""
import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from blackswan import analytics as an
from blackswan import intelligence as mi
from blackswan import montecarlo as mc
from blackswan import sampling
from blackswan.industries import NAMES as INDUSTRY_NAMES
from blackswan.protocol import load_protocol

# Data mode (D-019): "synthetic" (the default, for public presentation; blackswan.synthetic, hand-set parameters)
# or "real" (opt-in, local only: the pinned French archive on this computer). Synthetic mode never calls the data
# loaders, reads data/ or the source archive, or reads evidence/: every figure is computed from the synthetic panel.
MODE = os.environ.get("BLACKSWAN_DATA", "synthetic").strip().lower()
if MODE not in ("real", "synthetic"):
    raise RuntimeError("BLACKSWAN_DATA must be 'real' or 'synthetic'.")
SYNTHETIC = MODE == "synthetic"
if SYNTHETIC:
    from blackswan import synthetic
    NAMES = synthetic.NAMES
else:
    NAMES = INDUSTRY_NAMES

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "phase1b_development_r1"
DATA_END = "2020-12-31"
PATHS = 10_000
SEED = 20261215
DEFAULT_REGIME = "Recent: last 500 trading days"
SERVED_PRESETS = ("equal_49", "tech_comms", "fin_re", "metals_industrial")
DEFAULT_PORTFOLIO = "syn_broad" if SYNTHETIC else "equal_49"
# Named real-market episodes are not offered on synthetic data.
REGIMES = list(mc.REGIMES)[:2] if SYNTHETIC else list(mc.REGIMES)
DATA_NOTICE = ("Synthetic data: illustrative, not market history. Generated with hand-set parameters; "
               "no real-market data is used." if SYNTHETIC else
               "Kenneth R. French 49 industry portfolios (December 2024 archive), downloaded to this computer; "
               "never redistributed.")

MODELS = {   # engine name -> (short label, full description)
    "Gaussian": ("Bell curve", "Normal distribution, equal-weight 500-day volatility and correlation"),
    "V1C0": ("Fast volatility", "Bell curve with EWMA volatility, 500-day correlation"),
    "V0C1": ("Fast correlation", "Bell curve with 500-day volatility, EWMA correlation"),
    "EWMA Gaussian": ("Fast vol. & corr.", "Bell curve with EWMA volatility and correlation (RiskMetrics)"),
    "Historical": ("Historical", "Historical simulation, last 500 days"),
    "FHS": ("Filtered historical", "Filtered historical simulation (volatility-scaled residuals)"),
}
GENERATORS = {"gaussian": "Normal", "student_t": "Fat tails", "bootstrap": "Historical replay"}


class Refusal(ValueError):
    """An input the engine deliberately refuses; reported to the user with the setting to change."""
    def __init__(self, message, setting=None):
        super().__init__(message)
        self.setting = setting


# ---------------------------------------------------------------- data and portfolios
@lru_cache(maxsize=1)
def panel():
    if SYNTHETIC:
        dev = an.development_panel(synthetic.panel())
    else:
        from blackswan.cache import load_source_bytes
        from blackswan.data import SOURCES, ingest
        full, _ = ingest(SOURCES["archive49"], load_source_bytes("archive49"))
        dev = an.development_panel(full)
    if dev.index.max() > pd.Timestamp(DATA_END):          # defence in depth: never serve reserved dates
        raise RuntimeError("Development panel extends past 2020-12-31.")
    return dev


@lru_cache(maxsize=1)
def presets():
    if SYNTHETIC:
        return synthetic.presets()
    from blackswan.presets import load_presets
    return {k: v for k, v in load_presets().items() if k in SERVED_PRESETS}


def resolve(portfolio, weights=None):
    """(key, display name, weights dict or None). Custom weights are validated here."""
    if portfolio == "custom":
        if not weights:
            raise Refusal("A custom portfolio needs at least one holding.", "weights")
        unknown = sorted(set(weights) - set(NAMES))
        if unknown:
            raise Refusal(f"Unknown industries: {', '.join(unknown)}.", "weights")
        if any((not np.isfinite(v)) or v < 0 for v in weights.values()) or max(weights.values()) <= 0:
            raise Refusal("Weights must be non-negative and sum to more than zero.", "weights")
        # Scale by the largest weight before summing, so very large finite weights (e.g. 1e308) cannot overflow.
        top = max(weights.values())
        scaled = {k: v / top for k, v in weights.items() if v > 0}
        total = sum(scaled.values())
        out = {k: v / total for k, v in scaled.items()}
        if not all(np.isfinite(v) and v > 0 for v in out.values()):
            raise Refusal("These weights cannot be normalised; use ordinary positive numbers.", "weights")
        return "custom", "Custom portfolio", out
    if portfolio not in presets():
        raise Refusal(f"Unknown portfolio {portfolio!r}.", "portfolio")
    p = presets()[portfolio]
    return portfolio, p.display_name, p.weights


def _key(weights):
    return None if weights is None else tuple(sorted((k, float(v)) for k, v in weights.items()))


def allocation(weights):
    w = an.weight_vector(panel(), weights)
    w = w[w > 0].sort_values(ascending=False, kind="stable")   # ties keep label order on every NumPy build
    return [{"label": k, "name": NAMES.get(k, k), "weight": float(v)} for k, v in w.items()]


def meta():
    protocol = load_protocol(ROOT / "protocol" / "protocol.json")
    return {
        "data_end": DATA_END, "evidence_period": ["1987-01-02", DATA_END],
        "protocol": {"version": protocol.get("protocol_version"), "status": protocol.get("status")},
        "data_mode": MODE, "data_notice": DATA_NOTICE, "default_portfolio": DEFAULT_PORTFOLIO,
        "portfolios": [{"key": k, "name": p.display_name, "role": p.role, "description": p.description,
                        "allocation": allocation(p.weights)} for k, p in presets().items()],
        "industries": [{"label": k, "name": v, "group": synthetic.GROUP_OF[k] if SYNTHETIC else None} for k, v in NAMES.items()],
        "generators": GENERATORS, "regimes": REGIMES, "default_regime": DEFAULT_REGIME,
        "models": {k: {"label": a, "description": b} for k, (a, b) in MODELS.items()},
        "verification": "Engine mathematics and implementation independently checked by ChatGPT (D-006). Simulation "
                        "intervals, generated findings and API safeguards: source review, synthetic and security "
                        "tests by ChatGPT, approved for local release (D-018). Real-data figures reproduced by "
                        "Claude only.",
    }


# ---------------------------------------------------------------- observed evidence
@lru_cache(maxsize=16)
def _intelligence(key):
    ms = mi.model_set(panel(), None if key is None else dict(key))
    return {"var": mi.var_scorecard(ms.var99), "es": mi.es_scorecard(ms.es),
            "vol_state": mi.reliability(ms.var99, ms.states, by="vol_state"),
            "corr_state": mi.reliability(ms.var99, ms.states, by="corr_state"),
            "anatomy": mi.breach_anatomy(ms.var99), "days": len(ms.var99)}


def _records(frame):
    out = frame.reset_index() if frame.index.name else frame
    return json.loads(out.to_json(orient="records", double_precision=10))


def evidence(weights):
    intel = _intelligence(_key(weights))
    rel = {d: _records(intel[d]) for d in ("vol_state", "corr_state")}
    var = intel["var"].copy()
    var.index.name = "model"
    es = intel["es"].copy()
    es.index.name = "model"
    return {"kind": "observed", "period": ["1987-01-02", DATA_END], "days": intel["days"],
            "var99": _records(var), "es975": _records(es), "reliability": rel,
            "anatomy": {k: int(v) for k, v in intel["anatomy"].items()}}


@lru_cache(maxsize=1)
def hypotheses():
    if SYNTHETIC:
        return {"kind": "observed", "available": False,
                "reason": "The pre-registered hypotheses concern the real-data portfolios, so they are not "
                          "evaluated on synthetic data.", "block20": [], "block60": []}
    out = {"available": True}
    for name, file in (("block20", "hypotheses.csv"), ("block60", "hypotheses_block60_sensitivity.csv")):
        out[name] = json.loads(pd.read_csv(EVIDENCE / file).to_json(orient="records", double_precision=10))
    return {"kind": "observed", "source": "evidence/phase1b_development_r1 (committed, pre-specified H1-H3)",
            **out}


@lru_cache(maxsize=16)
def diversification(key):
    weights = None if key is None else dict(key)
    rd = an.rolling_dependence(panel(), weights, window=63, step=5)
    table, summary = an.risk_profile(panel(), weights)
    table = table.copy()
    table.index.name = "label"
    rows = _records(table)
    for r in rows:
        r["name"] = NAMES.get(r["label"], r["label"])
    series = [{"date": str(d.date()), **{c: (None if pd.isna(v) else float(v)) for c, v in row.items()}}
              for d, row in rd.iterrows()]
    return {"kind": "observed", "rolling_window_days": 63, "series": series, "contributions": rows,
            "summary": {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in summary.items()}}


# ---------------------------------------------------------------- hypothetical scenarios
@lru_cache(maxsize=32)
def _calibration(key, regime):
    window = mc.REGIMES[regime]
    start, end = (None, DATA_END) if window is None else window
    return mc.calibrate(panel(), None if key is None else dict(key), start=start, end=end)


def settings_key(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


def _average_correlation(cov, corr_stress=0.0):
    sd = np.sqrt(np.diag(cov))
    corr = cov / np.outer(sd, sd)
    n = len(sd)
    if n < 2:
        return None
    off = corr[~np.eye(n, dtype=bool)]
    return float(np.mean((1 - corr_stress) * off + corr_stress))


def _simulate(cal, generator, horizon, vol, corr, value):
    try:
        return mc.simulate(cal, mc.Settings(generator, horizon, PATHS, SEED, "daily", vol, corr), value)
    except ValueError as exc:      # unreachable stress, overflow, short window: refused, never approximated
        raise Refusal(str(exc), "stress") from exc


def _case_summary(sim, value):
    s = mc.summarize(sim)
    loss = -sim.horizon_return
    var_point, var_lo, var_hi, coverage = sampling.quantile_interval(loss, 0.99)
    over = int(np.sum(loss > 0.10))
    p_lo, p_hi = sampling.wilson_interval(over, len(loss))
    scale = lambda x: None if x is None else float(x * value)
    return {
        "var99": {"value": scale(var_point), "lower": scale(var_lo), "upper": scale(var_hi), "coverage": coverage,
                  "coverage_basis": "exact for continuous loss distributions; ties (possible under historical "
                                    "replay) make it approximate"},
        "es975": {"value": scale(s["es_97.5"]), "lower": scale(s["es_97.5"] - 1.96 * s["es_97.5_se"]),
                  "upper": scale(s["es_97.5"] + 1.96 * s["es_97.5_se"]), "method": "batch means, approximate"},
        "over10": {"count": over, "paths": len(loss), "probability": over / len(loss), "lower": p_lo, "upper": p_hi},
        "median_return": s["median_return"], "worst": float(loss.max() * value),
    }


def _histogram(base_pnl, stress_pnl):
    pooled = np.concatenate([base_pnl, stress_pnl])
    lo, hi = np.percentile(pooled, [0.05, 99.95])
    clipped = pooled[(pooled >= lo) & (pooled <= hi)]
    iqr = np.subtract(*np.percentile(clipped, [75, 25]))
    width = 2 * iqr / len(clipped) ** (1 / 3) if iqr > 0 else (hi - lo) / 40 or 1.0
    bins = int(np.clip(np.ceil((hi - lo) / width), 20, 120))
    edges = np.linspace(lo, hi, bins + 1)
    count = lambda x: np.histogram(x[(x >= lo) & (x <= hi)], edges)[0].tolist()
    beyond = lambda x: {"below": int(np.sum(x < lo)), "above": int(np.sum(x > hi))}
    return {"edges": edges.tolist(), "calibrated": count(base_pnl), "stressed": count(stress_pnl),
            "beyond": {"calibrated": beyond(base_pnl), "stressed": beyond(stress_pnl)},
            "rule": "Freedman-Diaconis width on the pooled sample, clipped to the 0.05th-99.95th percentiles"}


def tail_thresholds(horizon, points=160):
    """Loss thresholds (fractions of portfolio value) fixed by the horizon alone, before any simulation, so each
    pointwise Wilson interval is for a predetermined threshold (ChatGPT M6 review, correction 2)."""
    top = min(0.95, 0.03 + 0.12 * np.sqrt(horizon))
    return np.linspace(0.0, top, points + 1)[1:]


def _tail(base_loss, stress_loss, value, horizon):
    grid = tail_thresholds(horizon)
    out = {"loss": (grid * value).tolist(), "band": "pointwise 95% Wilson interval at predetermined thresholds (sampling only)",
           "unstable_below_count": 20}
    for name, loss in (("calibrated", base_loss), ("stressed", stress_loss)):
        p, lo, hi, counts = sampling.exceedance_band(loss, grid)
        out[name] = {"p": p.tolist(), "lower": lo.tolist(), "upper": hi.tolist(), "count": counts.tolist()}
    return out


def _checked_calibration(req):
    """Portfolio and calibration window, validated identically for every scenario endpoint."""
    key, name, weights = resolve(req["portfolio"], req.get("weights"))
    if req["regime"] not in REGIMES:
        raise Refusal(f"Unknown calibration window {req['regime']!r}.", "regime")
    try:
        return key, name, weights, _calibration(_key(weights), req["regime"])
    except ValueError as exc:
        raise Refusal(str(exc), "regime") from exc


def scenario(req):
    key, name, weights, cal = _checked_calibration(req)
    value, gen, h = req["value"], req["generator"], req["horizon"]
    base = _simulate(cal, gen, h, 1.0, 0.0, value)
    stress = _simulate(cal, gen, h, req["vol_multiplier"], req["corr_stress"], value)
    base_loss, stress_loss = -base.horizon_return, -stress.horizon_return
    ref = sampling.quantile_interval(base_loss, 0.99)[0]          # the calibrated 99% VaR, as a fraction
    k = int(np.sum(stress_loss > ref))
    return {   # empirical shares only: the threshold is itself estimated, so no Wilson interval (correction 2)
        "reference": {"loss": ref * value,
                      "calibrated": {"count": int(np.sum(base_loss > ref)), "paths": len(base_loss),
                                     "probability": float(np.mean(base_loss > ref))},
                      "stressed": {"count": k, "paths": len(stress_loss), "probability": k / len(stress_loss)}},
        "kind": "hypothetical", "settings_key": settings_key(req), "portfolio": {"key": key, "name": name},
        "allocation": allocation(weights), "value": value,
        "calibration": {"start": cal.start, "end": cal.end, "days": cal.days, "regime": req["regime"],
                        "regularized": cal.regularized, "notes": list(cal.notes)},
        "settings": {**req, "paths": PATHS, "seed": SEED},
        "average_correlation": {"calibrated": _average_correlation(cal.cov),
                                "stressed": _average_correlation(cal.cov, req["corr_stress"])},
        "nu": stress.nu,
        "cases": {"calibrated": _case_summary(base, value), "stressed": _case_summary(stress, value)},
        "histogram": _histogram(base.horizon_return * value, stress.horizon_return * value),
        "tail": _tail(base_loss, stress_loss, value, h),
        "uncertainty": "Intervals cover Monte Carlo sampling uncertainty only (10,000 paths). They exclude model "
                       "uncertainty (generator, window, stress) and real-world forecasting uncertainty.",
    }


def generator_strip(req):
    _, _, _, cal = _checked_calibration(req)
    rows = []
    for gen, label in GENERATORS.items():
        row = {"generator": gen, "label": label}
        for case, (k, lam) in (("calibrated", (1.0, 0.0)), ("stressed", (req["vol_multiplier"], req["corr_stress"]))):
            try:
                sim = _simulate(cal, gen, req["horizon"], k, lam, req["value"])
                row[case] = float(mc.var_es(-sim.horizon_return, 0.99)[0] * req["value"])
            except Refusal as exc:
                row[case] = None
                row.setdefault("refusals", []).append(str(exc))
        rows.append(row)
    return {"kind": "hypothetical", "settings_key": settings_key(req), "rows": rows}
