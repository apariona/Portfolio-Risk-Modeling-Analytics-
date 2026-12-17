# Architecture and handoff

## Current proof of concept

| Component | Input and output contract |
|---|---|
| `blackswan/data.py` | Official ZIP bytes → validated value-weighted panel indexed by trading date in decimal simple returns, plus an audit of both provider sections. The pinned archive must match its expected SHA-256. |
| `blackswan/risk.py` | Complete industry panel → fixed-allocation portfolio losses → dated one-step model forecasts → aggregate scores and matched-window diversification. A common date mask governs every comparison. |
| `blackswan/uncertainty.py` | Aligned actuals and forecasts → paired block-bootstrap intervals for mean quantile-score differences. |
| `study.py` | Select a source, acquire or read private bytes, run the fixed protocol, write aggregate evidence. |
| `verify_archive.py`, `compare_snapshot.py`, `tests/` | Separate scalar calculation from the archived CSV, reference output comparison, and deterministic unit checks with fabricated fixtures. |
| `blackswan/backtests.py` (Phase I-A) | Exception indicators → Kupiec, Christoffersen independence/conditional coverage, rolling 250-day traffic light, `backtest_table(frame)` per model. Pure functions; edge cases return NaN plus warnings. |
| `blackswan/protocol.py`, `protocol/protocol.json` (Phase I-A) | Versioned evaluation protocol (draft) → validation and canonical SHA-256. `py -3.12 -m blackswan.protocol` prints status and hash. A test keeps the protocol and module constants in step. |
| `blackswan/holdout.py` (Phase I-A) | `check_dates(index, authorization)` is called by `score`, `score_intervals` and the backtests; `authorize()` issues a `HoldoutAuthorization` only for a frozen protocol matching `protocol/FROZEN_SHA256`. |
| `blackswan/analytics.py` (M2) | App-facing pure functions. Each one truncates its input to 1984–2020 first. They cover: forecast frame; evaluation (scores, backtests, rolling exceptions); concentration; risk contributions w_i(Mw)_i/w′Mw; wealth and drawdown; episode replay; rolling dependence; correlation matrices. |
| `blackswan/presets.py`, `blackswan/industries.py`, `blackswan/cache.py` (M2) | Portfolio presets read from the protocol (one definition shared by the app and the research). French's 49 industry names. A private, hash-verified local cache of the pinned ZIP in `data/`, which Git ignores. |
| `app/` (M3) | The Streamlit and Plotly application. `streamlit_app.py` handles navigation and the sidebar; `state.py` handles cached data and analytics; `theme.py` is the visual system (validated dark palette, fixed model colours, status colours only for zones and breaches); `views/*` holds one module per page. `tests/test_app_smoke.py` renders every view for every preset. |
| `blackswan/montecarlo.py` (M4) | Scenario engine: calibration (to 2020 only), three log-return generators, volatility and correlation stress, exact path attribution, VaR/ES estimators, stress comparison with common random numbers, walk-forward validation. UI-free; `app/views/montecarlo.py` is the page. |
| `blackswan/intelligence.py` (M5) | Model Intelligence: the 2×2 volatility/correlation cells (incremental second moments), FHS, 97.5% VaR/ES, FZ0, McNeil–Frey, exact breach-ratio intervals, ex-ante market conditions, breach anatomy, pre-registered contrasts and H1–H3. UI-free; `app/views/intelligence.py` is the page and `phase1b_study.py` writes the aggregate evidence (`evidence/phase1b_development_r1/`). Every scoring entry point applies the holdout lock and `risk.validate_scoring_frame`. |
| `review_diagnostics.py` (Phase I-A) | Reproduces the aggregate diagnostics for independent review: backtests with transition counts, and Forbes–Rigobon. |

## First Phase I implementation

Use the same Python repository. Add explicit portfolio weights and named configuration as pure functions. Keep the reference baseline as a regression check. Separate reporting functions from models as the UI grows. Add a small Streamlit entry point and use Plotly only for the views that need interaction. Keep raw inputs in a local, ignored cache keyed by source hash. Chart code should consume computed outputs and expose units, dates and model assumptions. No server, database, trading account or API credential is required for the local release.

Implement two views first. **Risk forecasts** shows a selected portfolio's threshold breaches and score comparisons. **Crisis replay** compares a named period with an equally long preceding period and shows the change in diversification and drawdown. The methodology panel and help text should use the same configuration as the calculations. Hosted demonstrations should use fixed aggregate case studies or clearly synthetic inputs. The local research mode downloads provider data on the user's machine. An arbitrary single-industry daily return series in a public chart or client payload could expose the provider data.

A missing industry value blocks the affected fixed-allocation analysis and explains the date and asset. A zero-weight industry may be omitted explicitly. A missing trading day should trigger a calendar integrity review. The Phase 0 parser checks duplicate/order errors and cross-section calendars, but it does not verify every date against an independent exchange holiday calendar. Keep the source audit and the selected evaluation mask visible to the analyst.

## Collaboration workflow

**Superseded:** the Phase 0 Codex handoff prompt that used to be here was replaced on 2026-12-15.

Both AI collaborators now work from the local Git repository using the shared instructions in [AGENTS.md](../AGENTS.md). Decisions go in [DECISIONS.md](DECISIONS.md), and history goes in [LOG.md](LOG.md).

The dashboard is deferred (D-003). The interfaces it will consume are specified in [SPECS_PHASE1B.md](SPECS_PHASE1B.md) §6.

## Portfolio-weight checkpoint

The command-line study accepts repeated industry and capital-weight pairs. Named weights flow into the portfolio loss and realized diversification calculations. Each custom run has a separate allocation manifest and output location. The default benchmark can still be checked against the Phase 0 evidence with compare_snapshot.py. The next design decision is the named case to compare with the benchmark.
