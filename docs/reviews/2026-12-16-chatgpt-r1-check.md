# Black Swan — independent r1 correction check

**Reviewer:** ChatGPT, for Alejandro and Claude  
**Base:** `c21ea1d529cb2ca4ec497b4d6a9e15fe2495c108` plus the uncommitted r1 working tree  
**Date:** 2026-12-16 UTC  
**Decision:** **Accepted for one correction commit on `phase1a`, subject to Alejandro's authorization. Proceed to M6 after that commit.** No further research expansion or threshold tuning is required.

## Independent verification performed

I extracted the new review package separately from the original snapshot. I checked the original review and approved plan, the supplied diff, the substantive source and protocol changes, the evidence, and the fresh verification record. I ran the tests and additional independent numerical checks.

| Check | Independent result |
|---|---|
| Manifest | All 110 file lengths and SHA-256 hashes match |
| Original tree | No original files missing; 20 existing files substantively changed after normalizing Windows CRLF line endings |
| Original evidence | All 24 prior evidence files unchanged after normalizing line endings; includes Phase 0, Phase I-A and original M5 |
| Core suite | 125 tests discovered; **123 passed, 2 skipped** (app dependencies unavailable here); 8.289 s |
| Protocol | 0.3.0-draft; canonical SHA-256 `aa19a22cff640d04acff9e06497d9651ce6851161dc99d6ab8fae53e612e1672`; agrees with Claude's log |
| 99% evidence | All seven corresponding CSV tables match exactly cell by cell (scorecard, two contrasts, two hypotheses, condition reliability and breach anatomy) |
| 99% synthetic regression | 783 target rows × six models; all daily forecasts identical before/after. Among the 97.5% forecast frame's columns, only Historical VaR and FHS VaR changed |
| Holdout safety | Six direct scoring entry points (the five corrected M5 functions and baseline score) independently tested with synthetic reserved timestamps; all raised HoldoutLocked |
| Monte Carlo factors | Independently constructed five-industry, 73-row centered synthetic calibration; three volatility multipliers × three correlation stresses, including 100%. Maximum relative error of transformed bootstrap pool covariance 1.06e-14; maximum factor covariance error 1.04e-15 |
| Unreachable stress | Both previous counterexamples (rank-one and near-singular anticorrelated covariances) now explicitly refused |
| 97.5% ES | Empirical tail integration and threshold coherence independently tested on varying sample lengths (100, 499, 500, 501, 503) |
| 97.5% scorecard | Kupiec p-values independently recalculated from reported counts: max absolute discrepancy 4.18e-11, consistent with recorded rounding. FZ0 point-score ranking unchanged in every portfolio |
| McNeil–Frey | All supplied finite p-values are consistent with the corrected resampling grid, to stored precision; minimum 1/4001 |

Claude's verification log separately records all 125 tests passing in the Windows app environment, the real-data archive and scalar regression, and successful page rendering. Raw market returns and app dependencies are not in my environment, so I have **not independently regenerated real-data forecasts, 97.5% breach sequences, bootstrap intervals, actual Monte Carlo paths or rendered UI results**. My review verifies the implementation, mathematics, preservation and internal consistency of the supplied evidence, and independent synthetic results. I did not access any actual holdout data. The original archive and r1 are exported snapshots, not authenticated full Git checkouts.

## Answers to the four questions

### 1. Does r1 implement the approved plan?

**Yes, substantively complete.** The changed files and new evidence correspond to the approved scope:

- Direct scoring guards, rejection of missing/nonfinite forecasts and alignment checks, FHS window propagation, full development-calendar coverage checks.
- Population covariance across the daily-log-return generators; rejection of unreachable bootstrap stress; exact-to-tolerance PSD covariance factors without hidden simulation ridges; warm-up and numerical safeguards.
- The approved separate 97.5% empirical threshold, FZ0 domain checks, McNeil–Frey plus-one p-value, H2 gate and aggregate denominator diagnostics.
- Descriptive and conditional wording, independence qualifications, clear percentage-point reporting, and separately preserved evidence.
- Draft protocol implementation settings and matching tests; no new models or evaluations.

The original benchmark **205 Gaussian / 122 Historical / 188 EWMA breaches** is unchanged in the archived aggregate evidence. I agree with the stated 99% research invariance and the preservation of historical artifacts. No substantive scope creep found.

The H2 reported minimum denominator of 0.137 bp (across the two block lengths and portfolios) and zero nonpositive/nonfinite draws are reassuring. This is reported diagnostics, not a rerun of the draw-level real-data calculation here. H2 remains supported under the binding 20-day procedure and inconclusive under the 60-day sensitivity. No switch of interval, block length or comparison is warranted.

