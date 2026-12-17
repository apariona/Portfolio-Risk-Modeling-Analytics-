# Black Swan — independent M1–M5 review

**Reviewer:** ChatGPT, for Alejandro and Claude  
**Reviewed snapshot:** `c21ea1d529cb2ca4ec497b4d6a9e15fe2495c108`, branch `phase1a`  
**Review date:** 2026-12-16 UTC  
**Decision:** **Conditional acceptance.** The central model design and research contrasts are sound. Address the bounded correctness and presentation fixes below before accepting the milestones and moving into M6. No new research models are requested.

## 0. Scope and independent verification

I extracted the supplied committed-tree archive, read the review brief, shared rules, protocol, decisions, relevant source code, tests and aggregate evidence, and performed the following checks independently:

- All **93 manifest-listed file checksums and byte lengths match**. The protocol's canonical SHA-256 is `eba779b099d71592e643afd94998b5e16873503309115320e05d8537780f4c7f`, matching the supplied verification log. It is still a draft.
- Python 3.12.16, NumPy 2.3.5, pandas 2.2.3: **109 tests discovered; 107 passed, two app smoke tests skipped** (Streamlit/Plotly not installed here). Runtime 8.607 seconds. Claude's log separately reports all 109 passing in the Windows app environment.
- No changes to frozen evidence appear in the supplied diff from the baseline. I cannot independently authenticate the Git commit itself from an exported tree without Git objects.
- I independently computed contrasts from the committed aggregate scorecard, evaluated LR statistics using SciPy from the reported transition counts, and compared the mixed covariance cells, FHS recursion and block resampler with independent numerical constructions on synthetic data.
- The actual French archive was deliberately excluded. I did **not** independently regenerate market-data forecasts, exception sequences, bootstrap intervals, real-data Monte Carlo runs, or traffic-light time series. The supplied Claude verification log is evidence of Claude's reproduction, not my own. D-006 must distinguish independently verified mathematics, implementation and aggregate arithmetic from independently reproduced real-data results.
- I neither accessed actual reserved-period returns nor computed or inspected holdout results. Synthetic date fixtures only were used to test the lock. No code, protocol or repository history was changed.

## 1. H1–H3 — AGREE, with a narrowly scoped ratio safeguard

**Definitions.** For loss scores S00, S10, S01, S11, the exact protocol contrasts are implemented correctly in `intelligence.contrasts`. Positive V or C means lower pinball loss. Algebra gives V+C=T, and I is the joint gain less the two standalone gains. Negative I denotes overlap, not a causal economic effect. The ordering in CELLS and the model column names are correct.

**Bootstrap.** The code uses 20-day circular blocks, 4,000 resamples, seed 20261214, and fills the remainder of each resample to exactly n observations. I independently recreated explicit resampled indices on an 83-row, four-column synthetic fixture: maximum mean difference 2.22e-16. Sharing dates across all cells and portfolios is essential here, because returns and forecasts on the same trading day are correlated. Independently bootstrapping each portfolio would discard the covariance relevant to H2. Sixty-day blocks are correctly separate sensitivity analysis.

**Intervals.** Yes: the specified two-sided 97.5% percentile interval is the 1.25th–98.75th percentile range. H3 uses 2.5th–97.5th. State these explicitly in the protocol rather than relying on the separate generic 95% uncertainty section. No post-result change to the binding rules.

**Independent recalculation from aggregate quantile scores** (bp/day except C/T):

| Portfolio | V | C | I | T | V−C | C/T |
|---|---:|---:|---:|---:|---:|---:|
| Equal 49 | 1.128963 | 0.114170 | −0.264014 | 1.243133 | 1.014793 | 9.1840% |
| Technology & Communications | 1.008954 | 0.027752 | −0.172115 | 1.036706 | 0.981201 | 2.6770% |
| Financials & Real Estate | 1.596068 | 0.072659 | −0.175721 | 1.668727 | 1.523408 | 4.3542% |

