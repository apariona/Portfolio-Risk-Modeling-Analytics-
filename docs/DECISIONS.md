# Decision record

Each entry records the decision, who made it, the rationale and its status. Status values:
- **proposed** — put forward; not yet decided.
- **approved** — decided by Alejandro, the final authority on scope, spending and publication.
- **implemented** — built in the repository.
- **verified** — checked by a collaborator other than its author, or by an automated test.

Do not change an entry silently. Add a dated amendment.

## Phase 0 (recorded retrospectively from LOG.md and CHARTER.md; work with ChatGPT)

| ID | Decision | Rationale | Status |
|---|---|---|---|
| D-P0-1 | Pinned December 2024 French 49-industry archive, value-weighted section; SHA-256 checked | Stable vintage for exact reproduction; free source with clear terms | implemented |
| D-P0-2 | Development period 1987–2020, 500-day window, 99%, λ = 0.94; 2021–2024 reserved | Conventional settings fixed before comparison; untouched out-of-sample period | implemented |
| D-P0-3 | Three models: rolling Gaussian, historical simulation, EWMA Gaussian | They separate distributional shape from the speed of volatility updating | implemented |
| D-P0-4 | Raw data never committed or redistributed; only aggregate outputs | French data library terms | implemented |

## Phase I-A — 2026-12-15

**Sources:**
- Claude's independent review: [reviews/2026-12-15-claude-independent-review.md](reviews/2026-12-15-claude-independent-review.md).
- The joint response from Alejandro and ChatGPT, approved by Alejandro.

### D-001 — Central research question
**Status:** approved with qualifications. Implemented in M5 (D-015, 2026-12-15); joint review pending.

**Decision:** investigate how much better volatility estimation and dynamic correlation modelling make portfolio risk forecasts, and whether this differs between diversified and concentrated portfolios.

**Constraints:**
- Distinguish predictive improvement from descriptive attribution and from causal inference.
- A full EWMA covariance forecast is mathematically identical to the portfolio-level EWMA for fixed weights. Its value is decomposition, not novelty.

**Claude's proposed wording:** "How much of the forecasting gain from adaptive risk models comes from updating volatilities, and how much from updating correlations?" Specified as a 2×2 factorial design in [SPECS_PHASE1B.md](SPECS_PHASE1B.md) §0–§1.

### D-002 — FHS and Expected Shortfall
**Status:** approved in principle. Implemented in M5 (D-015, 2026-12-15); joint review pending.

**Decision:** include FHS and ES in the final protocol before the holdout is scored.

**Conditions:**
- Specify the method before implementing it.
- Keep 99% VaR and 97.5% VaR/ES evaluations separate.
- Use joint VaR/ES scoring.
- Make no regulatory-compliance claims.
- Raise scope risk early.

**Note:** models added after the holdout has been used can be validated only on a new, untouched period.

### D-003 — Dashboard timing
**Status:** approved.

**Decision:** delay the frontend until Phase I-A and I-B are settled. The dashboard is a central deliverable. Interfaces are designed now (SPECS_PHASE1B §6); no frontend is built yet.

### D-004 — Second portfolio
**Status:** superseded by the D-004 amendment below (Option B, approved).

**Decision:** a concentrated metals and industrial-manufacturing portfolio, with exact weights proposed in SPECS_PHASE1B §5. It is chosen without inspecting performance, and it must not be evaluated before approval.

### D-005 — Correlation claims
**Status:** implemented (documentation).

**Decision:** correct the interpretation now.
- Crisis windows show that realized diversification deteriorated.
- They do not establish a structural breakdown in dependence, and they do not describe diversification on breach days.
- Numerical evidence is preserved unchanged.
- The Forbes–Rigobon diagnostic is treated as indicative only.

### D-006 — Independent verification of new diagnostics
**Status:** review completed by ChatGPT on 2026-12-16 ([review](reviews/2026-12-16-chatgpt-m4-m5-review.md)). The r1 corrections were independently checked and accepted the same day ([r1 check](reviews/2026-12-16-chatgpt-r1-check.md)). M4 and M5 are closed by Alejandro. See the addendum below for the verification labels.

**Decision:** ChatGPT independently reviews the Kupiec, Christoffersen and Forbes–Rigobon diagnostics using [reviews/phase1a_diagnostics.md](reviews/phase1a_diagnostics.md). The diagnostics remain labelled "independently unreviewed" until then.

**Addendum (2026-12-16, approved by Alejandro).** Verification is now labelled in two separate parts, because the review package excluded the licensed data:
- *Independently verified by ChatGPT:* the mathematics, the implementation (synthetic-data reconstructions), and the arithmetic of the committed aggregates. This covers the Phase I-A backtests, M4 and M5.
- *Reproduced on real data by Claude only:* every real-data figure (forecast series, breach sequences, bootstrap intervals, Monte Carlo runs). No one else has reproduced them yet.

