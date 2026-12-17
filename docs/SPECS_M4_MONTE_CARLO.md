# M4 specification: Monte Carlo scenario engine

**Status:** M4-1 to M4-6 approved on 2026-12-15 with nine technical qualifications; implemented. The binding resolutions are in DECISIONS D-014, which supersedes this document where they differ: log-return construction, drift centering, bootstrap stress map, and the memory estimate in §2.

**Approved scope it builds on:** B7 and B8 (D-011):
- three generators, horizons of 1–63 days, daily rebalancing, validation on development data;
- excluded from the holdout evaluation.

## 1. Product purpose

The page answers a portfolio owner's questions:
- *"Over the next N trading days, how bad could it get, how likely is that, and how much does the answer depend on what I assume about markets?"*
- *"Which assumption matters most: fat tails, a volatility shock, or diversification breaking down?"*

## 2. Simulation methodology

**Notation:**
- r_t: the vector of 49 daily simple returns.
- w: the target weights.
- H: the horizon in days.
- N: the number of paths. Default 10,000, maximum 50,000.

**Calibration window.** Chosen by the user from:
- the last 500 days to an "as of" date (no later than 31 Dec 2020);
- a calm or stress regime, either a named episode or a custom window;
- the full development period.

**Mean.** Zero by default. Users can enter an *assumed* annual return, which is labelled as an assumption and never estimated.

| Generator | Construction | What it captures |
|---|---|---|
| **Gaussian** | r_t ~ N(μ, Σ), where Σ is the sample covariance of the calibration window | Baseline textbook assumption |
| **Student-t (fat tails)** | r_t = μ + √W · A z_t, with z_t ~ N(0, I), A Aᵀ = Σ, and W = (ν − 2)/χ²_ν, so that Cov(r_t) = Σ for ν > 2. ν is estimated by maximum likelihood from the Mahalanobis distances of the calibration returns (bounded search over 2.1–100). If ν reaches 100, the result is reported as "indistinguishable from Gaussian". | Fat tails, and joint crashes because W is shared across industries |
| **Historical block bootstrap** | Circular blocks of 10 consecutive whole cross-sectional days, drawn from the calibration window (block length shown in the app) | Real tails, real cross-industry dependence, short-run volatility clustering, with no distributional assumption |

**Portfolio path.**
- Daily rebalanced: V_t = V_{t−1}(1 + wᵀ r_t).
- Optional buy-and-hold: positions drift, with V_t = Σ_i V_{i,t}.
- An industry return below −100% can be generated only under the Student-t; it is truncated at −100%, and the number of truncations is reported.

**Stress overlays.** These are hypothetical, labelled "stress test" and never presented as forecasts.
- **Volatility multiplier k:** Σ → k² Σ (for the bootstrap, returns are scaled by k).
- **Correlation stress λ ∈ [0, 1]:** R → (1 − λ) R + λ·11ᵀ, keeping volatilities fixed. The result is a convex combination of positive semi-definite matrices, so it stays valid. At λ = 1, diversification is gone (diversification ratio = 1).
- Together, the two overlays are the product version of the research question: **volatility shock versus correlation shock**.

**A technical point we should state openly.** For a fixed-weight, daily-rebalanced portfolio, the portfolio-level distribution depends only on wᵀr_t:
- Gaussian: exactly N(wᵀμ, wᵀΣw).
- Student-t: a scaled univariate t.
- Bootstrap: resampled historical portfolio returns.

The full multivariate simulation is still required for:
- the correlation-stress overlay;
- buy-and-hold drift;
- the tail anatomy below.

The univariate identities become regression tests rather than shortcuts.

**Memory.** Paths are simulated day by day, keeping only an N × 49 state; a full N × H × 49 array would need about 250 MB.

## 3. User-facing functionality and visualizations

1. **Controls in one row:**
   - generator, or "compare all";
   - horizon (1–63 days);
   - calibration regime;
   - volatility multiplier;
   - correlation stress;
   - loss threshold for probability questions;
   - number of paths;
   - seed, with a "re-run" button.
