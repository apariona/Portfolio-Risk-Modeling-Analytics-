"""Synthetic demonstration market (DECISIONS D-019, RELEASE_PLAN Stage 2).

A fixed-seed panel of 49 synthetic sectors with daily simple returns on a business-day calendar from 1984-01-02 to
2020-12-31, so the unchanged engine runs on it end to end. It is illustrative, NOT market history.

Independence from real data: every parameter below is set by hand. Nothing is fitted to, estimated from, or read
from the French archive, `data/`, or `evidence/`; this module imports only NumPy and pandas.

Names (DECISIONS D-021): each sector carries a familiar industry category so the demonstration is easy to read.
The names are display labels only. They are assigned to the seven statistically identical groups after the fact,
change no number, and imply nothing about how such industries behave in real markets. None reproduces a name
from the real-data industry list.

Generating model (all daily):
- regime: two-state Markov chain, calm or turbulent;
- market factor: GARCH(1,1) volatility with Student-t shocks, amplified in turbulent regimes;
- seven group factors (seven sectors each);
- sector returns: drift + beta * market + group + idiosyncratic Student-t noise. In turbulent regimes market
  loadings rise and idiosyncratic noise falls, so correlations spike when volatility does.
"""
from functools import lru_cache

import numpy as np
import pandas as pd

PARAMS = {
    "seed": 20261216,
    "start": "1984-01-02",
    "end": "2020-12-31",
    "sectors": 49,
    "groups": 7,
    "p_calm_to_turbulent": 0.004,       # mean calm spell about 250 days
    "p_turbulent_to_calm": 0.02,        # mean turbulent spell about 50 days
    "garch_alpha": 0.07,
    "garch_beta": 0.91,
    "market_vol": 0.009,                # long-run daily volatility of the market factor
    "turbulent_shock_scale": 1.8,
    "group_vol": 0.005,
    "turbulent_group_scale": 1.3,
    "beta_range": (0.7, 1.3),
    "idio_vol_range": (0.008, 0.016),
    "turbulent_beta_scale": 1.25,
    "turbulent_idio_scale": 0.9,
    "shock_df": 5,
    "idio_df": 4,
    "drift": 0.0003,
}

LABELS = [f"S{i:02d}" for i in range(1, PARAMS["sectors"] + 1)]
SECTORS = {   # seven groups of seven, in label order (S01-S07 is the first group, and so on)
    "Technology": ["Semiconductors", "Cloud Software", "IT Services", "Consumer Electronics", "Networking Gear",
                   "Data Storage", "Internet Platforms"],
    "Finance": ["Commercial Banks", "Investment Banks", "Life Insurers", "Asset Managers", "Payments",
                "Consumer Lending", "REITs"],
    "Energy & Materials": ["Oil Producers", "Gas Pipelines", "Refiners", "Copper Miners", "Fertilizers",
                           "Industrial Gases", "Timber"],
    "Industrials": ["Railroads", "Airlines", "Trucking", "Aerospace", "Heavy Equipment", "Engineering Firms",
                    "Logistics"],
    "Consumer": ["Restaurants", "Grocery Stores", "Department Stores", "Home Furnishings", "Hotels & Cruises",
                 "Footwear", "Beverages"],
    "Health": ["Biotech", "Hospitals", "Drug Makers", "Medical Devices", "Health Insurers", "Diagnostic Labs",
               "Pharmacies"],
    "Power & Telecom": ["Electric Power", "Water Supply", "Gas Distribution", "Renewable Power", "Wireless Carriers",
                        "Cable Networks", "Telecom Towers"],
}
GROUP_NAMES = list(SECTORS)
NAMES = dict(zip(LABELS, [n for names in SECTORS.values() for n in names]))
GROUP_OF = {label: GROUP_NAMES[i // 7] for i, label in enumerate(LABELS)}


def _t(rng, df, size):
    """Student-t draws scaled to unit variance."""
    return rng.standard_t(df, size) * np.sqrt((df - 2) / df)


@lru_cache(maxsize=1)
def panel():
    p = PARAMS
    rng = np.random.default_rng(p["seed"])
    dates = pd.bdate_range(p["start"], p["end"])
    n, k = len(dates), p["sectors"]
    turbulent = np.zeros(n, dtype=bool)
    for t in range(1, n):
        u = rng.random()
        turbulent[t] = (u >= p["p_turbulent_to_calm"]) if turbulent[t - 1] else (u < p["p_calm_to_turbulent"])
    a, b, v = p["garch_alpha"], p["garch_beta"], p["market_vol"] ** 2
    omega = (1 - a - b) * v
    shocks = _t(rng, p["shock_df"], n)
    market = np.empty(n)
    var = v
    for t in range(n):
        base = np.sqrt(var) * shocks[t]            # the GARCH recursion sees unscaled shocks (stationary: a + b < 1)
        market[t] = base * (p["turbulent_shock_scale"] if turbulent[t] else 1.0)
        var = omega + a * base ** 2 + b * var
    group_scale = np.where(turbulent, p["turbulent_group_scale"], 1.0)[:, None]
    groups = _t(rng, p["shock_df"], (n, p["groups"])) * p["group_vol"] * group_scale
    order = rng.permutation(k)
    beta = np.linspace(*p["beta_range"], k)[order]
    idio_vol = np.linspace(*p["idio_vol_range"], k)[rng.permutation(k)]
    beta_t = np.where(turbulent, p["turbulent_beta_scale"], 1.0)[:, None] * beta
    idio_t = np.where(turbulent, p["turbulent_idio_scale"], 1.0)[:, None] * idio_vol
    idio = _t(rng, p["idio_df"], (n, k)) * idio_t
    returns = p["drift"] + beta_t * market[:, None] + groups[:, np.arange(k) // 7] + idio
    returns = np.clip(returns, -0.9, None)
    return pd.DataFrame(returns, index=dates, columns=LABELS)


def presets():
    """Synthetic portfolios (no relation to the protocol's real-data portfolios)."""
    from .presets import Preset
    tech = {s: 1 / 7 for s in LABELS[:7]}
    pair = {s: 1 / 14 for s in LABELS[7:21]}
    return {
        "syn_broad": Preset("syn_broad", "Synthetic broad market", None, "benchmark",
                            "Equal weight across all 49 synthetic sectors."),
        "syn_tech": Preset("syn_tech", "Synthetic technology sector", tech, "primary",
                           "Equal weight across the seven synthetic technology industries."),
        "syn_fin_energy": Preset("syn_fin_energy", "Synthetic finance + energy", pair, "secondary",
                                 "Equal weight across the fourteen synthetic finance and energy & materials industries."),
    }
