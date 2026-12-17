"""Methodology page: data identity, protocol status, model definitions and limitations."""
import streamlit as st

import state
import theme
from blackswan.presets import PROTOCOL_PATH
from blackswan.protocol import canonical_hash, load_protocol


def render():
    protocol = load_protocol(PROTOCOL_PATH)
    _, audit = state.panel()
    theme.header("Methodology", "What is computed, from what, and what it cannot tell you", "")
    theme.cards([
        ("Data", "French 49 Industry", "December 2024 archive, value-weighted, daily"),
        ("Archive SHA-256", audit["sha256"][:12] + "…", "Verified on every load"),
        ("Protocol", protocol["protocol_version"], f"Status: {protocol['status']}"),
        ("Protocol hash", canonical_hash(protocol)[:12] + "…", "Recorded with every research run"),
    ])
    st.markdown("""
#### Forecasts
Every model forecasts tomorrow's 99% one-day loss using only the previous 500 trading days. The mean is assumed to be zero.

| Model | Definition |
|---|---|
| **Rolling Gaussian** | 2.326 × the root mean square of the past 500 losses |
| **Historical simulation** | The 496th smallest of the past 500 losses |
| **EWMA Gaussian** | 2.326 × an exponentially weighted volatility, with decay 0.94 so that recent days count more |

A **breach** is a realized loss strictly above the forecast. **Quantile loss** is the pinball score at 99%; lower is better.

#### Portfolios
Allocations are long-only and rebalance daily to their target weights. Fees, taxes and market impact are ignored.

- **Industry definitions.** Each industry follows French's SIC-code definitions. Value weighting *within* an industry means a few large firms can dominate it, and the membership changes over time.

#### Data boundaries
- **Development period.** The app shows 1987–2020 forecasts, with 1984–1986 used for warm-up.
- **Reserved period.** 2021–2024 is reserved for one locked out-of-sample evaluation after the protocol is frozen. Until then the app does not score, display or use it. The source file is read and checked as a whole, then cut at 31 Dec 2020 before any calculation.
- **Licensing.** Data come from the user's own download of the provider file and are never redistributed.

#### Limitations
- **Historical reconstruction.** Results reconstruct a hypothetical portfolio from a later data vintage. They do not record what was knowable or tradable at the time.
- **Correlation and causation.** Correlation measures co-movement. It does not establish causation, contagion or systemic risk.
- **Formal tests.** The backtests are asymptotic and are pending independent review (D-006). The traffic light is a diagnostic, not a regulatory assessment.
""")
