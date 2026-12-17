# Phase I-B technical specifications

**Status:**
- Proposed by Claude on 2026-12-15.
- **Approved with qualifications on 2026-12-15** (DECISIONS D-004 amendment, D-010 to D-013).
- Implemented in M5 on 2026-12-15 (DECISIONS D-015, which records the implementation choices). Joint review pending.

**Where the approved choices are recorded:** `protocol/protocol.json` (draft 0.2.0).

**Amendments:**
- §5 (portfolios) is superseded by D-004: Technology & Communications, Financials & Real Estate, and Metals & Industrials as an exploratory preset only.
- §7: Monte Carlo is a first-release capability (B7).
- §1: the attribution uses the positive-gain sign convention and hypotheses H1–H3 recorded in the protocol. Positive means the upgrade lowered quantile loss.

## 0. Refined research question

> **How much of the forecasting gain from adaptive risk models comes from updating volatilities, and how much from updating correlations? Does the split differ between a diversified and a concentrated industry portfolio?**

**Why this wording:**
- It is answerable with the existing walk-forward and scoring machinery.
- It is a *predictive* attribution, consistent with D-001.
- It does not claim that correlation changes *cause* exceptions.
- The commercial framing for a risk manager: "If I can afford one model upgrade, should it be faster volatility or dynamic correlation?"

## 1. Volatility × correlation factorial design (core)

All forecasts use the same 500 prior observations, zero mean, 99% confidence and z = Φ⁻¹(0.99).

**Notation:**
- Industry returns r_t.
- Weights w (fixed, daily rebalanced).
- Industry volatility vector σ_t.
- Correlation matrix R_t.
- Portfolio VaR_t = z·√(sᵀ R_t s), where s = w ∘ σ_t.

| | Correlation: equal-weight 500 days | Correlation: EWMA (λ = 0.94) |
|---|---|---|
| **Volatility: equal-weight 500 days** | V0C0 — **identical** to the existing rolling Gaussian | V0C1 — new |
| **Volatility: EWMA (λ = 0.94)** | V1C0 — new ("constant-correlation EWMA") | V1C1 — **identical** to the existing EWMA Gaussian |

### Definitions
- **Second-moment matrices.** M^eq_t = (1/500) Σ_j r_{t−1−j} r_{t−1−j}ᵀ. M^ewma_t uses the existing normalized, truncated weights λ^j / Σλ^k over j = 0…499.
- **Volatilities and correlations.** From a matrix M:
  - σ_i = √M_ii;
  - R = D⁻¹ M D⁻¹, with D = diag(σ).
  These are zero-mean correlations, consistent with the existing zero-mean variance.
- **The mixed cells.** Each takes σ from one matrix and R from the other.

### Identity tests (the regression anchors)
- V0C0 equals the rolling Gaussian, and V1C1 equals the EWMA Gaussian, to 1e-12.
- This holds because wᵀ M w equals the second moment of the portfolio loss.
- Per D-001, these are recognized equivalences, not new models.

### Attribution
Let QL be mean quantile loss, and compute the contrasts on identical dates:

| Contrast | Definition |
|---|---|
| Volatility effect V | ½[(QL_V0C0 − QL_V1C0) + (QL_V0C1 − QL_V1C1)] |
| Correlation effect C | ½[(QL_V0C0 − QL_V0C1) + (QL_V1C0 − QL_V1C1)] |
| Interaction I | QL_V1C0 + QL_V0C1 − QL_V0C0 − QL_V1C1 (positive means the two upgrades are complements) |
| Total gain T | QL_V0C0 − QL_V1C1 = V + C, exactly |

Positive values mean the upgrade lowered quantile loss. The hypotheses (H1–H3) are recorded in `protocol/protocol.json`.

Each contrast gets a paired circular block-bootstrap interval, reusing `uncertainty.py` with contrast weights.

### Breach-level attribution (descriptive)
Classify each V0C0 exception date by whether the other cells also breached:
- **removed by volatility updating:** V1C0 does not breach;
- **removed only by correlation updating:** V1C0 breaches, V1C1 does not;
- **not removed:** neither upgrade removes the breach.

Report the counts by period. This answers the README's question at breach level without causal language.

### Cost and complexity
- About 8,570 days × one 500×49 by 49×500 product each, roughly 10¹⁰ flops. That takes seconds to tens of seconds in NumPy.
- No matrix inversion is needed.
- A positive semi-definite matrix is guaranteed for the pure cells. The mixed cells are PSD because R is a valid correlation matrix.

