# Black Swan: shortest responsible path to public release

**Status:** proposed by Claude, 2026-12-16. Path approved by Alejandro as D-019: R1, R2, R5, R6 (as a fresh, sanitised public history, with the original history kept private), R7 (MIT for original code only) and R9 (defer). Still open: R3, R4 and R8.

**Base:** the working local release is `c12f198` on `phase1a`: M6 plus the demo guide.

## The recommendation in one paragraph
Go public as a **GitHub repository plus a recorded demo**, not as a hosted live app.
- **Order:** the holdout result comes first, so the public version can show a genuine out-of-sample test.
- **Synthetic mode:** a synthetic-data mode lets anyone run the full app, and lets CI run, without the licensed data.
- **Real data stays local:** a person who clones the repository fetches the archive from French's site themselves, as the app already does. The project never redistributes it.
- **Hosting is optional:** a hosted demo can follow later on synthetic data.

This avoids every open licensing question, needs no paid services, and keeps the current release untouched.

## What I found
| Fact | Consequence |
|---|---|
| Protocol 0.3.0-draft is not frozen. Holdout authorization requires `status: frozen`, a hash in `protocol/FROZEN_SHA256` and a typed confirmation hash (`blackswan/holdout.py`). The rule is to score once. | Holdout validation is a deliberate, one-time event, gated by a joint freeze. |
| Data licensing is unresolved (LICENSING.md, D-012): no published terms; CRSP-derived data. | Hosting real-data output publicly is out. Committed **aggregates** are assessed as low risk. |
| The app downloads the pinned archive from the source on first run and never redistributes it. | A public repository can still run on real data locally. |
| No tracked evidence file is a daily series (the largest has 145 rows). The only mentions of 2021–2024 dates are two in `evidence/archive49/data_audit.json`, which records the archive's date range rather than scores. | The committed evidence is publishable as aggregates. |
| Three handoff documents contain local Windows paths. Every commit carries a personal email address. | Clean these up before publishing (Stage 3). |
| No git remote exists. The branches are `master` (baseline) and `phase1a`. | GitHub setup is a fresh start: Alejandro creates the repository and approves the first push. |

## Stages

**Stage 0 · Preserve the working release.** About 5 minutes.
- Create an annotated local tag, `v0.6.0-rc1`, on the current release commit.
- Do all further work on a new branch, `release-prep`. `phase1a` stays as it is, and Streamlit stays as the fallback.
- **Gate:** Alejandro approves the tag.

**Stage 1 · Holdout validation, run once.** About 1 day of Claude's work. Alejandro's time is about 30 minutes plus two approvals.
1. **Scoring script** (Claude): `scripts/score_holdout.py`.
   - It runs exactly what the protocol pre-registers for 2021–2024. Claude's reading, to be confirmed line by line against `protocol.json` before the freeze:
     - the 99% VaR backtests for every model and portfolio;
     - the 97.5% ES scores;
     - the condition breakdown;
     - H1–H3 as replications that "can contradict but not confirm".
   - Output: aggregate CSVs only, in `evidence/holdout_2021_2024/`.
   - Pre-2021 data is used only as forecast warm-up.
   - It is **dry-run on the development period** through the same code path, so nothing is debugged on the holdout.
2. **Review** (ChatGPT): the script, the dry-run output, and a final read of the protocol.
3. **Freeze** (joint approval):
   - set the status to `frozen` and the version to 1.0.0;
   - write `protocol/FROZEN_SHA256`;
   - make a freeze commit and tag it `protocol-v1.0.0`.

   Before unlocking, send the freeze hash to ChatGPT as an outside witness.
4. **Unlock and run once** (Alejandro): type the confirmation hash. The script runs one time.
   - The results are committed as they are, whichever way they point.
   - Claude reproduces them; ChatGPT verifies the code path.
