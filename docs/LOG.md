# Development log

## Phase 0 · December 14, 2026 (US Eastern)

- Retrieved three official daily industry CSV ZIPs over HTTPS. Repeated retrieval using the Python CLI. Parsed the value- and equal-weighted panels in each. Recorded hashes, dates, labels, file sizes, missing cells and section alignment.
- Selected the December 2024 archive as the stable headline vintage. Set the development evaluation to 1987–2020 with 500 prior sessions per forecast and kept 2021–2024 unscored. Used a static equal-industry allocation and fixed volatility decay. The selected crises are descriptive historical cases.
- Completed the same forecast and diversification pipeline on the pinned archive, the October 2026 49-industry vintage and the 12-industry fallback. Retrieved and inspected FRED's independent market-only fallback. The empirical analysis used only the industry returns.
- Ran an independent day-by-day reader and scalar forecast calculation for all 8,570 dates. All 25,710 thresholds matched the vectorized computation within 1e-12 decimal return. Maximum absolute difference observed across actual losses and forecasts was 4.16e-17. Independent breach totals matched the three primary totals.
- Ran 11 synthetic unit tests covering source sections/units/missing markers, malformed rows, duplicate or reversed dates, checksum failure, portfolio weights and loss sign, analytic thresholds, strict breach/tie convention, forward-data perturbation, insufficient history, the diversification identity and the bootstrap implementation. All passed.
- Estimated paired circular-block uncertainty at two block lengths. Repeated the archive run through the default source-download entry point and matched the frozen aggregate outputs.
- Runtime tested: Linux, Python 3.12.16, NumPy 2.3.5, pandas 2.2.3. The Windows launcher and instructions are supplied for native verification. No application, public site or GitHub release has been published.

## Reproducibility record

From the package root, run the normal entry point and the offline check on the same provider ZIP. The archive manifest contains the URL and full expected hash.

```
python -m unittest discover -s tests -v
python study.py
python compare_snapshot.py
python verify_archive.py path/to/49_Industry_Portfolios_daily_CSV.zip
```

Expected reference totals in the order rolling Gaussian / historical / EWMA Gaussian are **205 / 122 / 188**. Late source revisions can affect runs using the two rolling endpoints. Each newly acquired vintage should get a distinct audit and should never overwrite the archived benchmark.

## Phase I · Windows reproduction and portfolio controls

Alejandro reproduced the pinned Phase 0 benchmark on Windows. The terminal screenshot shows all 11 original tests passing, the archive checksum and aggregate comparisons passing, and 205 / 122 / 188 exceptions over 8,570 dates. The wrapped output table is normal.

The command-line study now accepts named industry weights. Five additional tests exercise name alignment, weights totaling one, missing returns, equal-weight regression, one-industry behavior and the weighted diversification ratio. The 16-test suite passed on Linux. The normal equal-industry CLI and scalar verification reproduced all Phase 0 benchmarks. A 60% Steel / 40% Mach input completed all three model forecasts on the same 8,570 development dates as a software check. The second research portfolio is still open for selection. The 2021–2024 outcomes remain unscored.

## Phase I-A · 2026-12-15 · Claude independent review