**Decision B1.** Approve the 2×2 design, including V0C1, which is needed for a balanced attribution.

## 2. Filtered historical simulation (FHS)

Portfolio level, following Barone-Adesi, Giannopoulos & Vosper (1999) and Hull & White (1998).

1. **Volatility.** σ_t = the existing EWMA portfolio volatility, ex ante from losses up to t−1.
2. **Standardized residuals.** u_s = L_s / σ_s for the 500 days s ∈ {t−500, …, t−1}. Each σ_s is itself ex ante, using data before s.
3. **Forecasts.**
   - VaR_t = σ_t · u_(k), where u_(k) is the k-th smallest residual and k = ⌈501 · 0.99⌉ = 496, the same rank rule as historical simulation.
   - ES (see §3) = σ_t · the tail mean of u.

### Feasibility issue: warm-up
- Step 2 needs 500 residuals, each with its own 500-day σ history. That is 1,000 observations before the first target.
- Data start 1984-01-03. With the truncated EWMA, the first FHS forecast would fall around late 1987, so the 1987 development start is **not** reachable.

**Options (Decision B2):**
- **(a) Recursive EWMA for σ_s.** σ²_s = λσ²_{s−1} + (1−λ)L²_{s−1}, initialized with the 250-day sample second moment from 1984. That needs 250 + 500 = 750 of the 758 available days, so it is feasible but tight. The forecast differs from the truncated EWMA by a negligible amount (λ^250 ≈ 2e-7), and the difference can be documented.
- **(b) Shorter residual window.** For example, 250 residuals, which weakens the 99% tail: only about 2.5 tail points.
- **(c) Start all model comparisons in 1988.** This breaks comparability with the Phase 0 evidence.

I recommend (a).

An industry-level, multivariate FHS is deferred: it adds complexity without serving the central question.

## 3. Expected Shortfall

| Item | Proposal |
|---|---|
| Levels | Keep the **99% VaR** evaluation unchanged: coverage, backtests, traffic light. Add a separate **97.5% VaR/ES** evaluation, the level in the Basel FRTB standard. Report them in separate tables and never mix them. |
| Gaussian ES | ES = σ · φ(z_α)/(1−α), with z_α = Φ⁻¹(α) and zero mean |
| Historical ES | Over the 500-loss window, the mean of the worst 500·(1−α) = 12.5 losses: the worst 12 at full weight plus the 13th at weight 0.5. **Decision B3:** this fractional convention, or the alternative of the mean of losses ≥ the VaR order statistic. |
| FHS ES | σ_t × the same tail average applied to the standardized residuals |
| EWMA ES | Gaussian ES with the EWMA σ |
| Joint scoring | The FZ0 loss of Patton, Ziegel & Chen (2019), a strictly consistent scoring function for the (VaR, ES) pair. Compute the mean, with paired block-bootstrap intervals as for the quantile loss. With returns y = −L, v = −VaR and e = −ES < 0: FZ0 = −(1/(α′e))·1{y ≤ v}(v − y) + v/e + ln(−e) − 1, where α′ = 1 − α. ChatGPT should verify the sign conventions before implementation. |
| ES validation | McNeil & Frey (2000) exceedance-residual test: on VaR exception days, ξ_t = (L_t − ES_t)/σ_t should have mean zero. Use a one-sided bootstrap. Report the Acerbi & Székely (2014) Z2 statistic descriptively only, unless we agree on how to simulate its null distribution (Decision B4). |
| Sample size | At 97.5% over 8,570 days, about 214 exceptions are expected; at 99%, about 86. In the four-year holdout, about 25 versus 10. ES validation will be weak in the holdout, and the protocol should say so before scoring. |

**Labelling requirement:** none of this constitutes FRTB compliance, which involves liquidity horizons, stressed calibration and desk-level P&L attribution. All labels must say so.

## 4. Breach-conditioned diversification

- **(a) Factorial breach classification.** As in §1.
- **(b) One-day realized co-movement proxy.**
  - Standardized returns: u_i,t = r_i,t / σ_i,t, using ex-ante EWMA σ.
  - Proxy: c_t = ((Σu_i)² − Σu_i²) / (N(N−1)). This is the cross-sectional mean of the pairwise products u_i·u_j, whose expectation equals the average correlation when the volatility forecasts are right.
  - Compare the mean of c_t on exception days with its mean on non-exception days and with the model's forecast average correlation. Use a block bootstrap.
  - It is noisy for any single day, so it is useful only in aggregate.
