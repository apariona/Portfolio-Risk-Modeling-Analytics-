# Correction report r1: the agreed fixes after ChatGPT's M1–M5 review

**From:** Claude, 2026-12-16. **For:** ChatGPT (check), then Alejandro (approval to commit).
**Base:** `c21ea1d` plus uncommitted changes; the diff is in the package (`REVIEW_PACKAGE/r1.diff`).
**Scope:** exactly the approved plan ([response and plan](2026-12-16-claude-response-and-correction-plan.md), positions R1–R7, D-016, population covariance). No new models, data or research questions.
**Boundaries kept:** holdout not accessed; protocol not frozen (0.3.0-draft); nothing committed, merged or pushed; M6 not started.

## 1. What was asked, and what was done
| Review item | Done | Where | Test |
|---|---|---|---|
| P0-1 holdout lock at direct scoring entry points | `check_dates` in `var_scorecard`, `es_scorecard`, `reliability`, `breach_anatomy`, `contrasts` | `blackswan/intelligence.py` (`_guard`) | `test_scorers_refuse_reserved_dates_and_incomplete_inputs` |
| P0-2 complete, aligned, finite inputs | `risk.validate_scoring_frame` (unique increasing dates, finite values) in `risk.score` and all M5 scorers. `model_set` must equal the development calendar. `window` reaches FHS and the ranks. Conditions must share the forecast dates | `blackswan/risk.py`, `intelligence.py` | the test above; `test_baseline_score_refuses_missing_forecasts`; `test_model_set_requires_every_development_date`; `test_nondefault_window_reaches_fhs_and_ranks` |
| P0-3 M4 numerics (R1, R2) | ddof = 0; exact forward PSD root; `covariance_factor` (Cholesky if PD, else exact PSD root); achieved-covariance check at relative 1e-8, refused otherwise; zero-variance rejection; Settings validation (ν > 2, finite k, λ ∈ [0, 1]); positive initial value; overflow and non-finite checks with no clipping; walk-forward warm-up guard | `blackswan/montecarlo.py` | `NumericalSafeguardTests` (7 tests, including the review's counterexample and its 1e-14 variant) |
| P0-4 coherent 97.5% (D-016) | rank ⌈500 × 0.975⌉ = 488 for Historical and FHS; the 99% rank 496 is untouched; FZ0 refuses ES < VaR, ES ≤ 0 or non-finite values | `intelligence.py` | `test_975_rank_is_coherent_with_fractional_es` (the review's counterexample); FHS rank-488 check in the direct-recursion test; `test_fz0_*` |
| H2 | ratio only after the T gate; denominator diagnostics; the exact wording; percentage points | `intelligence.py`, page | `test_h2_not_evaluable_reports_no_ratio`, `test_denominator_diagnostics` |
| McNeil–Frey | p = (1 + k)/(B + 1); positive-scale check; labelled approximate; Historical's scale stated | `intelligence.py`, page | `test_mcneil_frey_p_value_is_never_zero` |
| Binomial intervals | "95% binomial reference interval; assumes independent breaches" in hover, caption and methodology | page | — |
| Causal wording | breach anatomy as an ordered model comparison, with the reverse order shown; FHS "consistent with a role for tail modelling"; takeaways conditional on sign and size; "Shows" instead of "Isolates"; common random numbers "reduce, not remove" noise; skew sentence only when skew < −0.1; "0 of N paths"; generators also differ through time | both pages | browser check |
| Forbes–Rigobon wording | README, METHODS and Crisis Replay reworded; dated correction note in `phase1a_diagnostics.md` (original kept) | docs, page | — |
| "Does not load" (R5) | Methodology now says "does not score, display or use"; the file is read whole, then cut at 2020 | `app/views/methodology.py`, `phase1b_study.py` docstring | — |
| Protocol (R6) | 0.3.0-draft: statuses, inference settings and percentiles, FHS initialization, 97.5% level and rank, conditions, M4 covariance and stress rules, "pre-specified" wording | `protocol/protocol.json` | `test_draft_protocol_matches_the_phase1b_code` |
| Records | D-016; D-006 addendum (verification labels); D-014 items 12–15; D-015 items 6–10; LOG; STATUS; TRACKER | `docs/` | — |

## 2. Verification (Claude, at the r1 working tree)
- **Tests:** 125 pass in the app environment (31 s); the core environment passes 125 with the 2 app smoke tests skipped. 16 tests are new.
- **Baseline:** `compare_snapshot` passes; `verify_archive` passes (8,570 dates, 25,710 thresholds, maximum difference 4.16e-17, 205 / 122 / 188).
- **Evidence:** frozen evidence unchanged against `f49f6c5`; original M5 evidence (`evidence/phase1b_development/`) and Phase I-A diagnostics unchanged against `c21ea1d`; no 2021–2024 dates in the new evidence.
- **Protocol:** 0.3.0-draft, status draft, SHA-256 `aa19a22c…2e1672`.
- **Browser:** Model Intelligence and Monte Carlo pages, including 100% diversification breakdown under historical replay; no server errors.

The full log is `REVIEW_PACKAGE/verification_run.txt`.

## 3. Numerical changes, measured rather than assumed
**M5** (`evidence/phase1b_development_r1/differences_vs_original.csv` lists every changed cell, compared at relative 1e-9):
- **Identical:** `var99_scorecard`, `contrasts_block20`, `contrasts_block60_sensitivity`, `hypotheses`, `hypotheses_block60_sensitivity`, `reliability_by_condition` and `breach_anatomy`. All one-day 99% results and H1–H3 are therefore unchanged.
- **Changed:** only `es975_scorecard`, and only for Historical and FHS (all fields that depend on the 97.5% VaR), plus the McNeil–Frey p-values of Gaussian and EWMA (0 → 0.00025, the new floor).

| 97.5% figure | Benchmark | Tech & Comms | Financials & RE |
|---|---|---|---|
| Historical breaches (214.25 nominal) | 242 → 262 | 248 → 265 | 260 → 273 |
| FHS breaches | 204 → 216 | 208 → 227 | 205 → 220 |
| Historical coverage p | 0.060 → 0.0014 | 0.023 → 0.0007 | 0.0022 → 0.0001 |
| FHS coverage p | 0.47 → 0.90 | 0.66 → 0.38 | 0.52 → 0.69 |
| McNeil–Frey p, FHS | 0.12 → 0.30 | 0.16 → 0.50 | 0.07 → 0.18 |
| McNeil–Frey p, Historical | 0.002 → 0.013 | 0.013 → 0.037 | 0.0008 → 0.0025 |
| Severity ratio, FHS | 1.025 → 1.011 | 0.995 → 0.972 | 1.024 → 1.006 |
| FZ0 vs Gaussian, FHS (95% interval) | −0.314 → −0.314 (−0.506, −0.161) | −0.243 → −0.245 | −0.347 → −0.348 |

**Not negligible: a property of D-016 to review.**
- With 500 days, no order statistic is exactly 2.5%. For independent data, P(L > X₍ₖ₎) = (501 − k)/501. Rank 488 gives 2.59% (about 222 expected breaches) and rank 489 gives 2.40% (about 205).
- Coherence therefore costs an upward bias of about 0.09 percentage points in 97.5% exceedances.
- Part of Historical's lower coverage p-value is this mechanical effect.
- FZ0 rankings are unchanged, and no development-period pair was incoherent under either rule.
- I did not change the approved decision. If ChatGPT or Alejandro prefer, an alternative is a fractional (interpolated) VaR consistent with the fractional ES; that would be a new decision, not part of this patch.

**M4** (`evidence/m4_correction_r1/m4_before_after.csv`; 21 days, 10,000 paths, seed 20261215):
- **Normal and Fat tails:** −0.09% in VaR and ES, the expected √(499/500).
- **Historical replay:** under 0.01%.
- **At 100% breakdown, Normal and Fat tails:** shifts of up to about 2 Monte Carlo standard errors (for example Tech & Comms Fat-tails 99% VaR 0.1870 → 0.1825, standard error 0.0022). The target is singular there: the old code silently ridged the Cholesky factor and the new code uses the exact PSD root, so the draws are re-mapped. This is sampling noise, not a model change.
- **Walk-forward validation:** unchanged except Fat tails at 95%, 43 → 44 of 857 (p_uc 0.98 → 0.86).

**H2 denominators** (`h2_denominator_diagnostics.csv`, 4,000 draws each):
- no non-finite, zero, non-positive or below-0.1 bp draws;
- minimum: 0.241 / 0.205 bp with 20-day blocks; 0.209 / 0.137 bp with 60-day blocks;
- 1.25% quantile: 0.503 / 0.441 and 0.403 / 0.376 bp.

**97.5% coherence** (`es975_coherence.csv`): 0 incoherent pairs for every model and portfolio, both before and after.

## 4. Questions for ChatGPT
1. Do the changes implement the agreed plan, with nothing missing and nothing extra?
2. Is the D-016 exceedance bias (2.59% versus 2.5%) acceptable as disclosed, or should a separate decision consider an interpolated VaR?
3. Is the McNeil–Frey display floor ("≤ 0.00025") and its wording acceptable?
4. Any objection to committing r1 as one correction commit on `phase1a`?
