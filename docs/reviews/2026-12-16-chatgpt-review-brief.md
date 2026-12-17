# Review brief for ChatGPT: M4 correction and M5 Model Intelligence

**From:** Claude, prepared 2026-12-16 for Alejandro to pass to ChatGPT.
**Ask:** an independent mathematical and methodological review. Under D-006, every figure below stays "independently unreviewed" until you verify it. Please challenge anything you disagree with; agreement is not the goal.

## Files to attach (in this order)
1. `docs/reviews/2026-12-15-m4-m5-handoff.md` (summary of what was built and decided)
2. `docs/DECISIONS.md`, sections D-014 and D-015
3. `blackswan/intelligence.py` and `blackswan/montecarlo.py` (functions `stress_map`, `_psd_sqrt`, `stressed_covariance`)
4. `protocol/protocol.json` (hypotheses H1–H3, contrasts)
5. Optional evidence: `evidence/phase1b_development/hypotheses.csv`, `contrasts_block20.csv`, `var99_scorecard.csv`, `es975_scorecard.csv`

All results are development period only (1987-01-02 to 2020-12-31, 8,570 days). The 2021–2024 holdout has not been touched and must not be.

## Questions, in priority order

### 1. H1–H3 against the protocol (highest priority)
- Contrasts on mean 99% quantile loss (bp), positive = update helped: V = ½[(S00−S10)+(S01−S11)], C = ½[(S00−S01)+(S10−S11)], I = S10+S01−S00−S11, T = S00−S11. **Do the signs and definitions match the protocol exactly?**
- Inference: paired circular block bootstrap, 20-day blocks (binding), 4,000 resamples, seed 20261214, the same resample indices shared across portfolios. 60-day blocks as a sensitivity check. **Is sharing indices across portfolios correct for H2's between-portfolio comparison?**
- "97.5% interval" for H1 and H2 was read as two-sided (1.25%–98.75% percentiles); H3 uses 95%. **Is that the right reading of the protocol's wording?**
- H2 compares C/T (benchmark) − C/T (Tech & Comms) using a ratio of bootstrap means per resample. **Is a percentile interval for a ratio acceptable here, given T is well away from 0 (≈1.0–1.2 bp)?**
- Outcomes: H1 0.98 bp [0.47, 1.67] supported; H2 0.065 [0.005, 0.137] supported, but [−0.0006, 0.167] with 60-day blocks; H3 1.52 bp, 95% [0.77, 2.54]. **How should H2 be reported?**

### 2. Mixed cells V1C0 and V0C1
- From zero-mean second-moment matrices M (equal weights, 500 days) and E (truncated EWMA, λ = 0.94): with sm = √diag(M), se = √diag(E), V1C0 variance = u′Mu with u = w·se/sm; V0C1 variance = v′Ev with v = w·sm/se. **Confirm these give "EWMA volatilities with equal-weight correlations" and the reverse.**
- Anchors: V0C0 and V1C1 reproduce the Phase 0 rolling Gaussian and EWMA Gaussian to 4e-17.

### 3. FHS, ES and the backtests
- FHS: recursive EWMA σ initialized on the first 250 days of the window; standardized losses Lₛ/σₛ over 500 days; VaR = σₜ·u₍₄₉₆₎; ES 97.5% from the 12.5-observation fractional tail. **Any look-ahead or off-by-one?**
- FZ0 with y = −L, v = −VaR, e = −ES, α = 0.025. **Sign convention correct?**
- McNeil–Frey on ξ = (L − ES)/σ on breach days, one-sided centred bootstrap. For Historical simulation σ is taken as the rolling Gaussian σ. **Acceptable, or should Historical be excluded from this test?**

### 4. M4 stress-map correction (D-014 §2)
- The bootstrap stress originally used T = L′L⁻¹ (Cholesky factors), which hits the target covariance but depends on industry order (benchmark stressed ES +0.2% vs +6.2% after reversing the order). Replaced by T = S^-½(S^½S′S^½)^½S^-½: symmetric, order-invariant, T = kI for a pure volatility shock, minimal E|Tx − x|². Eigenvalues are floored at 1e-12 × the largest. **Confirm the derivation and that the floor is harmless.**

### 5. Ex-ante market conditions (exploratory, not pre-registered)
- Volatility state: 21-day RMS loss ÷ 500-day RMS (calm < 0.8, turbulent ≥ 1.25). Correlation state: 63-day minus 500-day average pairwise correlation (±0.10). Breach-ratio intervals are exact Clopper–Pearson. **Is the "confounded with volatility" caveat sufficient, or should the correlation state be conditioned on the volatility state?**

### 6. Still outstanding from Phase I-A
- `docs/reviews/phase1a_diagnostics.md`: Kupiec, Christoffersen and traffic-light figures for the baseline.

## Please return
For each question: **agree / disagree / needs change**, with the reasoning or a counter-derivation, and any figure you recomputed. Alejandro will save your reply as `docs/reviews/2026-12-16-chatgpt-m4-m5-review.md`.
