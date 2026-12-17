# Black Swan — Independent Technical & Research Review (Claude)

> **Record status.** This is the review Claude delivered on 2026-12-15 against commit `f49f6c5`, kept verbatim for continuity. Alejandro and ChatGPT's responses are recorded in [DECISIONS.md](../DECISIONS.md) (D-001 to D-008). Two points have since been refined in [phase1a_diagnostics.md](phase1a_diagnostics.md):
> - The Forbes–Rigobon δ taken from the portfolio's variance is partly circular.
> - The diagnostics are still awaiting ChatGPT's independent review.

## Context
Alejandro asked for a read-only review of the repository at baseline `f49f6c5`, written for both collaborators: Alejandro and ChatGPT. It covers mathematical, research, engineering, originality and commercial questions, and it recommends the next milestone. I modified no project files. The 2021–2024 holdout was neither loaded for scoring nor analysed.

---

## 1. Executive verdict
- **The engineering and code are correct and unusually careful for this stage.** I found no correctness bugs in the risk models, the scoring or the bootstrap. Timing has no look-ahead, and I reproduced the headline results exactly.
- **The research is not yet interesting.** The findings so far restate textbook results. Equal-weight Gaussian VaR under-covers, historical simulation is more conservative, and EWMA adapts faster. All of this has been known since the late 1990s.
- **The project's headline question is not answered by its analysis.** The README asks: *"what happens to diversification on those days"* (that is, on breach days). The code instead measures diversification over four crisis windows picked with hindsight. It never conditions on breaches.
- **The crisis-correlation interpretation is fragile.** The "correlation spike" is not robust to the well-known heteroskedasticity bias in conditional correlations (Forbes & Rigobon, 2002); details are in §3.
- **Recommendation:** pause the dashboard. Do a short research-hardening milestone first: formal backtests, a code-level holdout lock, and a reframed question about whether volatility or correlation causes VaR failures. **The model set must be frozen before the holdout is scored, so this decision cannot wait.**