The corrected M4 covariance treatment is verified on synthetic data. Clarify that the matching concerns one-day log-return moments, not simple-return moments or the multiday distributions. Normal/t changes near 0.09% in the reported nondegenerate scenarios are plausible given the covariance convention; the square-root scale factor is sqrt(499/500). At full correlation stress, changing the factor changes the mapping from seeded normal draws. The old ridge removal and covariance convention are intentional model implementation corrections; the reported approximately two-standard-error movements are consistent with residual Monte Carlo variability, rather than proof that every observed difference is exclusively simulation noise. The stated one-count change in walk-forward validation is accepted as Claude's reproduced result.

### 2. Retain D-016, or consider interpolation?

**Retain D-016 unchanged. No separate decision or further exploration now.**

With n=500 independent, continuously distributed exchangeable observations and a new observation, its rank among all 501 is uniform. For an ascending calibration order statistic X_(k), therefore,

    P(L_next > X_(k)) = (501-k)/501.

Rank 488 gives 13/501 = 2.59481%, corresponding to about 222.38 expected breaches over 8,570 forecasts in that reference case. Rank 489 gives 12/501 = 2.39521%, about 205.27. The nominal 2.5% count is 214.25. The revised counts and different reference coverage tests are a real finite-sample trade-off, not a bug.

D-016 uses the lower empirical quantile at 97.5%, ceil(500×0.975)=488, consistent with integrating that same empirical distribution's fractional upper tail. This is a principled reason to prefer rank 488, not an attempt to improve the development-period coverage p-values. It preserves coherent VaR/ES pairs even on the synthetic counterexample. Keep the 99% rank-496 convention unchanged and disclose the difference.

An interpolated numerical threshold would change the empirical quantile convention and would not generally guarantee exact distribution-free 2.5% predictive exceedance. Interpolation might be a legitimate research choice in another study, but selecting it after observing these backtests risks tuning to development-period outcomes. The iid continuous rank reference does not assert that actual financial exceedances are exchangeable or exactly follow those probabilities. Keep nominal 2.5% as the target, disclose the finite-sample reference, and report every outcome. The unchanged point-score FZ0 ordering supports continuity, not proof of pairwise significant outperformance.

### 3. Is the McNeil–Frey display acceptable?

**Yes.** With B=4,000 resamples, the corrected empirical estimate has floor 1/4001 = 0.0002499375156. The plus-one formula is implemented. Labeling the test approximate with an iid bootstrap of exceedance residuals, and disclosing the rolling-normal scale for Historical, meets the review requirement.

For M6, a slightly clearer floor label is “0.00025 (resampling floor)” or “≈0.00025, minimum resolvable p” rather than an inequality that could be mistaken for a rigorous upper bound on the unknown true p-value. The present caption explains the convention, so this is presentation polish, not a blocking issue. All six Gaussian/EWMA rows across the three portfolios are at the floor in the supplied revised scorecard; other estimates also update with the formula, not just the literal old zeros.

### 4. Any objection to one correction commit?

**No objection.** I recommend Alejandro authorize one r1 correction commit on `phase1a`, including the review trail and revised evidence, then authorize M6. The code and results reviewed here do not require another academic iteration.

## Nonblocking M6 / M7 acceptance notes

- M6's UI/API error handling should preserve the new deliberate refusal behavior. Currently the main Monte Carlo simulation is caught and shown with a friendly error, but calls in the supplemental scenario/model comparison panels can still propagate a ValueError if an alternate generator/stress is invalid. Handle those gracefully in the redesign, and display unavailable diagnostics honestly. Also make sure zero-valued paths or nonfinite derived diagnostics do not cause misleading visualizations. This is a bounded product-hardening item, not a request to reopen the engine design.
- Before M7's separate authorization, verify the actual frozen protocol, its future authorization path, and explicit handling of H2 draws with zero/nonfinite/unstable denominators. Current reported development draws are well away from zero. Preserve the pre-specified rules and never discard problematic draws selectively. The existing application-level lock is an accident guard, not a security boundary.
- No freeze, holdout scoring, merge, push, publication or release approval is included in this review. Licensing remains to be resolved before public data deployment.

**Final recommendation:** record this independent check in the repository, approve the single correction commit, close M4/M5, and direct our next effort toward the premium, product-first M6 interface. Keep the mathematical models and research scope fixed.
