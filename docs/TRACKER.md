# Phase I tracker and learning plan

**Budget rules:**
- The budget counts Alejandro's personal time. Time the AI collaborators spend researching, coding and debugging is not counted.
- Estimates include local testing and review.
- Record actual minutes in this file after each checkpoint.

**Planning target:** 15–18 hours in total (12 scheduled, 3 in reserve, plus Phase I-A/B review).

| Status | Checkpoint | AI work and acceptance criteria | Alejandro's contribution | Estimate |
|---|---|---|---|---:|
| Done | 1. Reproduce on Windows | 11-test benchmark and archive match on Windows (Alejandro); 16-test suite and in-memory baseline on Windows (Claude, 2026-12-15) | Explain in one sentence what a 99% VaR breach means | 0.5 h |
| Done | M1. Phase I-A committed | Branch `phase1a` (D-013). 51 tests passing. Decisions D-001 to D-013 recorded | Approved the commits and B1–B11 | 1.0 h |
| Done (ChatGPT, 2026-12-16) | Independent check of diagnostics | ChatGPT verifies [reviews/phase1a_diagnostics.md](reviews/phase1a_diagnostics.md). This does not block development | Relay results | 0.25 h |
| Done · committed | M2. Engine API for the app | Presets from the protocol; concentration metrics; local hashed data cache; forecast, evaluate and replay functions | None | — |
| Done · committed | **M3. Functional visual prototype** — handoff in [reviews/2026-12-15-m2-m3-handoff.md](reviews/2026-12-15-m2-m3-handoff.md) | Streamlit and Plotly: portfolio builder, risk forecasts and backtests, crisis replay, Industry Dependence & Diversification. Data shown only up to 2020 | Review the running prototype; first visual-identity discussion | 1.0 h |
| **Closed** 2026-12-16 · reviewed and r1-checked by ChatGPT | M4. Monte Carlo — see DECISIONS D-014 and [reviews/2026-12-15-m4-handoff.md](reviews/2026-12-15-m4-handoff.md) | Three generators, 1–63-day horizons, validated on development data; app page | Review; learning checkpoint on fat tails and bootstrapping | 1.5 h |
| **Closed** 2026-12-16 · reviewed and r1-checked by ChatGPT | M5. Model Intelligence: see [reviews/2026-12-15-m4-m5-handoff.md](reviews/2026-12-15-m4-m5-handoff.md) | 2×2 design, FHS, 97.5% ES with FZ0, decomposition and H1–H3 outcomes; Model Intelligence page | Review; trace one forecast | 1.5 h |
| **Release candidate** · D-017, D-018 | M6. Visual design overhaul, see [DESIGN_BACKLOG.md](DESIGN_BACKLOG.md) | Distinctive premium identity, information hierarchy, prominent stress testing, accessibility | Co-design sessions | 2–3 h |
| Queued | M7. Freeze and holdout | Freeze the protocol (D-007). Score 2021–2024 once, with authorization. Results page | Authorize; interpret, including weaker performance | 1.5 h |
| Queued | M8. Release | Visual polish; licensing check (D-012); demo mode; README and report; screenshots | Run from a clean folder; authorize publication | 1.5 h |
| Queued | Interview preparation | Résumé bullets; math, engineering and commercial questions | 90-second walkthrough; state a limitation unaided | 2.0 h |
| Reserved | Contingency | Correctness, reproducibility and the holdout come before extra interface features | Troubleshooting | 1–3 h |

## Ownership checks
- **After setup:** explain what it means for roughly 86 exceptions to be expected over 8,570 forecasts. Why does 1% give an expected count rather than a promise about any particular date?
- **After Phase I-A:**
  - Explain why historical simulation fails the Kupiec test despite having the fewest exceptions.
  - Explain what Christoffersen's P(exception | exception yesterday) = 0.117 means for the Gaussian model.
  - Explain why EWMA is red in the traffic light least often, yet has more exceptions than historical simulation.
- **Before scoring the holdout:** explain how an equal allocation across value-weighted industries differs from an equal-weighted stock portfolio. Identify exactly when each forecast is computed.
- **During replay:** explain why measured correlation rises when volatility rises even if dependence is unchanged, and why diversification was lost for the holder regardless.
- **Before publishing:** distinguish a volatility model, a rare-loss threshold and a causal network.
