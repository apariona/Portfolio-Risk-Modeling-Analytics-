# Black Swan: current status (start here)

**Last updated:** 2026-12-16 by Claude. Update this page at the end of every working session; it replaces nothing, it points to the documents that hold the detail.

## Where the project stands
- **Branch `phase1a`**, with the r1 review corrections committed. Nothing pushed or merged; `master` is still the baseline `f49f6c5`.
- **Built:** M1 (Phase I-A), M2 (engine API), M3 (Streamlit prototype), M4 (Monte Carlo), M5 (Model Intelligence). **M4 and M5 are closed** (Alejandro, 2026-12-16).
- **Independent review:** ChatGPT reviewed M1–M5 on 2026-12-16 ([review](reviews/2026-12-16-chatgpt-m4-m5-review.md)) and gave conditional acceptance. The agreed corrections ([plan](reviews/2026-12-16-claude-response-and-correction-plan.md), [report](reviews/2026-12-16-correction-r1-report.md)) were checked and accepted by ChatGPT ([r1 check](reviews/2026-12-16-chatgpt-r1-check.md)). D-016 is retained.
- **Verification labels (D-006):**
  - *Mathematics and implementation:* independently checked by ChatGPT.
  - *Real-data figures:* reproduced by Claude only.
- **Verified by Claude:** 125 tests pass; the baseline still reproduces 205 / 122 / 188; frozen and original M5 evidence unchanged; the 2021–2024 holdout untouched.
- **Run the app:** `.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py`

## Open decisions for Alejandro
| # | Decision | Status | Blocks |
|---|---|---|---|
| A1 | Accept M4 and M5 | **Done:** closed 2026-12-16 | — |
| A2 | How to present H2 | **Decided:** "Supported under the pre-specified 20-day block bootstrap; inconclusive with 60-day blocks. The estimated difference is not robust to that sensitivity check." | — |
| A3 | Protocol statuses | **Done in r1:** 0.3.0-draft, not frozen | M7 freeze |
| A4 | Licensing inquiry to Professor French ([LICENSING.md](LICENSING.md)) | Recommended before any public hosting | M8 release |
| A5 | M6 front end | **Decided (D-017):** React + TypeScript on FastAPI | — |
| A6 | Merge `phase1a` into `master` | Not yet (Alejandro's instruction) | — |
| A7 | Commit r1 | **Done** | — |
| A8 | M6 visual direction, product architecture and UX | **Decided (D-017):** Nocturne 1.0, [DESIGN_SPEC.md](DESIGN_SPEC.md) | — |
| A9 | Simulation uncertainty intervals | Approved subject to ChatGPT's methodological review and tests (D-017) | Displaying them |

## Next milestones
| Milestone | Who | Status |
|---|---|---|
| M6 planning ([M6_RECOMMENDATIONS.md](M6_RECOMMENDATIONS.md), [DESIGN_SPEC.md](DESIGN_SPEC.md)) | All three | **Done** (D-017) |
| M6 build: FastAPI layer and Nocturne front end | Claude | **Local release candidate** (D-018): ChatGPT's review corrections applied and re-checked by ChatGPT (local-release scope); committed with Alejandro's approval |
| v1.0.0 public release ([RELEASE_PLAN.md](RELEASE_PLAN.md), D-019) | All three | **Release candidate** on `nocturne-desk`. Protocol frozen at 1.0.0 (D-020); holdout scored once ([HOLDOUT_RESULTS.md](HOLDOUT_RESULTS.md)); Nocturne Desk interface (D-021) with ChatGPT's pre-publication corrections (D-022); synthetic mode is the default; MIT licence, third-party notices and CI. Awaiting Alejandro's approval to publish. Data terms (R8) remain unresolved. |
| M7 protocol freeze and one-time holdout scoring | Alejandro authorizes separately | Later |
| M8 release (licensing, demo mode, report) | All three | Last |

## How we coordinate
1. **The repository is the shared memory.** Neither AI sees the other's chats; anything that matters goes into these docs.
2. **One loop per milestone:** Claude (or ChatGPT) builds → writes a handoff in `docs/reviews/` → the other AI reviews it and writes findings in `docs/reviews/` → Alejandro decides → the decision goes in DECISIONS.md → commit with Alejandro's approval.
3. **Relaying ChatGPT:** Alejandro gives ChatGPT the package or the files it names. ChatGPT's findings are saved as `docs/reviews/<date>-chatgpt-<topic>.md`.
4. **Claims carry a status:** proposed, implemented, verified (by whom, how) or approved.

## Document map
| Need | Read |
|---|---|
| Rules for collaborators | [../AGENTS.md](../AGENTS.md) |
| What was decided | [DECISIONS.md](DECISIONS.md) (latest: D-016 and the D-006, D-014 and D-015 addenda) |
| Milestone plan and time budget | [TRACKER.md](TRACKER.md) |
| History of what was done | [LOG.md](LOG.md) |
| Methods and code map | [METHODS.md](METHODS.md), [ARCHITECTURE.md](ARCHITECTURE.md) |
| M6 design specification | [DESIGN_SPEC.md](DESIGN_SPEC.md) (Nocturne 1.0); options in [M6_RECOMMENDATIONS.md](M6_RECOMMENDATIONS.md) |
| Latest review cycle | [ChatGPT review](reviews/2026-12-16-chatgpt-m4-m5-review.md) → [Claude response and plan](reviews/2026-12-16-claude-response-and-correction-plan.md) → [correction report](reviews/2026-12-16-correction-r1-report.md) |
| Design ideas for M6 | [DESIGN_BACKLOG.md](DESIGN_BACKLOG.md) |
| Data licensing | [LICENSING.md](LICENSING.md) |