**Contributor:** Claude (Opus 5.5, in Claude Code on Alejandro's Windows machine).
**Baseline:** commit `f49f6c5`.

**Verified independently by Claude:**
- The 16-test suite passed on Windows with Python 3.12. This is the first Windows run of the 16-test suite; earlier records show 11 tests on Windows and 16 on Linux.
- The pinned archive was retrieved, and its SHA-256 matched.
- In memory, `run_study` reproduced `evidence/archive49` scores, diversification and score intervals to within 1e-8, including 205 / 122 / 188.

**Findings:**
- No correctness defects in the models, scoring or bootstrap. One latent defect: the bootstrap ignored nondefault confidence levels.
- One interpretive issue: the crisis-window correlation claims went beyond what the evidence supports.
- Recommended: formal backtests, a holdout lock, and a volatility-versus-correlation research question.

**Record:** [reviews/2026-12-15-claude-independent-review.md](reviews/2026-12-15-claude-independent-review.md).

**Response:** Alejandro and ChatGPT reviewed the findings and authorized Phase I-A. The decisions are D-001 to D-009 in [DECISIONS.md](DECISIONS.md).

## Phase I-A · 2026-12-15 · Engineering and validation milestone (implemented by Claude)

**What changed:**
- **Bootstrap fix.** `uncertainty.score_intervals` takes `confidence` and `baseline` arguments and validates them. Previously it silently scored at 99% against "Gaussian". The default output is byte-compatible with the frozen evidence. The shared pinball function `risk.quantile_loss` replaces duplicated code.
- **New `blackswan/backtests.py`:**
  - Kupiec, with exact binomial tails.
  - Christoffersen independence and conditional coverage.
  - Rolling 250-day Basel-style traffic light.
  - Explicit warnings for edge cases.
  - No new dependencies.
- **New `protocol/protocol.json`:** a draft of version 0.1.0 and `blackswan/protocol.py` for canonical hashing.
- **New `blackswan/holdout.py`:** an application-level lock that the scoring and backtest functions call.
- **`study.py`** additionally writes `backtests.csv` and `run_manifest.json`, which carries the protocol hash and the evaluated date range.
- **New `review_diagnostics.py`** and [reviews/phase1a_diagnostics.md](reviews/phase1a_diagnostics.md): a reproducible record for ChatGPT's review. Aggregate outputs are in `evidence/phase1a_diagnostics/`.
- **Documentation:**
  - New: AGENTS.md, CLAUDE.md, DECISIONS.md and SPECS_PHASE1B.md.
  - Updated: METHODS (corrected interpretation, backtests, holdout lock), ARCHITECTURE, README and TRACKER.

**How it was verified (Windows, Python 3.12):**
- 51 tests pass: the 16 originals plus 35 new.
- The new tests cover:
  - backtest statistics against hand calculations and independent formulations;
  - holdout refusal at every scoring entry point;
  - the path for authorizing a frozen protocol;
  - an end-to-end synthetic `run_study`, including proof that extreme 2021–2024 values cannot change development outputs;
  - nondefault confidence levels and baseline names.
- `study.py --input <pinned zip>` followed by `compare_snapshot.py` gave PASS.
- `verify_archive.py` gave PASS: 25,710 thresholds, maximum difference 4.16e-17, and 205 / 122 / 188.
- `git diff` shows no change under `evidence/archive49`, `current49` or `current12`.

**Self-correction:** in the review, the Forbes–Rigobon δ was taken from the portfolio's variance, which is partly circular. A volatility-only δ is now reported alongside it. Both remain indicative.

**Follow-up (2026-12-15):**
- The Phase I-A work was committed on branch `phase1a`.
- Product realignment, portfolios (Option B) and Phase I-B defaults B1–B11 were approved. They are recorded as D-010 to D-013, and in protocol draft 0.2.0 together with hypotheses H1–H3.
- Claude checked the industry definitions against French's `Siccodes49.txt`, and the portfolio names were corrected accordingly.
- No new portfolio analysis has been run.

## M2 and M3 · 2026-12-15 · Engine API and first functional prototype (implemented by Claude)

**M2: engine layer.**
- New `analytics.py`, `presets.py`, `industries.py` and `cache.py`. Every analytics function drops data after 2020 before computing anything.
- 13 new engine tests. They check:
  - presets against the protocol;
  - industry names against the pinned archive labels;
  - cache repair and tamper rejection;
  - forecast-frame equality with `run_study`;
  - risk contributions and drawdown against hand calculations;
  - adjacency of the replay windows;
  - a rolling-dependence point check;
  - the single-holding edge case;
  - that extreme 2021–2024 values do not change any output.

**M3: prototype.**
- A Streamlit app in `app/` with Portfolio, Risk Models, Crisis Replay and Dependence & Diversification pages, plus labelled placeholders for Monte Carlo (M4) and Model Intelligence (M5).
- The visual system uses the validated dark-mode reference palette:
  - each model keeps a fixed colour on every page;
  - status colours appear only with labels;
  - no dual-axis charts.
- Dependencies, approved in D-012: `streamlit==1.68.0` and `plotly==7.2.0`, in `requirements-app.txt` and installed in the local `.venv`. The core `requirements.txt` is unchanged.

**Verification (Windows, Python 3.12):**
- 65 tests pass in the app environment.
- The core environment passes 64, with the app smoke test skipped by design.
- The app smoke test renders all 7 views for 6 portfolio configurations with no exceptions.
- Manual browser check against the real pinned archive:
  - the 49-industry benchmark shows 205 / 122 / 188 breaches;
  - the GFC replay shows 20 / 16 / 5 breaches, a diversification ratio of 1.44 → 1.11 and correlation .51 → .82, all matching the frozen evidence;
  - the custom portfolio builder works.
- New concentrated-portfolio results were checked for exceptions only. No results were analysed or reported.

**Open items:**
- ChatGPT's review of the diagnostics (D-006).
- Phase I-B decisions B1–B8 were approved on 2026-12-15 (D-011). Implementation is M5.
- Approval of the concentrated portfolio.
- The protocol is still a draft and not frozen.
- No holdout result has been generated.

## M4 · 2026-12-15 · Monte Carlo scenario engine and page (implemented by Claude)

**Built:**
- `blackswan/montecarlo.py`.
- An app page, "Monte Carlo Scenarios", now in the main navigation.
- 24 engine tests plus a smoke test of stressed and validation runs.
- Design choices are recorded in D-014.

**Verification (Windows, Python 3.12):**
- 90 tests pass in the app environment. The core environment passes 90, with the 2 app smoke tests skipped.
- `compare_snapshot` passes, and the frozen evidence is unchanged.
- The browser check covered the 49-industry benchmark and Technology & Communications: stress on, validation on, methodology expanded. The server log shows no errors.

**Performance benchmark** (simulation only):

| Portfolio | 10,000 paths, up to 63 days | 50,000 paths, 63 days |
|---|---|---|
| 49 industries | ≤ 0.5 s | 1.6–2.8 s |
| 4 holdings | ≤ 0.05 s | ≤ 0.31 s |

- The 2-second target holds at the 10,000-path default; it does not hold at 50,000 paths for the 49-industry benchmark.
- Validation takes 9–17 s and runs only on request.

**Development-period validation** (equal-weight benchmark; 857 non-overlapping 10-day windows, 1987–2020; unreviewed, D-006):

| Level | Expected breaches | Gaussian | Student-t | Bootstrap | p |
|---|---|---|---|---|---|
| 95% | 42.85 | 43 | 43 | 43 | 0.98 |
| 99% | 8.57 | 23 | 24 | 16 | 4e-5 / 1e-5 / 0.023 |

- At 99%, every generator understates the risk of 10-day losses.
- The historical block bootstrap understates it least.
- This is a development-period finding, not out-of-sample evidence.
- Concentrated portfolios were checked for rendering only; their results were not analysed.

**Correction made during development:** the first centering rule fixed the median log return per industry. That produced a spurious positive drift for diversified rebalanced portfolios, which was replaced by expected-return centering (D-014 §6). The positive median that remains under historical replay comes from negative skew in the data (log skew of −1.7 in 2019–2020) and is explained in the page.

### M4 joint-review revisions · 2026-12-15
- **Centering claim corrected (D-014 §6).** All generators share the same log-return mean and covariance. That equals the assumed expected return exactly only under Normal, approximately under Historical replay, and not at all under Fat tails, where the expected simple return is infinite and R acts as a normal-equivalent location. The code was already consistent; the documentation and interface overstated it. The interface text, docstrings and decision record are corrected. A new test checks the common log mean for every generator.
- **Stress** is stated to act on the covariance of daily log returns (D-014 §10).
- **Tail attribution** is tested to sum exactly to the average tail loss under both rebalancing rules (D-014 §11).
- **Validation qualification.** Validation now also reports Christoffersen independence. Benchmark, 95%: 43 breaches against 42.85 expected (coverage p = 0.98), with independence p = 0.08 (Normal), 0.08 (Fat tails) and 0.23 (Historical replay). That is good unconditional coverage only, with weak signs of clustering for the parametric generators; it is not proof of forecasting accuracy. At 99%, independence p ranges from 0.15 to 0.30, with too few breaches to judge clustering.
- **Interface:** the x-axis now reads "Trading days from scenario start". Other design items are recorded in `docs/DESIGN_BACKLOG.md`, deferred.

## M5 · 2026-12-15 · Model Intelligence (implemented by Claude under the extended authorization)

**Built:**
- `blackswan/intelligence.py`, `app/views/intelligence.py` (in the main navigation; the "In development" section and its placeholder were removed), and `phase1b_study.py` with aggregate outputs in `evidence/phase1b_development/`.
- 16 engine tests. The design is recorded in D-015, committed before any real-data result was computed (commit 7491999).

**Verification:**
- 109 tests pass in the app environment; the core environment passes 109 with the 2 app smoke tests skipped.
- `compare_snapshot` and `verify_archive` pass (205 / 122 / 188), and the frozen evidence is unchanged.
- The M5 evidence contains no dates after 2020.
- Identity anchors: V0C0 and V1C1 equal the Phase 0 rolling Gaussian and EWMA Gaussian to 4e-17 on the real archive.
- The browser check shows no server errors.
- Performance: a full six-model set takes 0.7 s for the 49-industry benchmark; a cold page load takes about 5 s.

**Development-period results** (1987–2020, 8,570 days; independently unreviewed, D-006; not out-of-sample):
- **H1 supported.** Technology & Communications V − C = 0.98 bp, 97.5% interval 0.47 to 1.67. It holds with 60-day blocks.
- **H2 supported, but fragile.** C/T is larger for the benchmark by 0.065 (97.5% interval 0.005 to 0.137). With 60-day blocks the result is **inconclusive** (−0.0006 to 0.167).
- **H3 reported.** Financials V − C = 1.52 bp, 95% interval 0.77 to 2.54: above zero.
- **The interaction I is negative for every portfolio:** the volatility and correlation updates overlap.
- **99% VaR breach ratios.** The rolling Gaussian runs 2.1–2.5× and FHS 0.97–1.02× (best calibrated); FHS breaches still cluster for the benchmark (independence p = 0.0097) and Financials (p = 0.0003).
- **By ex-ante condition** (exploratory): slow models run 0.6–0.7× in calm conditions and 6.5–7.4× in turbulent ones; the EWMA Gaussian runs 2.3–2.6× in calm conditions (the volatility-only cell 1.6–2.2×).
- **97.5% ES.** On breach days, losses average 1.22–1.32× the Gaussian ES but 0.99–1.03× the FHS ES. FHS is the only model not rejected by McNeil–Frey (p 0.07–0.16).
- **M4 correction** (D-014 §2, commit f56989a): the bootstrap stress map was order-dependent (Cholesky). It is replaced by the order-invariant optimal-transport map.

## Review corrections r1 · 2026-12-16 · after ChatGPT's independent M1–M5 review (implemented by Claude)

**Context:**
- ChatGPT reviewed snapshot `c21ea1d` and gave conditional acceptance ([review](reviews/2026-12-16-chatgpt-m4-m5-review.md)).
- Claude checked every finding and proposed a bounded plan ([response and plan](reviews/2026-12-16-claude-response-and-correction-plan.md)).
- Alejandro approved the plan, positions R1–R7, D-016 and the population-covariance change.
- Records: DECISIONS D-016, the D-006 addendum, D-014 items 12–15 and D-015 items 6–10.

**Changed:**
- Holdout lock and input validation at every scoring entry point; a missing forecast now raises an error.
- `model_set` must cover every development date, and its `window` argument reaches FHS.
- 97.5% Historical/FHS VaR rank 488 (D-016); FZ0 refuses incoherent pairs.
- McNeil–Frey p-value convention (1 + k)/(B + 1).
- H2 gate ordering and denominator diagnostics.
- Monte Carlo: population covariance; exact PSD roots; achieved-covariance check that refuses rather than approximates; settings and overflow validation; warm-up guard in validation.
- Wording on both pages and in the README, METHODS and Methodology page; a correction note in the Phase I-A diagnostics record.
- Protocol 0.3.0-draft (not frozen) with a test binding its Phase I-B settings to the code.

**Verification (Claude):**
- 125 tests pass in the app environment; the core environment passes 125 with the 2 app smoke tests skipped.
- `compare_snapshot` and `verify_archive` pass (205 / 122 / 188).
- Frozen evidence and the original M5 evidence are unchanged.
- The browser check of both pages shows no server errors.

**Evidence:** revised outputs are in `evidence/phase1b_development_r1/`, with every changed figure listed in `differences_vs_original.csv`. Monte Carlo before/after figures are in `evidence/m4_correction_r1/`.

**What changed in the results:**
- **Unchanged:** every 99% figure, the contrasts, H1–H3, the reliability tables and the breach anatomy.
- **Changed, not negligible: the 97.5% Historical and FHS breach counts,** which rise by 12–20 per portfolio (for example benchmark Historical 242 → 262, FHS 204 → 216).
  - The cause is the one-rank change.
  - It carries a disclosed bias: for independent data, rank 488 of 500 is exceeded 2.59% of the time, not 2.5%.
  - Historical's 97.5% coverage p-value falls (benchmark 0.060 → 0.0014).
  - McNeil–Frey for FHS rises (benchmark 0.12 → 0.30, Tech & Comms 0.16 → 0.50).
  - FZ0 rankings are unchanged.
- **Monte Carlo:** about −0.09% in Normal and Fat-tails figures (covariance convention); under 0.01% for historical replay.
  - At 100% breakdown, Normal and Fat tails move by up to about 2 Monte Carlo standard errors, because the draws are re-mapped by the exact square root.
  - Validation: Fat tails has one more 95% breach (43 → 44 of 857); all other counts are unchanged.
- **Independent check:** ChatGPT accepted r1 on 2026-12-16 ([r1 check](reviews/2026-12-16-chatgpt-r1-check.md)).
  - It reran the core suite (123 passed, 2 app tests skipped) and verified the manifest hashes and the 99% cell-by-cell invariance.
  - It tested the holdout lock on all six scoring entry points and the Monte Carlo factors (errors ≤ 1.1e-14).
  - It confirmed that both counterexamples are now refused.
  - It recalculated the Kupiec p-values.
  - It did not regenerate real-data results: the raw data are not redistributable.
- **Decision (Alejandro, 2026-12-16):** D-016 retained, r1 committed, **M4 and M5 closed.**
- **Carried to M6** (not blocking):
  - refusals in the comparison panels must be shown gracefully;
  - the p-value floor is labelled "0.00025 (resampling floor)".

## M6 design agreed · 2026-12-16
- **Process:**
  - Six mockups in three visual directions.
  - A luxury concept from ChatGPT.
  - Claude's interpretation, "Nocturne", and its refinement to 1.0.
  - All on a private design canvas: https://claude.ai/artifact/H6ogtpKLRzzyjicf1Tg2mR.
- **Approved** by Alejandro and ChatGPT as D-017:
  - Nocturne 1.0 and the geometric swan mark;
  - React + FastAPI;
  - the tail lens;
  - simulation intervals, subject to review.
- **Specification:** [DESIGN_SPEC.md](DESIGN_SPEC.md).
- **Evidence check during the design** (Claude): the Overview sentence "FHS within its reference intervals in every condition" holds for equal-weight 49 only. For Tech & Comms and Financials & RE the calm-market interval excludes 1×. Findings are therefore generated per portfolio, under tested conditions.

## M6 build, first working version · 2026-12-16 (Claude; uncommitted at the time of writing)
- **Installed:** Node.js 26.15 LTS (winget); fastapi 0.168.1, uvicorn 0.57.0 and httpx 0.29.0 in `.venv`, pinned in `requirements-app.txt` per D-017. Front-end packages as listed in `web/package.json`.
- **New `blackswan/sampling.py`:** order-statistic VaR interval and Wilson pointwise tail bands. 7 tests, including a frequentist coverage check (1,500 repetitions on a known quantile). Pending ChatGPT's methodological review (D-017). Existing engine files are unchanged.
- **New `api/`:**
  - Endpoints: meta, overview, reliability, diversification, scenario and the generator strip.
  - Every payload is labelled observed or hypothetical. Refusals are structured. Findings are generated per portfolio.
  - 8 tests: no reserved dates in any payload, no date parameters, M4 figures reproduced, a deterministic settings key, refusals, and the findings conditions for all three registered portfolios.
- **New `web/`:** the four workspaces, the methodology drawer, hand-built SVG charts (distribution, tail lens, condition intervals, anatomy, rolling series), live scenarios with a 250 ms debounce and stale-response discarding, and the sticky portfolio context bar.
- **Verified by Claude in the browser preview:**
  - Figures match the committed evidence and M4 ($171,300 → $272,800; Historical replay 26.6% → 40.7%; condition ratios as committed).
  - After five rapid slider changes, the screen showed the final settings' figures.
  - At 375 px there is no horizontal overflow.
  - The drawer takes focus and closes on Escape.
- **Test suite:** 140 tests pass in `.venv`; the core environment also passes, with the API tests skipped. The baseline engine and evidence are untouched.
- **Not yet done:**
  - a custom-portfolio builder in the new interface (the API already validates custom weights);
  - screen-reader testing with a real assistive technology;
  - Instrument Serif rendering, which was confirmed only in the Claude preview.

## M6 review corrections and local release candidate · 2026-12-16 (Claude)
- **Review:** ChatGPT conditionally approved the M6 package. All six corrections are implemented: see [reviews/2026-12-16-chatgpt-m6-review.md](reviews/2026-12-16-chatgpt-m6-review.md) and D-018.
- **Security:** the directory traversal in the front-end fallback is fixed and covered by regression tests on an isolated tree. The live server was also checked with raw paths. The generator endpoint now refuses invalid windows with a structured error instead of HTTP 500.
- **Tests:** 148 pass in `.venv`; the core environment passes with 18 skipped. Baselines 205/122/188 are unchanged.
- **Launch:** added `start-blackswan.ps1`.

## M6 corrections re-checked · 2026-12-16
- **ChatGPT** approved all five correction items within the local-release scope. Its checks were a source review, synthetic tests and security tests.
- **Claude** has reproduced the real-data figures; nobody else has.
- **Records updated:** the review record, D-018, the app's verification text, and the `sampling.py` status line.
- **Demo guide** committed (`c12f198`).

## Release path approved (D-019) · 2026-12-16
- **Tag and branch:** `v0.6.0-rc1` marks the working release; work continues on `release-prep`.
- **Next:** Stage 1 (holdout scoring script with a development-period dry run; no holdout access) and Stage 2 (synthetic mode, independent of real data and evidence).

## Stage 1 and Stage 2 preparation · 2026-12-16 (Claude; awaiting review)
Status: implemented and tested by Claude; independently unreviewed (D-006). Not committed. The holdout was not accessed.
- **Engine:** `model_set` and the scoring functions take an optional target period and a holdout authorization. The defaults are unchanged; rerunning `phase1b_study.py` reproduced every committed `phase1b_development_r1` output byte for byte. The one exception is `differences_vs_original.csv`, which the current script no longer writes. The baselines 205/122/188 are unchanged.
- **Protocol 0.4.0-draft:** adds a `holdout_analysis` section for review: scope, run-once rule, replication rule ("contradict, never confirm"), power statement and outputs. It is not frozen. The scope is Claude's proposal and needs a line-by-line check before R3.
- **`holdout_study.py`:**
  - The default run is a dry run on a 2017–2020 stand-in window, using data truncated at 2020. Its output goes to `runs/` (git-ignored) and is not evidence.
  - `--confirm` calls `holdout.authorize` before any data is read, and refuses under the draft protocol. A test checks that the loaders are never called.
  - The dry run completed on the real archive: 1,007 days and three portfolios. Every analysis was written.
- **Synthetic mode** (`BLACKSWAN_DATA=synthetic`, `start-blackswan.ps1 -Synthetic`):
  - `blackswan/synthetic.py` uses hand-set parameters and imports only NumPy and pandas.
  - It labels 49 neutral sectors and offers three synthetic portfolios.
  - Named crisis windows, episode shading and real hypotheses are not offered.
  - Every screen shows a "Synthetic data" band, and every payload carries `data_mode`.
  - A subprocess test blocks the real loaders and any file read under `data/` or `evidence/`; every endpoint still answers.
  - Checked in the browser.
- **Tests:** 166 pass in `.venv`; the core environment passes with 23 skipped.

## Stage 1 and 2 review corrections and freeze candidate · 2026-12-16 (Claude; awaiting re-check)
- **Review:** ChatGPT reviewed the draft and approved committing it (`1226a35`). It requested five corrections; all are implemented. See [reviews/2026-12-16-chatgpt-stage12-review.md](reviews/2026-12-16-chatgpt-stage12-review.md).
- **Protocol:** `1.0.0-rc1` (draft), hash `c6d68958…48cb`.
- **Tests:** 175 pass in four setups, including a simulated CI run with no data and no network.
- **Evidence:** the development evidence is reproduced byte for byte. The dry run is complete.
- **Not done:** the holdout was not accessed or scored, and the protocol is not frozen.

## Protocol frozen at 1.0.0 · 2026-12-16 (D-020)
- **Before the freeze:** the corrections were committed (`15d0306`) after ChatGPT approved the freeze candidate.
- **Frozen protocol:** canonical SHA-256 `91d3f150…bc17`, recorded in `protocol/FROZEN_SHA256`. Only the four freeze fields changed from the reviewed candidate.
- **Tests:** 175 pass in `.venv` (default synthetic and real) and in the core environment.
- **Holdout:** still unscored. It awaits Alejandro's separate authorization.

## Nocturne Desk: refinement and pre-publication corrections · 2026-12-17 (Claude)
- **Refinement** (`f5cc6c5`, approved by Alejandro after ChatGPT verified the review package): portfolio builder, wide layouts, exploration features, larger Stress Lab controls and familiar synthetic industry names (D-021).
- **Corrections from ChatGPT's hands-on review** (D-022): exact histogram readouts with approximation and bound markers; explicit stale and refused labelling in every workspace; overflow-safe custom weights; the illustrative-names disclosure in the Builder.
- **Checks:** 177 tests pass in synthetic mode (13 skipped) and real mode. The readout logic matched direct path counts in 319 checks. Browser checks covered a simulated refusal, the Keep block, the readouts and all five workspaces at phone width with no horizontal overflow. Version 1.0.0.

## Published, and a live version in the browser · 2026-12-17 (Claude)
- **Published** v1.0.0 to GitHub as a fresh single-commit history (private development history kept locally), authorised by Alejandro after ChatGPT closed the technical review.
- **README:** download step, and instructions for Windows, macOS/Linux and Docker. CI builds the container and checks it serves synthetic data.
- **Live version** (D-023): https://apariona.github.io/Portfolio-Risk-Modeling-Analytics-/ runs the same Python engine in the browser with Pyodide. A CI check compares it with the native server on 19 requests: identical status codes, structure, strings and counts; largest floating-point difference 7.2e-8 relative.

