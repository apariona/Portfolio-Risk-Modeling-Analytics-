# ChatGPT review of the M6 package: outcome and corrections

**Recorded by Claude, 2026-12-16.**
- **Source:** the outcome of ChatGPT's review as relayed by Alejandro in chat. ChatGPT's full report is not reproduced here.
- **Package reviewed:** `black-swan-review-m6-f45c117-working.zip`, built on base commit `f45c117`.

## Outcome
**Conditional approval.** ChatGPT required six final corrections and asked for no further research, features or redesign. Alejandro's priority is a finished, usable local version.

## Required corrections and what was done (Claude)

| # | ChatGPT's requirement | Implementation | Test |
|---|---|---|---|
| 1 | VaR and ES approved. State that exact VaR coverage holds under continuity, since bootstrap losses can tie. Keep ES intervals explicitly approximate. | Done in three places: the docstring of `sampling.quantile_interval`; the `coverage_basis` field in the API; the Scenarios footnote under Historical replay ("approximate, as replayed losses can tie"). The ES label stays "≈ ±…, sampling only". The methodology drawer was updated. | Existing sampling tests |
| 2 | Wilson intervals at predetermined loss thresholds, not at a grid derived from outcomes. Report the headline comparison as empirical shares, with no Wilson interval and the actual calibrated share. | `service.tail_thresholds(horizon)` sets thresholds from the horizon alone, before simulating. The chart only crops the displayed range. The headline reads "X% of stressed paths, against Y% of calibrated paths", with counts and the reason no interval is shown. | `test_tail_thresholds_are_predetermined`, `test_headline_reference_is_empirical_without_interval` |
| 3 | Respect the minimum-expected-breaches criterion; say that binomial intervals assume independent breaches; reword the diversification headline. | Unjudged cells are never used for a claim. If any are excluded, the text says "every market condition with enough expected breaks to judge". Findings and chart captions note the independence assumption. The headline now reads "Average rolling correlations exceeded their long-run median during each crisis shown". | `FindingRuleTests` (synthetic evidence) |
| 4 | Fix the directory traversal in the front-end fallback (confirmed by ChatGPT), and the HTTP 500 from the generator endpoint on an invalid window. | `api.main.static_target` resolves the path and requires it to lie strictly inside the resolved build folder; anything else gets `index.html`. Both scenario endpoints now share `_checked_calibration`, so they validate identically. | `StaticTargetTests` (an isolated temporary tree, including a sibling `dist-evil` folder); `test_spa_fallback_cannot_leave_dist`; `test_generator_strip_refuses_unknown_window`. Also checked with raw `curl --path-as-is` against the live server. |
| 5 | The generator comparison and the scenario summary must always match. Clearly label previous results during loading and refusals. | The generator table is shown only when its `settings_key` equals the scenario's; otherwise "Updating the generator comparison…" is shown. During loading or after a refusal, a status line says the figures come from the previous or last accepted settings. | `test_strip_and_scenario_share_settings_key`. In the browser: an "updating" state, and a refusal simulated by intercepting `fetch`. |
| 6 | Full test suite, baselines, holdout protections, documentation, verification labels, launch instructions. | 148 tests pass in `.venv`. The core environment passes with 18 skipped (the API tests need FastAPI). Baselines are unchanged at 205/122/188, and no engine, evidence or protocol file changed. Added the labels below, `start-blackswan.ps1`, and launch instructions in the README. | Full suite |

## Verification labels after the corrections
- **Interval and findings methods:** reviewed by ChatGPT, conditional approval.
- **The corrections above:** implemented and tested by Claude; **not yet re-checked by ChatGPT**.
- **Engine:** status unchanged (D-006).

## Re-check outcome (2026-12-16)
**Recorded by Claude.**
- **Source:** the outcome of ChatGPT's re-check as relayed by Alejandro in chat. ChatGPT's own report is not reproduced here, and the details below are limited to what was relayed.
- **Package re-checked:** `black-swan-recheck-m6-7c52b56.zip`.

**Outcome:** ChatGPT independently re-checked all five correction items and **approved** them, **within the stated local-release scope**. This approval does not extend to public deployment.

**Who verified what:**

| Kind of check | By | What it covered |
|---|---|---|
| Source review | ChatGPT | The correction diff (13 files) against its requirements. |
| Synthetic tests | ChatGPT | Its own tests of the corrected logic on constructed inputs. |
| Security tests | ChatGPT | The front-end fallback's path containment (directory traversal), which ChatGPT had originally confirmed as a vulnerability. |
| Real-data reproduction | Claude only | The figures on the real French archive: baselines 205/122/188; the M4 figures $171,300 → $272,800; the headline 872 vs 100 paths; condition ratios as committed. Also the full suite: 148 tests pass. |

**Labels from now on:**
- **Interval methods, generated findings and the API safeguards:** "methods and corrections reviewed by ChatGPT, approved for local release; real-data figures reproduced by Claude only".
- **Public deployment:** not yet reviewed.
