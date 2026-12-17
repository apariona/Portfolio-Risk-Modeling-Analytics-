# ChatGPT review of Stage 1 and Stage 2, and the freeze candidate

**Review.** ChatGPT independently reviewed the Stage 1 and Stage 2 draft (commit `1226a35`) on 2026-12-16. Its checks were:
- the 18 new tests;
- chronological forecasting;
- the authorization safeguards;
- synthetic-mode operation.

It approved the draft for commit and asked for five corrections before the joint freeze.

**Status of the corrections.** Implemented and tested by Claude. Independently unreviewed (D-006); awaiting ChatGPT's re-check and joint approval. Uncommitted. The holdout was not accessed.

| # | Requested | Implemented | Tests |
|---|---|---|---|
| 1 | One-run safeguard: canonical location, atomic run-start marker before data, dry runs never overwrite holdout evidence | **Canonical location:** the authorized run writes only to `evidence/holdout_2021_2024/`, and `--output` is refused.<br>**Order:** (1) `authorize`; (2) the run refuses if the folder holds any file, then creates `RUN_STARTED.json` with `O_CREAT \| O_EXCL`; (3) only then is the source read.<br>**Failed runs** keep the marker.<br>**Dry runs** refuse every folder inside `evidence/`. | `LockTests`: refusal before data and before the marker; `--output` refused; marker present when the loader is called; second run refused without reading data; exclusive creation; dry-run paths, including `runs/../evidence/...` |
| 2 | Reconcile with the protocol's backtesting requirements; keep the H2 denominator diagnostics; specify the nonfinite ratio-draw rule without discarding draws or changing the hypothesis | **`var99_backtests.csv`** covers every item in `scoring`: count and rate, adjacent pairs (n11), Kupiec LR with exact binomial tails, Christoffersen independence and conditional coverage, and the traffic-light summary. It uses the existing `backtests.backtest_table`.<br>**Kept from the development study:** `es975_coherence.csv` and `h2_denominator_diagnostics.csv`.<br>**New: `h2_ratio_draws.csv`**, which counts finite, ±infinite and undefined draws.<br>**Rule `h2_nonfinite_draws`:** all draws are kept; infinite draws are ordered at the extremes; undefined (NaN) draws make H2 "not evaluable (k undefined ratio draws)". With finite draws the code path is unchanged. | `NonfiniteDrawTests`: finite draws match numpy exactly; infinite draws are kept and ordered; undefined draws make H2 not evaluable. `test_backtests_cover_the_protocol_scoring_section` |
| 3 | The holdout can never be presented as confirmatory through `outcome` | **Columns:** holdout hypothesis files drop `outcome` and carry `interval_direction` (above 0, below 0, includes 0, or not evaluable) and `replication`. An unrecognized outcome raises an error.<br>**Wording:** the word "supported" never appears.<br>**Protocol:** `reporting_columns` records the rule. | `ReportingTests`; `test_hypotheses_are_never_confirmatory` |
| 4 | Tests compatible with the frozen protocol and synthetic CI | **Status-independent:** the draft-refusal tests use a temporary draft copy. A new consistency test requires that no `FROZEN_SHA256` exists while the protocol is a draft, and that a frozen protocol matches its record.<br>**Real-data API regression tests** run only with `BLACKSWAN_DATA=real` and a cached archive, so CI never downloads.<br>**Data-free tests** (traversal, finding rules) need only FastAPI. | Suite run four ways, below |
| 5 | Synthetic by default for public presentation; conspicuous labels; no real evidence in synthetic results | **Default:** `BLACKSWAN_DATA` defaults to `synthetic`. `start-blackswan.ps1` takes `-RealData` to opt in; the `blackswan-m6` preview config sets real data explicitly.<br>**Labels** are unchanged: a sticky band on every screen, a footer notice, `data_mode` in every payload.<br>**Independence probe:** now also blocks `load_presets`, the protocol's real portfolio weights.<br>**Docs:** README and DEMO updated. | `test_synthetic_mode_is_the_default` (fresh process, variable unset); `IndependenceTests` |

## Verification (Claude, 2026-12-16)

**Test suite: 175 tests**

| Setup | Result |
|---|---|
| `.venv`, default synthetic mode | OK, 13 skipped |
| `.venv`, `BLACKSWAN_DATA=real` | OK, nothing skipped |
| Core `py -3.12` | OK, 23 skipped |
| Simulated CI: a clean copy of the tracked files, no `data/`, network blocked by a dead proxy | OK, 15 skipped; no `data/` folder was created |

**Development evidence.** Rerunning `phase1b_study.py` after the H2 change reproduced all 10 committed `phase1b_development_r1` CSVs byte for byte. Baselines 205/122/188 unchanged.

**Dry run on the freeze candidate** (2017-01-03 to 2020-12-31, 1,007 days, data truncated at 2020-12-31; not evidence):
- **Files:** all 13 output files written.
- **ES coherence:** 0 incoherent ES pairs.
- **H2 ratio draws:** 4,000 of 4,000 finite at both block lengths.
- **Hypotheses:**
  - H1: interval includes 0 → "not contradicted (the holdout cannot confirm)".
  - H2: not evaluable (a T interval includes 0).
  - H3: reported.
- **Backtests:** for equal_49 under Gaussian, 36 exceptions, n11 = 5, conditional-coverage p < 0.0001, and 63% of rolling windows in the red zone. The stand-in window contains the 2020 shock, so these figures say nothing about the holdout.

## Freeze candidate
- **Protocol:** `protocol/protocol.json`, version `1.0.0-rc1`, status `draft`. Canonical SHA-256 of the candidate: `c6d689588f01befb6ee84ebc46f9dbadf9bb94864b1f30fe4d3d7b871ba948cb`.
- **Freezing (joint gate R3)** changes `status` to `frozen`, `protocol_version` to `1.0.0`, and `note`. The canonical hash of the frozen file is computed at that step and written to `protocol/FROZEN_SHA256` in the same commit. Only after that commit can `holdout_study.py --confirm <hash>` run, once.
- **Still open:** Claude's holdout scope was proposed and checked against `scoring`, `hypotheses`, `models` and `conditions`. ChatGPT and Alejandro should confirm it line by line before the freeze.
