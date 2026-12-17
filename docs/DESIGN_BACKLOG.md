# Design overhaul backlog

**Status:** recorded 2026-12-15 from the joint M4 review. Deferred until the core functionality (M5) is complete; the overhaul will be done jointly.

## Identity and layout
- Establish a distinctive, premium fintech aesthetic. The app should no longer read as a Streamlit dashboard.
- Strengthen the information hierarchy and reduce vertical scrolling: summary first, detail on demand.
- Make stress testing a prominent, interactive centrepiece, not a section further down the page.

## Monte Carlo page
- Fan chart: emphasize probability bands and drop or minimize individual sample paths.
- Outcome distribution: no overlapping annotations (partly addressed in M4 with staggered labels; revisit).
- Tail attribution: show percentage contributions alongside dollars, and an aggregated "remaining holdings" category that does not swamp the scale (for example a separate summary bar or a stacked total).
- Done in M4: the x-axis reads "Trading days from scenario start", not "from today", because this is not a live-market forecast.

## Formatting and accessibility
- Thousands separators in the portfolio-value input (Streamlit limit; needs a custom component or front end).
- Radio buttons are announced by index ("0", "1") rather than label (Streamlit limit).
- Dense 49×49 heatmaps; the busy full-period Risk Models chart; the sidebar order (navigation above brand).

## Carried from ChatGPT's r1 check (2026-12-16; product hardening, not engine changes)
- Every engine refusal (unreachable stress, overflow, short window) must be shown gracefully everywhere, including the generator-comparison and stress-comparison panels, which can still raise today. Show unavailable diagnostics honestly instead of hiding them.
- Zero-valued paths and non-finite derived diagnostics must never produce misleading charts.
- Label the McNeil–Frey floor as "0.00025 (resampling floor)" rather than "≤ 0.00025".