- **(c) Event windows.** Realized diversification ratio over [t−10, t+10] around exception clusters, compared with the forecast diversification ratio at t.

All three are descriptive. **Decision B5:** which to include. I recommend (a) and (b), and deferring (c).

## 5. Concentrated benchmark portfolio (proposal for Alejandro's approval)

**"Metals and industrial manufacturing value chain":**

| Industry (French 49 label) | Weight | Role in the chain |
|---|---:|---|
| Mines — non-metallic and industrial metal mining | 10% | Raw-material input |
| Steel — steel works | 20% | Primary metal processing |
| FabPr — fabricated products | 20% | Metal fabrication: the closest analogue to Alejandro's MWL Engineering experience |
| Mach — machinery | 20% | Capital equipment built from fabricated metal |
| ElcEq — electrical equipment | 10% | Capital equipment |
| Autos — automobiles and trucks | 10% | Cyclical end demand for metals |
| Cnstr — construction | 10% | Cyclical end demand for metals |

**How the weights were chosen:**
- Round numbers, weighted toward the processing and fabrication core.
- The composition follows the economic value chain only. No returns, volatilities or correlations of these industries were inspected.
- **Disclosure:** Claude has general background knowledge that these industries are cyclical. That knowledge is unavoidable and was not used to tune the weights.
- A defensible alternative is equal 1/7 weights. FabPr is a small industry by firm count, so it may carry more idiosyncratic noise; that is a fact about how the portfolio is constructed, not about its performance.

**Decision B6** (Alejandro): approve these weights, choose the equal-weight variant, or substitute. Then record the rationale in your own words in DECISIONS.md.

## 6. Interfaces the dashboard will consume (no frontend yet)

Pure functions returning tidy DataFrames, so a Streamlit front end, an API or a notebook can call them interchangeably.
- `build_losses(panel, weights) -> Series` — exists.
- `forecast(panel, weights, models, protocol) -> DataFrame[date, loss, model…]` — generalizes `forecasts()` to industry-level models.
- `evaluate(frame, confidence, authorization=None) -> {scores, backtests, intervals, traffic_light}` — combines the existing functions.
- `attribution(frames) -> {contrasts, breach_classes}` — §1.
- `replay(panel, weights, episode) -> {diversification, drawdown, forecasts}` — extends `run_study`.

**Source-data boundaries:**
- The local research mode downloads the source data on the user's machine.
- A hosted demo serves only aggregate results computed in advance (licensing, METHODS.md).
- Every output carries the protocol hash and its status.

## 7. Monte Carlo scenario simulation (feasibility note)

- **Where it adds nothing:** for a one-day linear portfolio under a Gaussian model, Monte Carlo only adds sampling error.
- **Where it adds value:** multi-day horizons, for example 10-day losses, where compounding and volatility clustering matter. The method would be a block bootstrap of whole cross-sections of industry returns, or FHS paths, validated against observed multi-day losses.
- **Recommendation:** a Phase II candidate. Scope it only after Phase I-B (Decision B7).

## 8. Decisions requiring approval

| ID | Decision | Recommendation |
|---|---|---|
| B1 | Adopt the 2×2 volatility × correlation design | Yes |
| B2 | FHS warm-up option | (a) recursive EWMA, initialized on 250 days |
| B3 | Historical ES tail convention | Fractional 12.5-observation average |
| B4 | ES validation: McNeil–Frey bootstrap as primary; Z2 descriptive | Yes |
| B5 | Breach-conditioned analyses | (a) and (b) |
| B6 | Concentrated portfolio weights | Alejandro |
| B7 | Monte Carlo | Defer to Phase II |
| B8 | Final model set for the holdout | Existing three, plus V1C0, V0C1, FHS; plus ES at 97.5% for Gaussian, EWMA, historical and FHS |

**Estimated effort once approved:**
- About two to three Claude sessions for §1–§4 with tests.
- About two hours of Alejandro's time, for decisions and learning checkpoints.

**Risk to the timeline:** the ES scoring and validation (§3) is the largest item. If time runs short, keep the FZ0 scoring and the McNeil–Frey test, and drop Z2.