2. **Headline tiles:**
   - VaR at 95% and 99%;
   - Expected Shortfall at 97.5%;
   - P(loss > threshold);
   - median outcome;
   - each with its Monte Carlo standard error, as a precision badge.
3. **Fan chart:** 1/5/25/50/75/95/99 percentile bands of portfolio value over the horizon, with about 100 faint sample paths.
4. **Outcome distribution:** a histogram of H-day returns with VaR and ES markers.
5. **Tail comparison:** the exceedance curve P(loss > x) on a log scale for all three generators on one axis. This makes fat tails visible at a glance.
6. **Stress decomposition:** baseline versus volatility shock only, correlation shock only, and both together, on ES at 97.5%. This is a 2×2 of tiles mirroring the research design.
7. **Tail anatomy:** in the worst 1% of paths, each industry's average contribution to the loss, showing where the damage comes from.
8. **Validation panel (development period):** for each generator, a 10-day VaR backtest at 95% and 99%.
   - Recalibrate on the previous 500 days at each of about 857 non-overlapping 10-day windows from 1987 to 2020.
   - Show realized breaches against expected, the Kupiec test with warnings, and a timeline.
   - The panel is labelled "development-period validation, not out-of-sample evidence".
9. **One-day cross-check:** the Gaussian Monte Carlo VaR beside the closed-form z·√(wᵀΣw). The gap is pure sampling error, which makes the method's honesty visible.

## 4. Validation tests (the conditions in D-011)
- **Student-t:**
  - the sample covariance of large simulations is within tolerance of Σ;
  - maximum likelihood recovers a known ν from synthetic data;
  - the ν bounds and the near-Gaussian case are handled.
- **Bootstrap:** blocks are contiguous whole rows, wrapping only within the calibration window; draws never come from after 2020; a fixed seed makes results reproducible.
- **Compounding:** deterministic return sequences give the exact product, under daily rebalancing and under buy-and-hold, checked against hand examples.
- **Identities:**
  - the variance of the Gaussian portfolio return equals wᵀΣw;
  - correlation stress at λ = 0 leaves the matrix unchanged;
  - at λ = 1 the diversification ratio is 1;
  - the stressed matrix stays positive semi-definite.
- **Estimators:** VaR and ES computed from samples follow the research conventions (losses are positive; ES is the mean of losses at or beyond VaR). Standard errors are checked by repeated simulation.
- **Holdout:** calibration windows and "as of" dates are capped at 31 Dec 2020 and tested like the rest of the analytics layer.

## 5. Decisions requested
| # | Decision | Recommendation |
|---|---|---|
| M4-1 | Add the volatility and correlation stress overlays | Yes. They are the strongest product feature and tie to the research theme. |
| M4-2 | Offer buy-and-hold alongside daily rebalancing | Yes, labelled. It is cheap and relevant to users. |
| M4-3 | Mean assumption | Zero by default, with an optional user-entered annual return. Never estimated from data. |
| M4-4 | Horizon cap | 63 days, as approved. Longer horizons are a flagship item, because validation weakens. |
| M4-5 | Volatility-adjusted ("filtered") bootstrap that starts from current volatility | Defer to M5 and reuse the FHS work there |
| M4-6 | Bootstrap block length | 10 days fixed for M4. A user-adjustable length is a flagship item. |

## 6. Effort
- **AI work:** about 2 Claude sessions. One builds the engine, validation backtests and tests; one builds the page, visuals and documentation.
- **Alejandro:** about 1.5 hours to review and work through a learning checkpoint on fat tails, bootstrapping and why Monte Carlo is checked against the closed form.
- **Uncertainties:**
  - interactive speed at 50,000 paths with the multivariate overlays (target: under 2 seconds at 10,000 paths);
  - the validation may show poor 10-day calibration. That would be a finding to present, not something to hide.