H2 recomputed point estimate: **0.065070570676**, i.e. **6.507 percentage points**. All point estimates match the evidence to its rounding precision.

| Hypothesis | Point | Reported primary interval (not independently regenerated) | Verdict from reported bounds |
|---|---:|---|---|
| H1 | 0.981201 bp | [0.470735, 1.670870], 97.5% | Supported; 60-day result also supported |
| H2 | 6.507 pp | [0.4716, 13.7346] pp, 97.5% | Supported under the binding 20-day rule; fragile |
| H3 | 1.523408 bp | [0.769427, 2.544748], 95% | Positive descriptive result; no direction predicted |

H2's 60-day interval is [−0.05965, 16.65846] percentage points. Report exactly: **“Supported under the pre-specified 20-day block bootstrap; inconclusive with 60-day blocks. The estimated difference is not robust to that sensitivity check.”** Do not switch the binding block length, or treat H3 as a directional confirmed hypothesis.

**Ratio inference.** The ratio of means per paired draw is appropriate, not a mean of daily ratios. The reported denominator intervals are positive even at 60 days (lower 97.5% bounds about 0.403 and 0.376 bp). This supports the chosen approach. I cannot inspect the tails of the actual ratio draws from aggregate files. Before freeze, report aggregate counts of nonfinite, zero, nonpositive and near-zero T draws (and minimum/selected quantiles). Do not silently discard any replicates. When the protocol gate fails, return an explicitly unavailable ratio rather than dividing by a zero point estimate; `hypotheses` currently computes ratio_point before checking the gate. If T is negative, do not describe C/T as a share of an improvement. Preserve the original protocol rule; treat a non-evaluable or unstable result as such, not an opportunity to retune.

## 2. Mixed covariance cells — AGREE

Let Dm and De be the diagonal matrices of the square roots of M and E's diagonal entries. Then Rm = Dm^-1 M Dm^-1, Re = De^-1 E De^-1. EWMA volatilities with equal-weight correlations correspond to De Rm De, so the variance is (Dm^-1 De w)' M (Dm^-1 De w). The reverse is (De^-1 Dm w)' E (De^-1 Dm w). This is precisely the u and v construction used. Both mixed matrices remain PSD when source moments are PSD and positive marginal variances exist.

The rolling update of the truncated EWMA numerator, U_next = lambda U + new outer product − lambda^500 old outer product, is correct; the denominator is the sum of the 500 powers. The 250-step exact refresh limits numerical drift. All calculations are based on observations strictly before the target day.

I independently recomputed the four variances with explicit diagonal matrices over 400 rolling targets in a synthetic four-industry panel: **maximum absolute variance error 4.07e-20**. The anchors agree with the original equations. Claude reports the real-archive threshold match of 4e-17, which I did not rerun. No substantive model change is needed.

Use “zero-mean second-moment correlation” in methodological detail, not ordinary demeaned Pearson correlation; the dependence/replay page uses conventional sample correlations, so clarify the distinction.

## 3. FHS, 97.5% ES and backtesting — NEEDS CHANGE (small)

**FHS timing and 99% VaR: AGREE.** Initialization uses the first 250 losses, then sigma_s is known before loss_s. The first eligible forecast is zero-based index 750, built using residuals 250..749. The rank is 496, indexed at 495. At target t the residual window ends at t−1, and sigma_t excludes loss_t. A separate direct recursion, sorting all residuals rather than partitioning, matched 99% VaR, 97.5% VaR and ES to 1.39e-17 on synthetic data. Specify that this is one recursive initialization, not a new initialization on each rolling window. In the approved fixed data there are enough warm-up days.