## 2. Independently verified status
| Item | Status |
|---|---|
| Git: branch `master`, clean tree, one commit `f49f6c5` | **Verified** |
| `py -3.12 -m unittest discover -s tests -v` → 16/16 pass (Windows, 0.54 s) | **Verified** (first Windows run of the 16-test suite; LOG records the 16-test run on Linux only) |
| Pinned archive downloaded in memory; SHA-256 `18c29af8…` matches | **Verified** |
| `run_study` output matches `evidence/archive49/{scores,diversification,score_intervals}.csv` within 1e-8, including 205/122/188 | **Verified** (in memory, nothing written to `runs/`) |
| Quantile loss recomputed with an independent formula (5.0777 / 4.6829 / 3.8346 bp) | **Verified** |
| Hand check of the code: rank `ceil(501·0.99)=496`, EWMA weight ordering, window alignment, strict-breach rule | **Verified by reading** (`risk.py:54-68`) |
| `verify_archive.py` scalar cross-check (25,710 thresholds) | Documented, **not re-run by me** (it needs the ZIP on disk) |
| `current49` / `current12` vintage results, FRED fallback | Documented only, **not reproduced** |
| Windows `check_windows.cmd` PASS | Documented (Alejandro's screenshot), not re-run |

## 3. Mathematical & statistical assessment
**Correct:**
- Loss sign is handled correctly.
- Zero-mean Gaussian VaR = z·RMS is correct.
- The historical-simulation order statistic is correct.
- EWMA (λ=0.94, normalized, truncated at 500 days) is correct; the truncation error is ≈0.94⁵⁰⁰, which is negligible.
- The pinball/quantile loss is correct and is a proper scoring rule for VaR.
- The paired circular block bootstrap is correct, and its test checks it against explicit resampling.
- The diversification ratio and mean pair correlation are correct.
- The no-look-ahead test (`test_study.py:62`) is well designed.

**New diagnostics I computed on the 1987–2020 development period only:**

| Model | Breaches | Kupiec unconditional-coverage LR (p) | P(breach \| breach yesterday) | Christoffersen independence LR (p) | Mean loss ÷ VaR on breach days |
|---|---|---|---|---|---|
| Rolling Gaussian | 205 | 120.7 (≈0) | 0.117 | 41.8 (1e-10) | 1.50 |
| Historical sim. | 122 | 13.7 (2e-4) | 0.074 | 16.0 (6e-5) | 1.44 |
| EWMA Gaussian | 188 | 92.0 (≈0) | 0.069 | 13.0 (3e-4) | 1.38 |

- **All three models fail both coverage and independence.** Historical simulation is not "close to target" in any statistical sense. Losses on breach days average about 1.4–1.5× the threshold, which is a strong argument for adding Expected Shortfall (ES).
- **EWMA minus historical-simulation quantile-loss gap = −0.85 bp.** The repo never tests this pair directly; it is stated as a limitation in METHODS.md:41.
- **Forbes–Rigobon check on the crisis correlations.** This is a crude one-factor approximation, with δ taken from the portfolio's own variance ratio.

  | Episode | Correlation before → during | Variance ratio | Adjusted "during" correlation |
  |---|---|---|---|
  | GFC (2008) | .51 → .82 | ×10.9 | ≈ .40 |
  | COVID (2020) | .43 → .82 | ×52 | ≈ .19 |
  | Oct 1987 | .68 → .86 | ×29 | ≈ .30 |

  - **The adjustment does not make the loss of diversification any less real for the holder.** Realized diversification really did collapse.
  - **It does change the interpretation.** Much of the "spike" may be volatility scaling of a stable factor structure, not a structural break in correlation.
  - **That distinction is testable, and it is the best research question available** (§8).

## 4. Engineering assessment
**Strengths:**
- Small, pure-function modules.
- Strict parser validation.
- Checksum-pinned data.
- A separate scalar verifier.
- A frozen-evidence regression check (`compare_snapshot.py`).
- Pinned dependencies.
- Data licensing is respected: no raw data in Git, and `.gitignore` covers `*.zip`, `data/` and `runs/`.

**Weaknesses:**
- **E1 (latent bug).** `uncertainty.py:5,13` hard-codes `CONFIDENCE` from `risk.py`. Meanwhile `forecasts()` and `score()` take `confidence` as a parameter. A future 97.5% or 95% run would silently score the bootstrap at 99%. The baseline name `"Gaussian"` is hard-coded the same way.
- **E2.** The holdout lock is procedural only. `END` is a constant, and nothing in the code stops anyone from scoring 2021+. Nor is a frozen protocol bound to a hash: the dated config in TRACKER item 2 has not been created.
- **E3.** There is no integration test of `run_study` on a synthetic panel. Untested parts include the matched-window logic (`risk.py:115-118`), the period masks and the CLI. `compare_snapshot.py` covers only the default portfolio and uses relative paths.
- **E4.** Every run re-downloads the data. ARCHITECTURE.md calls for a cache keyed by hash, but none exists. There is no retry logic, and `ingest` errors surface as raw tracebacks (`study.py:32`).
- **E5.** Configuration is a set of module globals: `WINDOW`, `DECAY`, `PERIODS`, `START`/`END`. Replay periods and evaluation periods are mixed in one dictionary. This will not scale to a dashboard with multiple portfolios and models.
- **E6.** The documentation has drift and redundancy:
  - ARCHITECTURE.md has a "Codex workflow" section that is out of date.
  - README says the 16-test suite was verified on Linux only.
  - METHODS.md and the PDF repeat the same numbers in several places.
  - There is no decision record (ADR) or learning guide yet.

## 5. Critical correctness issues
**None in code.** One **critical interpretation issue** (methodological, not a bug):
- **C1. The headline question is not what the analysis answers.** The README and charter frame the study around diversification on breach days. The evidence is window-based, with episodes chosen ex post. And the correlation comparison has not been adjusted for volatility conditioning.
- **Correction:** either reword the claim, or add breach-conditioned, ex-ante analysis (§8). In the meantime, the PDF's "In late 2008, even 49 industries moved together" is acceptable as a description, but it should not be presented as evidence that correlation broke down.

## 6. Non-critical concerns
- **M1.** The holdout covers about 1,000 days, so roughly 10 breaches are expected at 99%. It has very little power for coverage tests. Pre-register what will be reported, and do not declare a "winner" from it.
- **M2.** Episode boundaries and their before-windows were chosen with hindsight. For example, the dot-com before-window contains 1998. This is already acknowledged in the docs; keep these episodes illustrative only.
- **M3.** λ=0.94, a 500-day window and 99% are conventional choices, which is good. But their pre-specification is only asserted, not evidenced. Record them in the frozen configuration.
- **M4.** The equal-weight 49-industry portfolio is close to the market portfolio. Its results therefore largely replicate market-index VaR studies. A second, concentrated portfolio is where industry-level structure starts to matter.
- **M5.** The data come from a reconstructed later vintage, not point-in-time data. This is acknowledged and acceptable.
- **M6.** The independence of `verify_archive.py` is partial. It uses its own reader and loop, but it shares `ingest` and the equal-weight assumption.

## 7. Originality & commercial relevance
- **Already established knowledge:**
  - the three-model ranking;
  - "Gaussian VaR under-covers";
  - "coverage and quantile loss can rank models differently";
  - "correlations rise in crashes".

  The prior work is well known: Hull & White on filtered historical simulation; Pritsker 2006 on historical simulation; Longin & Solnik 2001; Chua, Kritzman & Page 2009; Page & Panariello 2018.
- **Worth pursuing:** the conflict between ranking by coverage and ranking by quantile loss is a genuine decision problem for risk committees. Another candidate is **attributing VaR failures to volatility versus correlation**, done ex ante, walk-forward and with proper scoring.
- **Commercial relevance is real.**
  - VaR backtesting at 99% under the Basel traffic-light framework and the FRTB desk-level rules is daily work at banks.
  - FRTB's move to 97.5% ES makes ES backtesting relevant.
  - A question like "Would a correlation-aware model have warned you, or only a volatility-aware one?" speaks directly to model-risk management (SR 11-7 style validation).
- **What would impress experienced reviewers:** the Basel traffic-light zones, ES, and a clear and honest attribution result. Dashboard polish would not.

## 8. Promising research directions (ranked)
1. **Volatility vs correlation attribution of VaR failure (recommended core).**
   - Add two ex-ante, walk-forward portfolio VaRs built from the industry level:
     - **(a)** per-industry EWMA volatilities with a correlation matrix frozen over 500 days (constant correlation);
     - **(b)** a full EWMA covariance matrix (correlation updated).
   - The existing portfolio-level EWMA forecast is the benchmark.
   - Score the breaches and quantile-loss gaps, conditioning on stress. This directly answers the README's question and the Forbes–Rigobon point.
   - No matrix inversion is needed, and the cost is O(49²) per day.
2. **Filtered historical simulation (FHS) plus ES.** The data show EWMA's adaptivity and historical simulation's tails each helping separately; FHS combines them. Use joint VaR/ES scoring (the Fissler–Ziegel class) and the Acerbi–Székely ES backtest. Both should go into the **frozen model set before the holdout is scored**, or they can never be evaluated out of sample.
3. **Formal backtests as standard output:** Kupiec, Christoffersen, and rolling 250-day Basel traffic-light zones.
4. **Concentrated second portfolio** (e.g., a cyclical/manufacturing sleeve). Attribution is likely to differ from the near-market benchmark, which is where an interesting finding could appear.
5. (Phase II) Multi-day horizons through a block bootstrap of whole cross-sections; regime-conditional evaluation.

## 9. Recommended next milestone — "Phase I-A: Research hardening & protocol freeze"
Recommended order: correctness and freeze first, then models, then the dashboard (Phase I-B), then a single holdout scoring.
1. **Engineering fixes.**
   - Pass `confidence` and the baseline model name through `score_intervals` (E1).
   - Add a frozen `protocol.json`: models, window, λ, confidence, portfolios, seed, periods. Record its hash in the outputs.
   - Add a code-level holdout guard. It refuses dates after 2020 unless an explicit `--holdout` flag is given and the config hash matches the frozen one (E2).
   - Add an integration test on a synthetic panel (E3).
   - Optionally add a local cache keyed by hash (E4).
2. **Backtests module:** Kupiec, Christoffersen and Basel traffic light, with tests checked against hand-computed values.
3. **Model additions (needs collaborative approval; this changes the methodology):** constant-correlation EWMA, full EWMA covariance, FHS, and ES with its scoring. Each must reproduce existing values where they should coincide. For example, full EWMA covariance projected onto the portfolio weights must equal the existing portfolio-level EWMA exactly; that makes a good regression test.
4. **Breach-conditioned diversification analysis** to answer the headline question, plus a rewording of the README and PDF claims.
5. **Documentation:**
   - a `docs/DECISIONS.md` decision record;
   - a LOG entry;
   - a short learning-guide section covering Kupiec, Christoffersen, FHS, ES and Forbes–Rigobon.

The baseline regression must stay intact: 205/122/188 and all of the `evidence/` files unchanged.

## 10. Effort & acceptance criteria
- **AI effort:** about 1–2 sessions for steps 1–2, and about 2 sessions for steps 3–4.
- **Alejandro's effort:** about 3–4 hours (review, learning checkpoints, decisions). It replaces part of TRACKER item 3 ("Validate the forecast engine") and fits within the 15-hour budget, provided the dashboard is kept narrow.

**Acceptance:**
- All existing tests pass, and `compare_snapshot` still passes against the frozen evidence.
- The new tests cover:
  - backtest statistics against hand values (for example, the Kupiec LR for x=205, n=8570 is 120.7);
  - the identity *full EWMA covariance → portfolio-level EWMA*;
  - FHS on a synthetic series;
  - the holdout guard refusing to run.
- `protocol.json` is committed, and its hash appears in the outputs.
- No output contains post-2020 dates.
- The README and PDF claims are reconciled with the evidence.

## 11. Decisions requiring collaborative discussion
1. Adopt the volatility-vs-correlation attribution as the project's central research question, replacing the current framing?
2. Freeze FHS and ES into the holdout model set now, or leave them for after the holdout (in which case they can only ever be evaluated in-sample)?
3. Delay the dashboard until Phase I-A is done? I recommend yes.
4. Choose the second (concentrated) portfolio and record its rationale before seeing any of its results. This decision is Alejandro's.
5. Reword the crisis-correlation claims (README, PDF page 2) now, or wait for the attribution result?
6. Should ChatGPT independently review the Forbes–Rigobon and Kupiec/Christoffersen numbers above? That would be a good cross-check, since they are my unreviewed computations.

## Verification (for the implementation phase, once approved)
- `py -3.12 -m unittest discover -s tests -v`
- `py -3.12 study.py` then `py -3.12 compare_snapshot.py` (baseline unchanged)
- `py -3.12 verify_archive.py <zip>`
- A new test asserts that the holdout guard raises an error without the flag.