Forbes–Rigobon: the arithmetic is verified, but the interpretation was overstated. A correction note is in the review record, and the README, METHODS and Crisis Replay page are reworded.

### D-007 — Holdout protection
**Status:** implemented and tested (automated tests).

**Decision:** a versioned protocol in `protocol/protocol.json` and an application-level lock in `blackswan/holdout.py`.

**How the lock works:**
- Scoring and backtest functions refuse dates on or after 2021-01-01 unless they are given a `HoldoutAuthorization`.
- `authorize()` issues one only when the protocol status is `frozen`, its canonical SHA-256 matches the committed `protocol/FROZEN_SHA256`, and the operator re-types that hash.
- The holdout start date is a code constant, so editing the protocol cannot move it.

**Limits:** this prevents accidents. It is not a security boundary.

**Freezing procedure (future, requires Alejandro's approval):**
1. Finalize the models, portfolios and scoring rules in the protocol.
2. Set `status` to `frozen`.
3. Run `py -3.12 -m blackswan.protocol`.
4. Write the printed hash to `protocol/FROZEN_SHA256`.
5. Commit both files together.
6. Record the hash here.

### D-008 — Formal backtests
**Status:** implemented and tested against hand calculations. Real-data figures await ChatGPT's review.

**Decision:** add Kupiec, Christoffersen independence and conditional coverage, and a rolling 250-day Basel-style traffic light (99% only). Each result carries warnings for edge cases and weak inference. No new dependency: the chi-square tails use closed forms.

**Design choice:** conditional coverage is a χ²(2) likelihood ratio on the n − 1 transitions, so that LR_cc = LR_uc + LR_ind holds exactly on the same sample.

## Product realignment and Phase I-B — 2026-12-15 (approved by Alejandro, with ChatGPT)

### D-010 — Product-first direction
**Status:** approved.

**Decision:** Black Swan is a financial-technology product supported by rigorous research. Effort is directed roughly as follows:
- 25% research;
- 35% simulation engine;
- 30% interface;
- 10% documentation and deployment.

A functional visual prototype comes before the remaining research. Formal sensitivity analyses become flagship extensions, not prerequisites. The pre-registered hypotheses are kept, and their outcomes are reported regardless of direction. Claude has autonomy over routine engineering; methodological, scope, security and holdout matters are escalated.

### D-004 amendment — Portfolios resolved (Option B)
**Status:** approved.

| Portfolio | Role | Weights |
|---|---|---|
| Equal-weight 49-industry benchmark | Benchmark | 1/49 each |
| **Technology & Communications** | Primary concentrated case | Softw, Hardw, Chips, Telcm at 25% each |
| **Financials & Real Estate** | Pre-registered secondary robustness case | Banks, Insur, RlEst, Fin at 25% each |
| Metals & Industrials | Exploratory dashboard preset only | As proposed |

The names follow French's definitions in `Siccodes49.txt` (checked 2026-12-15). The classification, composition-drift and holdout-knowledge disclosures are recorded in the protocol.

### D-011 — Phase I-B methodological defaults B1–B8
**Status:** approved. Implemented in M5 (D-015, 2026-12-15); joint review pending. Specifications are in [SPECS_PHASE1B.md](SPECS_PHASE1B.md).

| ID | Decision |
|---|---|
| B1 | 2×2 volatility × correlation design. Report V, C, I and T with intervals; hypotheses H1–H3 as recorded in the protocol. |
| B2 | FHS uses a recursive EWMA initialized on 250 days. |
| B3 | Historical ES uses a fractional 12.5-observation tail. |
| B4 | FZ0 scoring and the McNeil–Frey test. Acerbi–Székely Z2 and the sensitivity analyses become flagship work. |
| B5 | Breach classification by factorial cell only. |
| B7 | Monte Carlo is a first-release capability: multivariate normal, multivariate Student-t and block-bootstrap generators; horizons of 1–63 days; daily rebalancing with compounding; validated on development data. |
| B8 | The holdout covers one-day models and 97.5% ES. Monte Carlo is excluded because of low power. |

**Validation conditions (approved qualifications):** tests must confirm:
- the Student-t parameterization and covariance scaling;
- degrees-of-freedom estimation;
- the block-bootstrap construction;
- multi-day compounding;
- the ES and FZ0 sign conventions;
- FHS initialization.

### D-012 — Application stack and deployment (B9, B10)
**Status:** approved.

**Decision:** Streamlit and Plotly, with a distinctive custom visual identity to be refined jointly after the prototype exists. This adds two dependencies, justified because the interactive application is the central deliverable.

**Development is local-first.** A hosted demo using only precomputed aggregates or synthetic data waits until the data-licensing terms have been verified, including permission to publish derived statistics.

**Module name:** "Industry Dependence & Diversification". Not "systemic risk", and with no causal-contagion claims.

### D-013 — Freeze timing (B11) and Phase I-A commits
**Status:** approved.

- **Freeze timing:** the protocol is frozen after the Phase I-B models are implemented and before the application is finished. Until the holdout has been scored, the application shows no 2021–2024 data.
- **Phase I-A commits:** committed on branch `phase1a` (commits `b6958a2`, `352d406`, `b3d6d12`). `master` remains at the `f49f6c5` baseline. ChatGPT's verification of the diagnostics (D-006) remains pending.

### D-009 — Configuration scope
**Status:** implemented.

**Decision:** the protocol file *records* configuration. The engine still uses its module constants, and a test (`tests/test_holdout.py`) fails if the two drift apart. This avoids redesigning the engine before the Phase I-B models settle what must be configurable.

### D-014 — M4 Monte Carlo implementation choices
**Status:** M4-1 to M4-6 approved on 2026-12-15 with nine technical qualifications. The resolutions below are implemented by Claude and await joint review.

1. **Impossible returns.** Every generator simulates daily industry *log* returns x and uses r = eˣ − 1, so no return can fall below −100% under any generator or stress. No truncation exists. Each run reports its minimum and maximum simulated daily industry return. Trade-off: under Student-t, E[eˣ] is infinite, so the app reports medians and percentiles, never mean outcomes.
2. **Bootstrap stress (revised during M5, 2026-12-15).** Each historical row is mapped by the optimal-transport linear map T = S^-½(S^½S′S^½)^½S^-½. It hits the stressed covariance exactly; T = I without stress and T = kI for a pure volatility shock; it is symmetric and order-invariant; and among linear maps reaching S′ it minimizes the average change to each historical day.
   - **Correction.** The original M4 map, T = L′L⁻¹ with Cholesky factors, also hit the covariance exactly but **depended on the column order of the industries**. For the benchmark, the stressed ES at 50% diversification breakdown moved from +0.2% to +6.2% when the order was reversed. Under the OT map the effect is +10.8%, consistent with the Normal generator's +10.5%. This was found during M5 browser testing, when the stress effect looked implausibly small.
   - **Disclosed:** the map blends industries' shocks, so marginal shapes and non-linear dependence change. Copula-based alternatives were judged more complex without serving the product question.
3. **Attribution.** Daily rebalancing: Σₜ Vₜ₋₁ wᵢ rᵢₜ. Buy and hold: hᵢ,H − hᵢ,0. Both add up exactly to V_H − V_0 (tested to 1e-10).
4. **Expected Shortfall.** VaR is L₍⌈Nα⌉₎. ES follows Acerbi and Tasche (2002), with fractional weight on ties at VaR. Tested on integer tails, fractional tails and ties.
5. **Estimation stability.**
   - A calibration window must cover at least max(60, 2 × holdings) days; windows under 250 days are flagged.
   - A near-singular covariance gets a minimal diagonal ridge, which is disclosed.
   - ν is a profile-likelihood grid estimate on [3, 100] with the covariance fixed. A boundary result is reported as a boundary, never as normality.
6. **Centering (revised after joint review, 2026-12-15).** Historical means are removed. Every generator gets the same mean daily *log* return mᵢ = ln(1 + R)/252 − ½S′ᵢᵢ and the same log covariance S′, so they are matched on the first two log-return moments and differ only in shape.
   - **Normal:** E[1 + rᵢ] = (1 + R)^(1/252) exactly.
   - **Historical replay:** E[xᵢ] = mᵢ exactly over the pool; the simple-return mean matches only to second order.
   - **Fat tails (Student-t):** E[xᵢ] = mᵢ exactly, but E[1 + rᵢ] is infinite, so R is a normal-equivalent location, not an expected return. The earlier claim that the expected return was matched "to second order" for all generators was wrong for Student-t and has been withdrawn.
   - Capping the t mixing variable to force a finite mean was rejected: it would distort the distribution to rescue a statistic the page never shows, since outputs are medians and percentiles.
   - Stress changes risk, not this location.
   - History: the first implementation centred the log *median*, which gave a spurious positive drift. That was corrected before review.
7. **Uncertainty.** The page shows three separately:
   - Monte Carlo error: ± from batch means;
   - parameter uncertainty: the calibration-period selector;
   - model uncertainty: the spread across generators.

   The stress comparison uses common random numbers (same seed and draws).
8. **Validation.** Kupiec coverage plus Christoffersen independence. Walk-forward over 857 non-overlapping 10-day windows (1987–2020), each recalibrated on the previous 500 days only, with a Kupiec test. It runs on request (9–17 s). It is labelled development-period, not out-of-sample, and is independently unreviewed (D-006).
9. **Memory.** The engine never forms the N × H × 49 array (1.23 GB at 50,000 × 63 × 49 in float64). It steps day by day, simulating only the held industries.
10. **Stress acts on log returns.** Both controls transform the covariance of daily *log* returns. For daily horizons this is practically the same as simple-return volatility and correlation; the interface says so.
11. **Attribution reconciles exactly.** Path-level contributions sum to V_H − V_0 for every generator, both rebalancing rules and any stress. The tail-attribution chart is an average of path-level contributions, so it sums exactly to the average tail loss (tested).

**Addendum — corrections after ChatGPT's review (approved by Alejandro, 2026-12-16).**
12. **Population covariance (ddof = 0)** for calibration and walk-forward validation. The bootstrap pool now reproduces S, and after stress S′, exactly. This matching concerns one-day log-return moments, not simple-return moments or multi-day distributions. Before, it was off by the factor (n − 1)/n, so the earlier "same moments" claim was not quite true. Effect: Normal and Fat-tails risk figures fall by about 0.09% (√(499/500)); historical replay changes by under 0.01%.
13. **Exact or refused, never approximated.**
    - Forward square roots are exact for singular matrices.
    - Normal and Fat tails use Cholesky when the target is positive definite without a ridge, and otherwise the exact symmetric PSD root. This is the 100% diversification-breakdown case, which previously had a silent ridge.
    - Every achieved covariance (T S T′, or F F′) is checked against its target, within a relative Frobenius error of 1e-8. A stress that cannot be reached, for example from a rank-deficient calibration, is refused with an explanation.
    - Zero-variance holdings are rejected.
    - Real calibrations pass with large margins (error ≤ 3.4e-9 at 100% breakdown for the benchmark).
    - Side effect: at 100% breakdown the Normal and Fat-tails draws are re-mapped (and the old ridge is gone), so those figures moved by up to about 2 Monte Carlo standard errors. This is consistent with residual Monte Carlo variability; it is not proof that every difference is noise.
14. **Validation of inputs and outputs.** ν must be finite and greater than 2; the volatility multiplier positive and finite; the initial value positive. A run that overflows or produces non-finite values stops with an error rather than being clipped. Walk-forward validation refuses to start without `window` prior days.
15. **Wording.**
    - The map is called the minimum-displacement linear covariance map, not a transport of the full distribution.
    - Common random numbers *reduce* noise in stress differences; they do not remove it.
    - Generators differ in dependence through time as well as in tail shape.
    - The skew explanation appears only when the simulated outcomes are negatively skewed.
    - A threshold never reached is reported as "0 of N paths".

### D-015 — M5 Model Intelligence design (made under the extended authorization of 2026-12-15)
**Status:** implemented by Claude. Recorded and committed *before* any real-data hypothesis or condition-level result was computed.

1. **Approved research layer, as specified.**
   - The 2×2 cells use zero-mean second moments with the existing truncated EWMA weights. V0C0 and V1C1 reproduce the rolling Gaussian and EWMA Gaussian (tested to 1e-12; 4e-17 on the real archive).
   - FHS uses option B2a.
   - 97.5% ES with the 12.5-observation fractional tail (B3).
   - FZ0 with the SPECS convention, tested for hand value and strict consistency.
   - McNeil–Frey, one-sided with a centred bootstrap (B4). Acerbi–Székely Z2 is not implemented; it was optional and descriptive.
   - The scale σ for Historical in McNeil–Frey is the rolling Gaussian σ, because historical simulation has no σ of its own.
2. **Hypotheses H1–H3** are evaluated exactly as worded in `protocol/protocol.json`: paired circular block bootstrap, 20-day blocks, 4,000 resamples, seed 20261214, with dates shared across contrasts and portfolios. "97.5% interval" is read as the two-sided 1.25%–98.75% percentile interval. The protocol text is unchanged.
3. **Ex-ante market conditions (exploratory, not pre-registered).**
   - *Volatility state:* ratio q of the trailing 21-day RMS portfolio loss to the 500-day RMS, both ending at t−1. Calm if q < 0.8; Normal if 0.8 ≤ q < 1.25; Turbulent if q ≥ 1.25.
   - *Correlation state:* change in the average pairwise zero-mean correlation, 63-day minus 500-day. Rising if the change is above +0.10, falling if below −0.10, otherwise stable.
   - Rationale: conditioning on realized outcomes makes every model "fail in crises" by construction. Ex-ante states tell an analyst what to expect from the conditions they can observe.
   - Cells with fewer than 5 expected breaches are shown as "too few days to judge". Breach-ratio intervals are exact Clopper–Pearson intervals.
4. **No single leaderboard.** The page reports reliability by condition and a failure diagnosis, not a composite score, to avoid implying predictive superiority.
5. **Deferred from the SPECS:** the breach-conditioned co-movement proxy and the event windows (§4b, §4c). They are research-heavy and not needed for the product question.

**Addendum — corrections after ChatGPT's review (approved by Alejandro, 2026-12-16).**
6. **Guards.**
   - The holdout lock (`check_dates`) now applies at every direct scoring entry point: `var_scorecard`, `es_scorecard`, `reliability`, `breach_anatomy`, `contrasts`.
   - A shared validator (`risk.validate_scoring_frame`) refuses duplicate or unordered dates and missing or non-finite values, so a missing forecast can no longer count as a non-breach. It also applies to the baseline `risk.score`, which is unaffected because its inputs are complete.
   - `model_set` must cover every development target date in the data.
   - Its `window` argument now reaches FHS and the ranks.
7. **McNeil–Frey.**
   - The p-value is (1 + #{bootstrap ≥ observed}) / (B + 1), with a floor of 1/4001 ≈ 0.00025, displayed as "≤ 0.00025".
   - It is labelled approximate, because it assumes independent exceedance residuals.
   - The scale used for Historical simulation is stated.
8. **H2.**
   - The point ratio is computed only after the T gate passes.
   - T-draw diagnostics are saved: none is non-finite, zero, non-positive or below 0.1 bp; the minimum is 0.137 bp.
   - The reported wording is: "Supported under the pre-specified 20-day block bootstrap; inconclusive with 60-day blocks. The estimated difference is not robust to that sensitivity check." Units are percentage points.
9. **Reporting.**
   - Clopper–Pearson intervals are "binomial reference intervals", which assume independent breaches.
   - The breach anatomy is an ordered model comparison; the reverse order is shown (correlation first removes 26 / 10 / 14 breaches).
   - FHS covering the remaining breaches is "consistent with a role for tail modelling", not proof.
   - Generated takeaways depend on the sign and size of each effect.
   - "Zero-mean second-moment correlation" is defined in the methodology.
10. **Protocol 0.3.0-draft** (not frozen). It records the implementation statuses, inference settings, interval percentiles, condition thresholds and the D-016 rank. A test binds these settings to the code.

### D-016 — Coherent 97.5% empirical VaR rank (approved by Alejandro, 2026-12-16)
**Status:** approved, implemented and retained. Proposed by ChatGPT in its review. ChatGPT's r1 check ([reviews/2026-12-16-chatgpt-r1-check.md](reviews/2026-12-16-chatgpt-r1-check.md)) and Alejandro (2026-12-16) chose to keep rank 488. An interpolated threshold was considered and rejected: choosing it after seeing these backtests would risk tuning to development outcomes. The finite-sample reference (13/501 = 2.59%) is disclosed and the nominal target stays 2.5%.

**Decision:** the 97.5% empirical VaR of Historical simulation and FHS uses rank ⌈500 × 0.975⌉ = 488 instead of ⌈501 × 0.975⌉ = 489. The 99% rank stays at the frozen baseline rule ⌈501 × 0.99⌉ = 496, so the two levels now use different quantile conventions (disclosed).

**Why:** the 12.5-observation fractional-tail ES includes half of rank 488. With VaR at rank 489, ES could fall below VaR (counterexample: 488 zeros and 12 ones gives VaR 1 and ES 0.96), which is outside FZ0's valid domain. With rank 488, every tail observation is at or above VaR, so ES ≥ VaR always. FZ0 now refuses incoherent pairs instead of scoring them. On the development data no pair was incoherent under either rule.

**Measured effect (development period; every changed figure is in `evidence/phase1b_development_r1/differences_vs_original.csv`):**
- 99% results, contrasts and H1–H3 are unchanged, as are the Gaussian and EWMA 97.5% figures.
- Historical and FHS 97.5% breaches rise by one order statistic's worth, 12–20 breaches per portfolio. Historical: 242 → 262 (benchmark), 248 → 265, 260 → 273. FHS: 204 → 216, 208 → 227, 205 → 220.
- **Disclosed trade-off:** with 500 days no order statistic gives exactly 2.5%. For independent data, rank 488 is exceeded with probability 13/501 = 2.59% (about 222 expected breaches against a nominal 214) and rank 489 with 12/501 = 2.40% (about 205). Coherence therefore costs a small upward bias in 97.5% breach counts. Historical's coverage p-value falls further, partly for this mechanical reason: benchmark 0.060 → 0.0014; it was already below 0.05 for the other two portfolios.
- FZ0 rankings are unchanged: FHS is best and Historical's intervals against Gaussian stay below 0. McNeil–Frey: FHS p rises (benchmark 0.12 → 0.30); Historical stays below 0.05 (0.002 → 0.013).

### D-017 — M6 design direction, architecture and product decisions (approved by Alejandro and ChatGPT, 2026-12-16)
**Status:** approved. The specification is [DESIGN_SPEC.md](DESIGN_SPEC.md) (Nocturne 1.0); the options considered are in [M6_RECOMMENDATIONS.md](M6_RECOMMENDATIONS.md). No further conceptual design rounds are planned before release.

1. **Visual identity.** Nocturne 1.0 is the final direction, including the geometric swan mark and the tail lens. Champagne gold marks the stressed case only. Both simulations are labelled hypothetical, and observed evidence uses its own grammar (● / ◇, frames, hatching).
2. **Architecture.** A React + TypeScript front end (Vite build) on a thin FastAPI layer over the unchanged `blackswan` engine. This partly supersedes D-012's Streamlit choice: Streamlit stays runnable until parity, then retires. Node.js LTS is installed on Alejandro's machine for building only; running the built app needs only Python.
3. **New dependencies.**
   - **Python (app environment):** `fastapi`, `uvicorn` and `httpx` (the last for API tests only).
   - **Build-time JavaScript:** `react`, `react-dom`, `typescript`, `vite`, `@vitejs/plugin-react`, and self-hosted OFL fonts for Instrument Serif, Geist and Geist Mono.
   - **Charts:** hand-built SVG components, not Plotly.js. This departs from M6_RECOMMENDATIONS §8 item 6 (Claude's implementation choice, open to review). The reasons:
     - the grammar needs exact control of hatching, open markers and log-probability axes;
     - Plotly.js would add about 3 MB;
     - accessibility and the table views are easier to guarantee in our own markup.
4. **Uncertainty intervals.**
   - **What was approved:** a distribution-free interval for simulated quantiles (order statistics with binomial ranks), plus pointwise binomial bands on tail probabilities.
   - **Approval condition:** subject to ChatGPT's independent methodological review and to tests. Until then they are labelled as Claude's implementation.
   - **Every interval states which uncertainty it covers.** These intervals cover **Monte Carlo sampling uncertainty only**: the effect of using 10,000 paths. They do *not* cover:
     - **model uncertainty:** the choice of generator, calibration window or stress;
     - **real-world forecasting uncertainty:** whether markets behave like the model.
   - **Tail bands are labelled pointwise:** each probability has its own interval, and they are not a simultaneous band.
5. **Language.**
   - Tail frequencies are **modelled probabilities** ("in the model, about 1 in 100 simulated months"), never predictions of how often losses will occur in real markets.
   - Filtered historical simulation is described as **falling within the 95% binomial reference intervals**, not as reliable or validated.
   - Generated findings follow the evidence of the selected portfolio, under written and tested conditions (DESIGN_SPEC §7.1).
6. **Product.**
   - The portfolio value and the selected allocation are visible throughout scenario analysis.
   - Chart readability, responsive layouts and accessibility (DESIGN_SPEC §10) are verified during implementation, not only at the end.
7. **Deferred.** The light "Paper" theme waits until after release.
8. **Unchanged.**
   - The analytical engine, the evidence and the protocol (0.3.0-draft, not frozen).
   - The holdout lock: the API exposes no path to 2021–2024 data, and this is tested.

### D-018 — M6 local release candidate after ChatGPT's review (directed by Alejandro, 2026-12-16)
1. **Review outcome.** ChatGPT conditionally approved the M6 package. Its six corrections are implemented: see [reviews/2026-12-16-chatgpt-m6-review.md](reviews/2026-12-16-chatgpt-m6-review.md). Two of them change the D-017 rules:
   - Tail-lens intervals sit at loss thresholds fixed by the horizon before simulating.
   - The headline comparison with the estimated calibrated VaR reports empirical shares only. It has no interval and uses the actual calibrated share.
2. **Scope.** Completion over expansion. No further research, features or conceptual redesign before the release candidate.
3. **Release candidate.**
   - M6 runs locally: `start-blackswan.ps1`, or the README commands.
   - Streamlit stays as a fallback.
   - Nonessential refinements are deferred, including the custom-portfolio builder in the new interface and screen-reader testing.
4. **Public deployment** is a separate step. It requires a synthetic-data mode and release safeguards, and has not started.
5. **Unchanged.** The engine, the evidence, the baselines (205/122/188), protocol 0.3.0-draft (not frozen), and the holdout lock.
6. **Verification update (2026-12-16).** ChatGPT re-checked and approved the five correction items, within the local-release scope. Its work was a source review, synthetic tests and security tests; real-data figures are reproduced by Claude only. Details: [reviews/2026-12-16-chatgpt-m6-review.md](reviews/2026-12-16-chatgpt-m6-review.md).

### D-019 — Path to public release, v1.0.0 (approved by Alejandro, 2026-12-16)
Plan: [RELEASE_PLAN.md](RELEASE_PLAN.md).
1. **Preserve the working release.** Tag the release commit `v0.6.0-rc1`. All further work happens on the `release-prep` branch.
2. **Stages 1 and 2 proceed to their review gates.**
   - Stage 1 is the holdout scoring script with a development-period dry run.
   - Stage 2 is the synthetic demo mode.
   - **The holdout is not accessed or scored before joint authorization.** The protocol freeze is a separate joint gate.
3. **Public history.**
   - The complete original git history stays private and is never pushed.
   - The public repository starts from a fresh, sanitised history: no personal paths or contact details, and the relevant documentation retained.
   - The collaboration between Alejandro, ChatGPT and Claude is attributed transparently.
4. **Synthetic mode** is completely independent of real-market data and of the committed evidence:
   - hand-set parameters;
   - no reads of `data/`, the source archive or `evidence/`;
   - neutral labels;
   - a synthetic label on every screen and payload.

   The public recording uses synthetic mode.
5. **Licensing.**
   - The MIT licence covers only the project's original code.
   - Third-party licences are respected: fonts under the SIL Open Font License, npm and PyPI packages under their own licences.
   - The French data's licensing is **unresolved and not treated as settled** (LICENSING.md).
6. **Approvals.** No pushing, publishing or freezing without Alejandro's explicit approval.
7. **Scope.** Complete v1.0.0 with no further feature expansion. The custom-portfolio builder and the hosted demo are deferred.
8. **Still open:** R3 (protocol freeze, a joint gate after the script review), R4 (displaying the committed holdout aggregates) and R8 (contacting Professor French).

### D-020 — Evaluation protocol frozen at 1.0.0 (approved by Alejandro, 2026-12-16)
- **Review:** ChatGPT independently reviewed freeze candidate `1.0.0-rc1` (canonical SHA-256 `c6d689588f01befb6ee84ebc46f9dbadf9bb94864b1f30fe4d3d7b871ba948cb`, commit `15d0306`). It verified the fingerprint, inspected the five corrections and ran the suite: 160 passed, 15 skipped, no failures.
- **Approved:** Alejandro and ChatGPT approved the corrections, the holdout methodology and the evaluation scope.
- **The freeze:** Claude froze the protocol by changing only four fields: `protocol_version` 1.0.0, `status` frozen, `note`, and `holdout_analysis.status`. Claude checked that every other field equals the reviewed candidate.
- **Frozen hash:** the canonical SHA-256 of the frozen protocol is `91d3f15093288e73751b5c0862a02409aee2d468c04f674bd61c2c78bbcfbc17`, recorded in `protocol/FROZEN_SHA256`. It is to be witnessed by ChatGPT.
- **The holdout stays locked:** scoring needs Alejandro's separate authorization, then one run of `holdout_study.py --confirm <hash>`. Until then the holdout is not accessed. After the freeze, a wrong confirmation hash was checked and is refused before any data is read.
- **Changes after the freeze:** any change to the protocol now needs a new version and joint approval. It would also invalidate the frozen record, so `authorize` refuses.

### D-021 — Nocturne Desk interface, the portfolio builder and synthetic industry names (requested by Alejandro, 2026-12-17; pending ChatGPT review)
- **Interface.** The interface becomes Nocturne Desk, on branch `nocturne-desk`. It has five connected workspaces: Desk, Build, Stress Lab, Model Lineup and Correlation. Selections, kept scenarios and the view persist in the browser. Nocturne's semantic colours and the ● observed / ◇ hypothetical grammar are unchanged.
- **Builder.** Alejandro asked for the custom-portfolio builder to be restored, which reverses the deferral in D-019 point 7.
  - The observed endpoints (`/api/overview`, `/api/reliability`, `/api/diversification`) now also accept POST with custom weights.
  - Custom weights pass through the same `service.resolve` validation the scenario endpoint already used.
  - The engine, protocol and evidence are unchanged.
  - A test checks that weights equal to a preset return exactly the preset's evidence.
- **Synthetic names.** At Alejandro's request, the 49 synthetic sectors carry familiar industry categories (seven groups of seven) in place of the neutral labels of D-019 point 4.
  - The names are display labels assigned after the fact to statistically identical groups.
  - The returns panel and every synthetic figure are byte-identical before and after. Claude checked this by fingerprinting the panel, the evidence and the scenarios of all three presets.
  - No name reproduces a real-data industry name, and the existing independence test still enforces this.
  - The data stays labelled synthetic on every screen and payload.
  - Preset keys are now `syn_tech` and `syn_fin_energy`.
- **Verification status.** The interface figures Claude introduced stay independently unreviewed (D-006) until ChatGPT verifies them. These are the threshold readouts, the percentile ranks, the change deltas and the builder's risk shading.

### D-022 — Nocturne Desk pre-publication corrections after ChatGPT's hands-on review (approved by Alejandro, 2026-12-17)
ChatGPT verified the review package (fingerprint, frozen protocol, test suite, custom endpoints, risk contributions, value scaling) and approved committing the refinement, with four bounded corrections before publication. No new features; no change to the engine, protocol or evidence.
1. **Histogram readouts.** Readings are taken at an actual bin edge and say so: "Losses greater than $X" (strict; the bottom edge is inclusive, matching NumPy's bins). A reading is marked ≈ when it was taken at a different edge from the headline (for example a kept scenario on its own bins), ≤ above a histogram's range (an upper bound) and ≥ below it (a lower bound), with the edge used shown. Claude checked the shipped TypeScript against direct path counts for all three generators: every edge, a mid-bin reading and both out-of-range bounds (319 checks, 0 failures). The tail-lens wording now says "more than", matching its strict count.
2. **Stale or refused results.** Every data hook reports whether the figures on screen were computed for exactly the active request (echoed settings for scenarios; the request body for observed endpoints). When they are not, each workspace shows an explicit label ("Updating…" or "Refused: … The figures shown belong to your previous settings") and dims the affected figures. Scenario text now describes the echoed settings, not the requested ones. A scenario cannot be kept unless it is current. The Builder's ▲▼ change markers update only from completed, current results, and comparisons only from a current comparison.
3. **Custom-weight overflow.** Weights are divided by their largest value before summing, so very large finite weights (two weights of 1e308) normalise safely to 50/50 instead of raising HTTP 500. Weights that cannot be normalised (for example 1e308 with 1e-300, which underflows) receive a structured refusal on the "weights" setting. Regression tests cover both cases on all four endpoints.
4. **Synthetic names disclosure.** The Builder states that the industry names are illustrative labels only, that the returns are generated rather than market history, and that they are not calibrated to how those industries behave (all seven groups share identical parameters).
Also fixed: the kept-scenarios table widened the page on phones; it now scrolls inside its panel.
**Status:** implemented and verified by Claude (tests in both modes, browser checks, readout cross-check). Independently unreviewed by ChatGPT (D-006). ChatGPT accepted the snapshot percentile rank, annualised volatility and value rescaling; visual approval rests with Alejandro, as ChatGPT's browser could not reach the local preview.

### D-023 — Live version on GitHub Pages: the Python engine runs in the browser (requested by Alejandro, 2026-12-17)
Goal: let anyone, recruiters included, use Black Swan with nothing to install, free of charge and without a server that sleeps.
- **Approach.** The GitHub Pages build (`npm run build:pages`) runs the unchanged `blackswan/` engine and `api/main.py` endpoints in a Web Worker with Pyodide 0.27.7 (Python 3.12, NumPy 2.0.2, pandas 2.2.3, Pydantic 2.10), loaded from the jsDelivr CDN. A small stand-in for FastAPI (`web/engine/fastapi/`) lets `api/main.py` import unchanged; `web/engine/bridge.py` routes each request to the same endpoint function with the same Pydantic validation and the same refusal format. Synthetic data only: the bridge refuses any other mode, and no data or evidence files are packaged.
- **New dependency (runtime, Pages build only):** Pyodide, from the jsDelivr CDN. Justification: it is the only way to run the exact Python engine in a browser; the alternatives were a rewrite in JavaScript (two engines to keep in step) or a paid server (the free hosts tested were too slow: about 20 seconds per scenario on Render's free plan, and Hugging Face now requires a paid plan for this kind of app).
- **Equivalence.** `tests/browser_engine/` answers 19 requests (every endpoint, all three generators, horizons 1 to 63 days, extreme stress, custom and overflow weights, and four refusal cases) in Pyodide and on the native server, and CI fails on any difference in status, structure, strings or integers, or a relative floating-point difference above 1e-6. Measured: 24,709 numbers, 76% bit-identical, largest relative difference 7.2e-8 (NumPy build rounding; far below displayed precision).
- **One code change outside the browser engine:** `service.allocation` now sorts with a stable sort, so equally weighted holdings keep their label order on every NumPy build. Display order only; no figure changes.
- **Hosting:** the Render free service (D-022 era) is superseded and `render.yaml` removed; the Dockerfile stays for anyone who wants to run a container.
**Status:** implemented and verified by Claude (equivalence check, 177 tests, the Pages build served locally under its sub-path). Independently unreviewed by ChatGPT (D-006).