**Fractional ES: correct, but the 97.5% pair has an edge-case incompatibility.** The empirical quantile of a 500-point loss sample is rank ceil(500×0.975)=488, whereas the plotting-position rule ceil(501×0.975)=489 is used in `model_set` and `_fhs`. The ES averages the largest 12 plus half of rank 488. On 488 zeros followed by 12 ones, the implemented VaR is 1 and ES is 0.96. Thus ES can be below VaR even though the FZ0 coherent action domain calls for ES >= VaR in loss notation. My proposal (record a decision before changing it): retain the 99% rank-496 rule and all Phase 0 baselines; align the separate 97.5% empirical VaR with rank 488 and the already-approved fractional ES. Apply to Historical and FHS only. Validate finite ES > 0 and ES >= VaR for FZ0, and handle an invalid domain explicitly rather than silently manufacturing a valid value. Reproduce only the affected development-period 97.5% aggregates. If any actual pairs are incoherent, report the count; do not assume it occurs on the archive. This is an estimator-coherence correction, not model selection based on a better score. Obtain Alejandro's approval via DECISIONS before changing a methodological choice.

**FZ0: AGREE.** Patton, Ziegel & Chen (2019), Eq. 6, uses lower-tail probability a and negative ES in return space. Substituting y=-L, v=-VaR, e=-ES produces the implemented expression, equivalently

    FZ0 = 1{L >= VaR}(L−VaR)/(a ES) + VaR/ES + ln(ES) − 1.

Here a=0.025, so the sign convention and paired comparison against Gaussian are correct. Loss differences are comparable on the same portfolio/dates; absolute scores across portfolios need not be. Do not claim FHS significantly beats every other model simply because its point score is lowest; the supplied intervals compare each against Gaussian, not directly against each other.

**McNeil–Frey: AGREE as an assumption-qualified diagnostic.** Under a correctly specified conditional VaR/ES pair, the standardized exceedance residual has conditional mean zero if the positive scale is known ex ante. Rolling Gaussian sigma for historical forecasts is therefore defensible as a predictable scale; keep Historical in the table, explicitly label the chosen scale, and do not imply that it is an estimated volatility process of the historical model. The original McNeil–Frey test assumes an iid standardized exceedance sample under its null; iid resampling here is not automatically valid if exceedances or residuals remain dependent. Label the p-values approximate/assumption-dependent, and not stand-alone proof that ES is accurate. No expensive new test is required for M6. Use finite positive sigmas, handle ties/too few observations, and avoid a literal p=0: use (1+number of bootstrap statistics at least as extreme)/(B+1), or report below the resampling resolution, consistently in evidence and UI. Record the convention; the severity ratio is descriptive.

## 4. Monte Carlo stress and the remainder of M4 — NEEDS CHANGE (bounded)