5. **Show the results in the app:** a small "2021–2024 out-of-sample" section on Model reliability, plus an Overview line, read from the committed aggregates.
   - This lifts the current rule that the app never displays 2021–2024 results. That needs an explicit decision (proposed D-019).
   - The holdout would still never be recomputed by the app.

**Stage 2 · Synthetic demo-data mode.** About half a day of Claude's work, plus review. This can run in parallel with Stage 1's review waits.
1. **Switch:** setting `BLACKSWAN_DATA=synthetic` swaps the data source behind the existing `data.py` and `cache.py` boundary.
2. **Generator:** a fixed-seed panel of 49 industries from a documented model:
   - a market factor with switching between calm and turbulent regimes, and volatility clustering;
   - correlation spikes in turbulent regimes;
   - fat-tailed shocks.

   Its parameters are **set by hand, not fitted to French data**, so the synthetic panel derives nothing from licensed data.
3. **Same pipeline:** everything runs through the real code, including the holdout lock, the evidence and the findings. Generated sentences describe the synthetic evidence truthfully.
4. **Labelling:** an unmissable band on every screen reading "Synthetic data: illustrative, not market history". Every API payload carries `data: synthetic`. Industry names are replaced by neutral labels.
5. **Tests:** synthetic mode never touches the network or `data/`. The band and the flag are always present. The real-data tests are unchanged.

**Stage 3 · GitHub preparation.** About half a day of Claude's work. Alejandro needs about 30 minutes for the account-level steps.
1. **Audit:**
   - a history scan for data, secrets and large files (no data files have been found so far);
   - remove local paths from the three handoff documents;
   - decide how commit emails appear publicly (see the decisions below).
2. **Public README:**
   - the pitch, screenshots and a 60–90 second screen recording (`docs/media/`);
   - a one-command quick start, real or synthetic;
   - the results, including the holdout;
   - the verification process, with the AI collaboration disclosed;
   - limitations and the data notice.
3. **Code licence:** MIT is recommended. The data is explicitly excluded, with a pointer to French's library.
4. **CI:** a GitHub Actions workflow runs the core and API tests in synthetic mode, plus the front-end type-check and build. It is free for public repositories.
5. **Merge:** `release-prep` into `master` after review, then tag `v1.0.0`.
6. **Publish** (Alejandro):
   - create an empty GitHub repository;
   - approve the first push;
   - make it public when satisfied.

   Claude pushes only after explicit approval.

**Stage 4 · Optional, later: a hosted live demo.** Synthetic mode only, on a free tier.
- It needs request limits on the scenario endpoint and a short security review.
- Not needed for interviews: the recording plus the local demo covers that.

## Decisions needed
| # | Decision | Recommendation |
|---|---|---|
| R1 | Tag `v0.6.0-rc1` and branch `release-prep` | Yes |
| R2 | The holdout scope is exactly the protocol's pre-registered analyses | Yes. No additions after the freeze. |
| R3 | Freeze the protocol at 1.0.0 once the scoring script is reviewed | Yes (joint) |
| R4 | D-019: the app may display the committed holdout aggregates, but never recomputes them | Yes |
| R5 | Synthetic parameters are set by hand, not fitted to real data | Yes, the cleanest licensing position |
| R6 | Commit email in the public history. Options: (a) publish as is; (b) rewrite history to a GitHub no-reply address before the first push, which changes every commit hash; (c) publish only from `v1.0.0` as a fresh, squashed history. | (b) if done before the first push. This is Alejandro's choice. |
| R7 | Code licence | MIT |
| R8 | Email Professor French about the data. A courtesy, not required for this path. | Optional now; required before any hosted real-data demo. Alejandro sends it. |
| R9 | Hosted demo (Stage 4) | Defer |

## What stays the same
- **The working release.** It stays on `phase1a` and under the `v0.6.0-rc1` tag. Streamlit stays as a fallback.
- **The baselines.** 205/122/188 stay unchanged and regression-tested.
- **No redistribution.** Raw or normalised returns are never committed or served.
- **Approvals.** Nothing is pushed, published or frozen without explicit approval.