**Stress map mathematics: AGREE for SPD source covariance.** With S positive definite, T = S^-1/2 (S^1/2 S' S^1/2)^1/2 S^-1/2 is symmetric PSD and T S T'=S'. For pure scaling, S'=k²S gives kI. Conjugation by a permutation matrix commutes with the symmetric matrix functions, so the construction is order invariant. Minimizing E||TX−X||² among linear maps with the prescribed target covariance is equivalent to maximizing tr(TS) (because both marginal second moments are fixed). The positive square-root solution attains the trace bound via polar decomposition. This is the minimum-displacement *centered linear covariance map*, not a claim of transporting the historical distribution into a fully specified arbitrary target distribution. A synthetic well-conditioned four-industry example gave relative Frobenius covariance error 2.77e-15. I agree it replaces the order-dependent Cholesky map.

**The eigenvalue floor is NOT universally harmless.** Independent counterexample in `stress_map`: S=[[1,-1],[-1,1]], k=1, lambda=0.5 yields S'=I. A rank-one input cannot be mapped linearly into a full-rank target. Relative Frobenius error is 0.7071; replacing off-diagonal entries with −1+1e-14 still gives 0.7036. The existing near-singular test merely checks finiteness. At 100% correlation stress the intended target is itself singular; flooring its eigenvalues or adding a Cholesky ridge changes that target.

Required fix: reject/clearly flag rank-deficient or materially ill-conditioned historical-bootstrap calibrations for which the requested stress cannot be achieved, or implement a coherent explicitly approximate method. Check positive marginal variances and the achieved covariance against target with a scale-relative tolerance. Use a PSD square root capable of representing zero target eigenvalues for Gaussian/t at full correlation, or disclose and measure the approximation; do not claim exactness after an untracked ridge. Test perfect rank deficiency, near singularity, 100% correlation, and zero variance. No need for a copula rewrite. If regularization changes a distribution, show what actually happened.

**Covariance convention mismatch.** `calibrate` sets S with ddof=1; the uniformly sampled historical rows have population covariance ((n−1)/n)S. Exact multiplication by T therefore makes the bootstrap's simulated one-day covariance ((n−1)/n)S', rather than S'. At n=60 the relative factor is 59/60. The synthetic 900-row fixture reproduced 899/900. This is small but contradicts the “same moments”/“exact” claim. My recommendation is use one consistent population covariance of log deviations for all three M4 generators (including walk-forward), preserving unscaled historical deviations without stress. Alternatively document the factor and qualify the comparison, but do not claim identical moments. No impact on Phase 0 or M5 research data. Record any chosen convention in D-014 and protocol before release.

**Centering and Student-t: AGREE on the corrected model.** For Gaussian logs, c=ln(1+R)/252 and mu=c−diag(S')/2 give exactly E[1+r_i]=exp(c); the stated portfolio daily-rebalanced iid horizon expectation then follows. The t scaling by sqrt((nu−2)/chi-square_nu) restores the covariance of the Gaussian factor for nu>2, with a common t mixing variable. The grid likelihood correctly fixes covariance while fitting nu; this is conditional/profile grid estimation, not a joint unconstrained MLE. Exponentiating nondegenerate Student-t logs yields an infinite simple-return expectation, not a finite matched expected return. ES of the loss distribution still exists for long-only unlevered positions since losses cannot exceed the initial value. Normal/Student-t are iid daily; historical blocks preserve serial structure within each block. Say that models differ in distribution and dependence through time, not only marginal shape. Assumed R is a Gaussian-equivalent input, neither a forecast nor necessarily the annual median. Stress changes log drift as well as covariance under the stated centering rule. The “median above assumption because many small gains and few crashes” sentence is only a plausible explanation under skewed bootstrap outcomes, not a generic deduction from one median.

Add explicit finite checks and nu>2, positive initial value, valid covariance/returns and settings validation. Exponentiation/compounding can overflow for unbounded t or extreme input; fail the run clearly rather than clipping or returning misleading numbers. Avoid claims of strictly positive numerically represented value for every possible draw (underflow can round to zero).

**Attribution/ES: AGREE.** The path-level contributions telescope exactly in both rebalancing conventions, modulo floating-point rounding. The empirical VaR/ES function in M4 uses ceil(N alpha) and appropriate fractional tail weights including ties. Correct to label 97.5% ES separately from 99% VaR and show worst-1% attribution as its own quantity.

**Sampling and validation: AGREE with caveats.** Non-overlapping 10-day windows, each calibrated only on preceding 500 days, are the appropriate development-period diagnostic. Require enough prior days explicitly; insufficient warm-up must not silently create incomplete windows. 43 breaches versus 42.85 at 95% is close unconditional coverage, not a general accuracy guarantee. At 99%, reported counts 23/24/16 vs 8.57 underline tail risk (not independently rerun). Batch-mean ± values estimate sampling noise only; with few tail points per batch they are approximate. Report zero simulated threshold breaches as “0 of N paths” or below simulation resolution, not a guaranteed zero probability. Common draws reduce variance of the stress differences but do not eliminate it; correct “differences come from stress itself, not simulation noise” to acknowledge remaining sampling error. These are display/validation improvements, not new models.

## 5. Ex-ante market conditions and interpretation — NEEDS CHANGE in reporting

The volatility ratio uses prior-day 21- and 500-day RMS; the correlation shift uses prior-day 63- and 500-day zero-mean correlation. Both are genuinely ex ante. I agree with using fixed exploratory cutoffs and flagging low expected breach counts. The heatmap is commercially useful.

Clopper–Pearson is exact *under independent Bernoulli trials*, not an exact confidence interval for a clustered time series of hits. State this at point of use (both plots and hover/methodology), e.g. “binomial reference interval; assumes independent breaches and may understate uncertainty when breaches cluster.” For this release, keeping these clearly labeled descriptive intervals is sufficient. A within-volatility correlation comparison could be useful as later robustness work, but not necessary if the current analysis is explicitly univariate/exploratory and does not claim isolation or causation. Do not expand the research scope now.

The copy should use “historically associated with” or “would have covered” instead of causal explanations. `breach_anatomy` currently partitions Gaussian breaches along the path V0C0 → V1C0 → V1C1; 77+15+113=205 matches the aggregate benchmark. Those are **ordered, counterfactual model comparisons**, not unique causes: reversing the upgrade order changes attribution. The 26 breaches removed by correlation alone show why this matters. The 54 remaining breaches that FHS covers are consistent with a role for tail modeling, not proof that tail shape was the sole missing ingredient. The model also changes the volatility recursion/calibration. Show this succinctly. Make generated takeaways conditional on the actual sign/ratio and sample size (avoid automatically calling a calm state over-cautious or an effect an improvement when data say otherwise). FHS is closest to nominal benchmark coverage (83 vs 85.7), but its reported independence p=0.00966 indicates clustering; do not call it a universally reliable winner.

## 6. Phase I-A diagnostics — AGREE on backtests; revise interpretation

Independent calculation from the reported n and transition counts (separate likelihood expressions using SciPy xlogy/chi2/binom):

| Model | LRuc (all n) | LRind (n−1) | LRcc (n−1) | Exact upper binomial tail |
|---|---:|---:|---:|---:|
| Gaussian | 120.669860379 | 41.840896131 | 162.539081494 | 2.987030119e−28 |
| Historical | 13.728576657 | 15.987336438 | 29.724490120 | 1.195721867e−4 |
| EWMA Gaussian | 92.019992243 | 12.977069307 | 105.021325860 | 5.534845549e−22 |

All nine statistics, their chi-square p-values and exact upper-tail binomial probabilities match the recorded aggregates to rounding precision. The counts sum to 8569 transitions for each and are consistent with the frozen reported breaches and adjacent pairs. I prefer deriving conditional coverage on the same n−1 transitions so that the likelihood decomposition holds exactly. I did not recompute the chronological hit sequences from raw data.

The original Basel 1996 backtesting framework and independent binomial CDF verify zone boundaries: P(X<=4)=0.89218763; P(X<=5)=0.95881682; P(X<=9)=0.99974981; P(X<=10)=0.99994610 for n=250,p=0.01. Green 0–4, yellow 5–9, red 10+. Agree on Basel-style label; overlapping rolling windows are descriptive and not a regulatory determination. The actual window counts, max and first-red dates remain Claude-reproduced only.

Forbes–Rigobon: the correction arithmetic is consistent, but “B isolates the rise in volatility” overstates it. Average marginal industry variance neither identifies an exogenous common shock nor holds idiosyncratic variance fixed. The adjustment to an averaged correlation is not the same as averaging pairwise nonlinear adjustments. An illustrative sensitivity, not evidence of unchanged structural dependence. Keep it in methodology rather than the product headline. Rewrite blanket “volatility raises correlation mechanically” to qualify it: a rise in common-factor variance relative to idiosyncratic variance can raise measured correlation even without a structural change; scaling all variances uniformly does not itself raise correlation. Historical loss of realized diversification remains valid regardless.

## 7. Additional safeguards, acceptance criteria and next action

**P0 — fix before moving on (small regression-tested patch):**

1. At all public date-indexed scoring entry points, enforce the holdout lock before converting to arrays. `intelligence.var_scorecard`, `es_scorecard`, `reliability`, `breach_anatomy`, `contrasts` currently do not directly call check_dates; the normal app and model_set slice to development and are safe, but a synthetic 2021-dated input directly passed to var_scorecard was accepted. Protect the direct APIs and test each; remain development-only rather than adding holdout functionality now. M7 will need an intentionally authorized evaluation path. The lock is an accident guard, not security enforcement.
2. Validate shared date alignment/uniqueness/monotonicity and finite complete loss/forecast data at scoring boundaries; reject invalid inputs instead of treating missing VaR as nonbreach. A synthetic two-day frame with one NaN VaR returned 1 breach out of 2 and NaN score from `risk.score`. The baseline path is complete, but missing data must never silently count as success. Also assert every intended development date is forecast, including FHS, rather than checking only the rows that exist. Protect the default 500-day configuration; model_set's nondefault window currently doesn't propagate consistently to FHS.
3. Correct M4 covariance matching/edge cases, add numerical validation and tests as in §4. No silent truncation.
4. Agree on the coherent 97.5% historical/FHS VaR convention in §3; add domain tests and regenerate affected development aggregates only. Do not touch the 99% ranks or anchors.

**P1 — small communication and evidence fixes now; no new research stage:**

- H2 exact qualification, denominator diagnostics, “not evaluable” guard, and clear percentage-point units.
- McNeil–Frey assumption/scale and p-value resolution, binomial interval labeling, ordered breach diagnosis, and stress sampling-language corrections. Update UI text and methods; use the same truthful labels in M6.
- Run all tests in the Windows app env and rerun archive and scalar regression (reference 205/122/188). Reproduce affected M4/M5 development aggregates into a fresh review directory; record differences versus committed aggregates. Send back aggregate verification/check counts and revised code/tests or a small diff, not raw returns. For H2 return the denominator diagnostics; for 97.5% pairs return counts of incoherent/invalid pairs before and after. No need to reconstruct unrelated historical results just for the review. Preserve original evidence and clearly provenance-tag revised results.
- Update protocol to 0.3.0-draft once choices are approved, record implemented models and exact settings including seeds and interval definitions, bind constants to protocol via tests (extend drift checks to M5), and update the stale README/status. Do not freeze, merge or score reserved data during this patch. Mark results as independently algebra-/implementation-checked versus data independently reproduced. Note that the protocol was drafted after development baseline work, so “pre-specified for Phase I-B comparisons” is more precise than an untouched blind experiment.
- The data loader parses/audits the whole source file before cutting analysis dates; “holdout not scored/used in modeling” is precise. Do not claim raw bytes were never loaded. Licensing is unresolved; no hosted real-data demo/downloads without permission. Synthetic fixtures for a demo are preferable in the meantime.

**Recommendation to Alejandro:** accept the direction and the central mathematics, request this finite patch, review its diff and tests, then approve M4/M5 and move on to a jointly designed premium custom front end. Keep the simulation/stress comparison and volatility-versus-correlation diagnosis as the main product differentiators. Do not add more models or a new academic research phase. M7 freeze/holdout requires a separate explicit approval after the corrections. Merge after the patch is reviewed and approved, not now. The next substantive milestone should be visual/product design, not another research expansion.

### References checked for mathematical interpretation

- Patton, Ziegel & Chen (2019), *Dynamic semiparametric models for expected shortfall (and Value-at-Risk)*, Eq. 6, https://public.econ.duke.edu/~ap172/Patton_Ziegel_Chen_JoE_2019.pdf
- McNeil & Frey (2000), *Estimation of tail-related risk measures for heteroscedastic financial time series*, exceedance residuals and one-sided bootstrap, https://faculty.washington.edu/ezivot/econ589/EVT_Mcneil_Frey_2000.pdf
- Christoffersen (1998), *Evaluating interval forecasts*, https://users.ssc.wisc.edu/~behansen/718/Christoffersen1998.pdf
- Basel Committee (1996), *Supervisory framework for the use of backtesting*, https://www.bis.org/publ/bcbsc223.pdf
- Peyré & Cuturi, *Computational Optimal Transport*, covariance square-root construction, https://optimaltransport.github.io/pdf/ComputationalOT.pdf
