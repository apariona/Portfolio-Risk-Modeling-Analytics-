# Black Swan design specification: Nocturne 1.0

**Status:** **approved** by Alejandro and ChatGPT, 2026-12-16 (DECISIONS D-017), with the refinements marked *(D-017)* below. Written by Claude (M6.2). This document records the joint direction from the Nocturne review and adds my own refinements, which are marked as such. Implementation starts only after agreement.

**Scope:**
- **In scope:** this specification governs the M6 front end.
- **Out of scope:**
  - It changes no model, test or research question.
  - It does not unlock the holdout or freeze the protocol.
- **One exception, flagged in §6.4:** one reporting addition, a distribution-free interval for simulated quantiles. It needs ChatGPT's check under D-006.

**Visual reference:**
- **Canvas:** the "Nocturne 1.0" row of https://claude.ai/artifact/H6ogtpKLRzzyjicf1Tg2mR (design language, Overview, Scenarios, Tail lens).
- **Illustrative content:** the canvas curves and logo renderings show intent only.
- **Precedence:** where this document and a mockup differ, this document governs.

---

## 1. Identity

**Character.** Luxurious, not ostentatious. Futuristic, not gimmicky. Sophisticated, not inaccessible. Black Swan should read as an instrument made by people who respect both money and mathematics.

**Name and wordmark.**
- Name: BLACK SWAN, in Geist Regular, capitals, tracking 0.42 em.
- Product descriptor: *Portfolio risk intelligence*, in Geist Mono caps.
- Never use a gradient, outline or effect on the wordmark.

### 1.1 The mark (geometric swan)
The mark is built on a 48-unit grid from two circular arcs, one circle and three triangles. It is closer to ChatGPT's filled, faceted swan than to my earlier line drawing.

| Part | Construction (SVG, viewBox 0 0 48 48) |
|---|---|
| Body | Circular segment: chord from (5, 30) to (41, 30), radius 22. `M5 30 A22 22 0 0 0 41 30 Z` |
| Wing | Two facets rising to the rear, overlapping the body by 1 unit so no seam shows. Rear facet at 50% opacity: `M5 31 L11 13 L28 31 Z`. Front facet solid: `M9 31 L16 20 L31 31 Z` |
| Neck | Arc of radius 15 from the breast to the head, bowing back towards the wing; stroke 3.2. `M37 30.5 A15 15 0 0 1 34.6 8.2` |
| Head | Circle, centre (36.2, 8), radius 3.4 |
| Bill | Triangle `M39 6.8 L44 9.6 L38.8 9.8 Z` |

**Development.** I rendered three constructions at 260, 40 and 20 px (Claude, 2026-12-16).
- A half-circle neck read as a cup handle and was rejected.
- A neck bowing forward read as a heron and was rejected.
- The adopted neck bowing back stays legible at 20 px.

**Usage.**
- Ivory on ink; ink on ivory for print.
- Single colour only, never gold: gold means "stressed scenario" (§3.2).
- Minimum size 20 px. Clear space equals the head diameter on every side.

**Favicon:** the full mark at 16 px, with the rear facet omitted.

**Status:** *the construction is proposed.* It needs Alejandro's approval and a vector clean-up pass before use.

## 2. Principles
1. **Restraint.** One idea per screen. Space and hairlines do the work boxes usually do.
2. **The finding first.** Every workspace opens with a sentence a managing director could repeat. That sentence is generated from the data for the selected portfolio, never hard-coded (§9).
3. **Each number once, by default.** A figure appears once per view, with its level, horizon and unit. It may repeat only where the repetition helps a comparison, such as a calibrated-versus-stressed table beside a chart. *(Revised from an absolute rule, at Alejandro's and ChatGPT's request.)*
4. **Show the shape.** Distributions and intervals rather than lone points. Uncertainty is part of the answer.
5. **An instrument, not a toy.** Results update live and are deterministic. Corners are square, and nothing animates without meaning.
6. **Never let style outrank meaning.** Colour, type and motion follow the evidence grammar (§4). If an aesthetic choice conflicts with accuracy or usability, accuracy and usability win.

## 3. Design tokens

### 3.1 Surfaces and lines
| Token | Value | Use |
|---|---|---|
| `ink` | #0A0A0B | Page ground |
| `surface` | #111113 | Panels, rail |
| `raised` | #18181B | Menus, drawer, tooltip |
| `hairline` | #26262A | Decorative dividers (non-essential) |
| `hairline-strong` | #3A3A3F | Table rules, chart baselines |
| `control-edge` | #6E6C66 | Borders of inputs and buttons: ≥ 3.4:1 on every surface (WCAG 1.4.11) |

### 3.2 Colour roles: each has one job
Contrast ratios were computed on ink / surface / raised (Claude, WCAG 2.x formula).

| Token | Value | Job | Contrast |
|---|---|---|---|
| `ivory` | #EFEBE3 | Primary text, primary actions, calibrated scenario series | 16.6 / 15.9 / 14.9 |
| `stone` | #B9B4AB | Secondary text: captions, labels, help text | 9.6 / 9.1 / 8.6 |
| `ash` | #8E8A83 | Tertiary text: units, footnotes; never below 12 px | 5.8 / 5.5 / 5.2 |
| `champagne` | #D4B26A | **Stressed scenario only:** series, figures, the active stress control | 9.8 / 9.3 / 8.8 |
| `platinum` | #A9C1DB | Emphasis within observed evidence: the model under discussion, selection | 10.7 / 10.2 / 9.6 |
| `terracotta` | #D9907D | Model failure: breaches, a limit that broke | 7.8 / 7.4 / 6.9 |
| `smoke` | #6E6C66 | Context series, de-emphasised lines (graphics only) | 3.8 / 3.5 / 3.4 |
| `danger` | terracotta + icon | Engine refusals and errors; always with an icon and text | — |

**Rules.**
- Gold never marks the brand, navigation, a button or a selection. Its single meaning is "this is the stressed case".
- Text never takes a series colour unless the same text is already identified by position or a label. Values sit in ivory, and a colour key sits beside them.
- No gradients, glows, blur or drop shadows on data or text.
  - Exceptions: a 1 px top highlight on the stressed panel; the 24 px shadow under the drawer and menus.
- These are changes from the canvas v0.1: `stone` replaces #A8A49C and `ash` replaces #7E7B75, which fell to 4.2:1 on raised surfaces.

**Model identity (Model Reliability only):**
- Bell curve (Gaussian): terracotta.
- Filtered historical: platinum.
- Historical: sage #9BB89A (9.2:1).
- Fast-volatility bell curve (EWMA): lavender #B9A2D6 (8.7:1).
- The two 2×2 hybrid cells use smoke with distinct dash patterns.

At most two models are emphasised on any chart; the rest are smoke. The full set must pass the dataviz palette validator's colour-blindness checks in the build. *The validator needs Node or a Python port; not yet run.*

### 3.3 Typography
All three families are under the SIL Open Font License and are **self-hosted**, with no font CDN at runtime.

| Role | Family | Use |
|---|---|---|
| Voice | **Instrument Serif** 400, with italic | Findings, headlines, hero figures |
| Interface | **Geist** 400/500 | Navigation, controls, explanations |
| Data | **Geist Mono** 400/500, tabular | Every number in tables, axes, labels; micro-captions |

| Style | Family | Size / line | Notes |
|---|---|---|---|
| Display | Serif | 60 / 64, tracking −0.01 em | One per workspace |
| Hero figure | Serif | 56 / 60 | The figure that answers the screen's question |
| H2 | Serif | 30 / 36 | Section findings |
| H3 | Geist 500 | 17 / 24 | Panel titles |
| Body | Geist 400 | 16 / 26 | Explanatory text, max 72 characters per line |
| UI | Geist 400 | 14 / 20 | Controls, navigation |
| Data | Geist Mono 400 | 14 / 20 | Tables; 13 on axes |
| Caption | Geist 400 | 13 / 20 | stone |
| Micro caps | Geist Mono 500 | 12 / 16, tracking 0.14 em, caps | Status tags only. *Raised from 11 px, for readability* |

**Numbers.**
- Dollars carry thousands separators, with no decimals above $1,000.
- Percentages have one decimal.
- Ratios use "×" with two decimals in tables and one in prose.
- Negative values use a true minus sign (−).
- Losses are stated as positive amounts with the word "loss", not as negative dollars. On the distribution's P&L axis they are signed.

### 3.4 Space, grid, shape, motion
- **Spacing:** a 4 px base, with steps 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64.
- **Grid:** 12 columns, 24 px gutters, 48 px side margins, content up to 1,440 px. The scenario rail spans 3 columns, from 280 to 320 px.
- **Shape:** square corners, with a 2 px radius on controls only.
- **Lines:** 1 px hairlines, 1.5 px chart series, 2.5 px emphasised series.
- **Motion:**
  - 160 ms ease-out for state changes and 240 ms for the drawer.
  - Chart transitions interpolate the data so viewers can track the change, never decoratively.
  - `prefers-reduced-motion` removes all transitions.

## 4. The evidence grammar
This is Black Swan's most important design rule, and its signature.

| | Observed | Hypothetical |
|---|---|---|
| Meaning | What happened: development-period evidence, 1987–2020 | What could happen: simulations calibrated to 31 Dec 2020 |
| Glyph and tag | ● OBSERVED · 1987–2020 | ◇ HYPOTHETICAL · CALIBRATED TO 31 DEC 2020 |
| Frame | Solid hairline panel | Dashed `control-edge` hairline, plus a persistent band under the navigation in Scenarios |
| Marks | Solid lines, filled points | Calibrated: ivory outline, open markers. Stressed: champagne, 45° hatching, open markers |
| Colours | Ivory, platinum, terracotta, smoke | Ivory (calibrated), champagne (stressed) |
| Controls | None that change results; filters only | All scenario controls live here and only here |

- **Both simulations are hypothetical.** The calibrated case is labelled *"◇ Hypothetical · as calibrated"* and the stressed case *"◇ Hypothetical · stressed"*. Gold separates stressed from calibrated; the ◇ glyph and the frame separate hypothetical from observed. The meaning never rests on colour alone.
- **Historical crisis replays** apply observed returns to today's holdings. They are hypothetical and appear in Scenarios as *"◇ Historical analogue"*.
- **Overview may show a saved scenario,** read-only and in its own hypothetical frame. It never shows scenario controls.

## 5. Shell and navigation
- **Top bar** (64 px):
  - the mark and wordmark;
  - the workspaces: Overview · Scenarios ◇ · Model Reliability ● · Diversification ●, where the glyphs announce each workspace's grammar;
  - on the right: the portfolio selector, "Methodology", and a "?" keyboard-shortcut sheet.
  - The active workspace has a 1 px ivory underline, never gold.
- **Hypothetical band** (Scenarios only): 36 px, stating "◇ Hypothetical · calibrated to 31 Dec 2020 · not a forecast · does not alter observed evidence".
- **Methodology drawer:**
  - Opens from the right (480 px) on any screen, with the section relevant to that screen open.
  - Covers definitions, tests, limitations, verification labels (D-006), licensing and the holdout lock.
  - Esc closes it.
- **Portfolio selector:** equal-weight 49, Tech & Comms, Financials & Real Estate, plus a custom-weights entry from the current app. Changing portfolio keeps the workspace and its scenario settings.
- **Shortcuts:** 1–4 switch workspaces, M toggles the drawer, T toggles the tail lens, S saves a scenario.
  - They work only when focus is not in a text field.
  - They are bound to the app container, not as global key handlers that capture browser shortcuts.
- **Responsive:**
  - Below 1,100 px, the rail collapses into a "Scenario" sheet above the results.
  - Below 720 px, navigation becomes a menu button and tables scroll horizontally within their panel.
  - Screen space: content uses the full 12 columns up to 1,440 px; nothing is centred in a narrow column on wide screens (canvas feedback).

## 6. Visualisation specifications

### 6.1 Scenario distribution (signature view, Scenarios)
- **Data:** the engine's simulated 21-day P&L for the calibrated and the stressed case, using the same paths, seed and settings otherwise.
- **Form:**
  - **Histogram step outlines** with shared bin edges, rather than smoothed density estimates, so no bandwidth choice is hidden.
  - **Bins:** Freedman–Diaconis width on the pooled sample, clipped to the 0.05th–99.95th percentiles. Bins outside the clip are counted and labelled "n paths beyond".
  - **Calibrated:** ivory step outline.
  - **Stressed:** champagne outline with 45° hatching.
- **Markers:** a vertical rule for each case at the 99% VaR, labelled with the loss amount and its uncertainty interval (§6.4). A bracket between them shows the change in dollars and per cent.
- **Axis:** signed P&L in dollars, losses to the left, with zero marked.
- **Interaction:**
  - Hovering a bin shows the range and both case counts ("312 of 10,000 calibrated paths · 498 stressed").
  - Any marker can be focused by keyboard.
- **Table toggle** with the same figures.

### 6.2 Tail lens (signature analytical feature, optional view)
A toggle on the distribution panel ("Tail lens", or T) replaces the histogram with an **exceedance curve** for the loss tail. *(This is my refinement of the "tail-focused view" request.)*
- **x:** loss in dollars, from the calibrated 90% VaR to the largest simulated loss.
- **y:** the probability of losing more than x, on a **log scale** labelled in plain language: 1 in 10, 1 in 100, 1 in 1,000.
- **Lines:** calibrated in ivory, stressed in champagne, each with a **95% band** (§6.4).
  - The band widens visibly in the far tail: with 10,000 paths, "1 in 1,000" rests on about ten paths, and the lens shows exactly that.
  - Below 20 exceedances the line is dashed, with the note "few paths: estimate unstable".
- **Reference ticks:** 99% VaR and 97.5% ES for both cases, labelled.
- **Language** *(D-017)*: the y-axis and sentences speak of **modelled probability**. For example, "in the model, 1 in 100 simulated months" and "a modelled probability of about 1 in 13". They never claim how often losses will occur in real markets.

**Why it's the signature:**
- It is the "black swan" view, centred on the rare outcomes rather than the typical ones.
- It is mathematically honest: it shows where the simulation runs out of information.
- It adds no new model or research claim; it is a different reading of the same simulation.

### 6.3 Observed evidence charts (Overview, Model Reliability)
- **Slope chart, calm → normal → turbulent.** Breaks per expected break on a log scale, with a dashed target at 1×. It emphasises the two models in the finding and shows the others in smoke. Direct labels; no legend.
- **Reliability dot-plot.** Each model and condition is a point with its 95% binomial reference interval. The caption says the interval assumes independent breaches.
- **Breach anatomy.** A segmented bar with a 2 px gap between segments, always titled "ordered model comparison, not causes". A switch shows the reverse ordering (correlation first).
- **Hypothesis findings (H1–H3).** Text-first cards. The statement is in the serif; the estimate, interval and verdict are in mono. H2 carries its robustness qualification verbatim.

### 6.4 Uncertainty display (engine-generated)
- **Simulated VaR:** a **distribution-free 95% interval from order statistics.** The ranks are binomial (n, p) quantiles of the path count, computed from the same sorted paths. No extra simulation is needed.
  - Displayed as "$272,800 (95%: $266,900–$279,100)" in tables and as a bracket on markers.
  - The numbers in this example are placeholders until computed.
- **Simulated ES and probabilities:** standard errors from the engine's existing batch means, labelled "approximate".
- **Observed figures:** the evidence's existing intervals, with the evidence's own labels.
- **Status:** the VaR interval is the one *new computation* in this specification. It is a reporting statistic, not a model change. It was approved subject to ChatGPT's methodological review and tests (D-017).
- **Three kinds of uncertainty, always distinguished** *(D-017)*. Every displayed interval is labelled with the one it covers:
  1. **Monte Carlo sampling uncertainty.** How much a figure would move with a different set of 10,000 paths. This is the *only* kind our simulation intervals and tail bands cover. Label: "95% simulation interval (sampling only)".
  2. **Model uncertainty.** How the figure depends on the generator, the calibration window or the stress settings. It is shown by comparison (the generator strip, saved scenarios), never as an interval.
  3. **Real-world forecasting uncertainty.** Whether markets behave like any model. It is not quantified; the hypothetical band and the Methodology drawer say so.
- **Tail-lens bands are pointwise** *(D-017)*. Each probability has its own 95% interval; the band is not simultaneous. The legend reads "pointwise 95% simulation band".
  - *Amended by D-018:* intervals sit at loss thresholds fixed by the horizon before simulating.
  - *Amended by D-018:* the headline comparison with the calibrated VaR reports empirical shares of paths, with no interval, and the actual calibrated share rather than an assumed 1%.

### 6.5 Chart anatomy, everywhere
- Gridlines in `hairline`, axes in `ash` Geist Mono 13 px, no chart borders.
- The takeaway goes in the title, not the subtitle.
- Every chart has an accessible name, a table view and keyboard-focusable marks.
- Hover tooltips are on by default; hit targets are larger than the marks.
- Empty, loading and refused states are designed, not left blank (§8).

## 7. Screens

### 7.1 Overview: the 30-second story
1. **Finding (display serif), generated per portfolio from the evidence.** For the equal-weight 49 portfolio:
   > "From 1987 to 2020, this portfolio's bell-curve risk limit was broken **205 times. It was designed to be broken about 86.**"

   **Standfirst:**
   > "In turbulent markets the limit broke at 6.6× its designed rate. Filtered historical simulation's breaks fell within the 95% binomial reference intervals in every market condition."

   *(D-017)*: this describes the test outcome only. It must not imply that the model is reliable or validated.

   - The finding names the portfolio, the period and the model.
   - It makes no claim about "industry" practice or models in general (review request).
   - **Each clause is conditional on the evidence.** "Fell within the reference intervals in every market condition" appears only if every condition's 95% reference interval contains 1×.
     - That holds for equal-weight 49, in both the volatility and the correlation conditions.
     - It does **not** hold for Tech & Comms (calm: 1.05–1.87) or Financials & Real Estate (calm: 1.02–1.80). There the sentence becomes: "Filtered historical simulation came closest to target overall, but broke more often than designed in calm markets."
     - Every finding template has its conditions written down and unit-tested against the evidence files (Claude checked this one against `reliability_by_condition.csv`, 2026-12-16).
2. **Evidence panel (●):** the slope chart (§6.3), with two figures beside it: bell curve 205 / 85.7 expected; filtered historical 83 / 85.7.
3. **Saved scenario (◇),** read-only: the stressed 1-in-100 month loss beside the calibrated one. A mini exceedance sparkline uses the tail-lens styling. "Open Scenarios →".
4. **Footer strip:**
   - data through 31 Dec 2020;
   - holdout locked;
   - independently reviewed (D-006 labels);
   - a link to the Methodology drawer.

### 7.2 Scenarios: the live instrument
- **Always visible** *(D-017)*: a sticky context bar under the hypothetical band names the portfolio, its value and its allocation (for example "Equal-weight 49 industries · $1,000,000 · 49 holdings, 2.04% each"), and expands to the full weight table. It stays on screen while the results scroll.
- **Rail (◇):**
  - return distribution: Normal / Fat tails / Historical replay;
  - **Volatility multiplier**;
  - **Correlation stress** (§9);
  - horizon;
  - saved scenarios (Severe, Lockstep, Calm reset, plus the user's own) and historical analogues;
  - a reproducibility note (10,000 paths, fixed seed).
- **Results:**
  - The finding sentence: "A 1-in-100 month could cost **$272,800** under this stress, against **$171,300** as calibrated."
  - The distribution, with its tail-lens toggle.
  - The comparison table: rows for 99% VaR, 97.5% ES and the share of paths losing more than 10%; columns for calibrated, stressed and change, each with its interval.
  - A line on the conventions: "VaR at 99%, ES at 97.5%, so the two need not be ordered".
  - A generator-comparison strip.
- **There is no Run button** (§8).

### 7.3 Model Reliability
- **Finding sentence.**
- **Reliability dot-plot** by condition (the volatility or the correlation state).
- **Breach anatomy.**
- **ES scorecard** (FZ0 and McNeil–Frey). The floor is labelled "0.00025 (resampling floor)", and D-016's convention is noted.
- **Pre-specified findings H1–H3.**

### 7.4 Diversification
- **Finding sentence** on how co-movement changed in stress.
- **Ranked list of the 10 most correlated industry pairs,** observed, with a sparkline of the rolling correlation for each.
- **Tail-attribution bars** with percentages, plus an aggregated "remaining holdings" bar.
- The dense 49 × 49 heatmap moves behind a "full matrix" disclosure.

### 7.5 Methodology drawer
- The definitions glossary.
- Each test with its assumptions.
- Holdout lock and protocol status (0.3.0-draft, not frozen).
- Verification labels (D-006) and the review trail.
- Licensing (LICENSING.md).
- "How to read the tail lens".

## 8. Interaction: live updates without lies
| Concern | Rule |
|---|---|
| Trigger | Every scenario control updates the results; there is no Run button |
| Debounce | Slider drag: 250 ms after the last change. Discrete controls (generator, preset): immediate |
| Loading | Previous results stay visible, dimmed to 60%. A 1 px indeterminate line runs along the top of the results; screen readers hear "Updating results" (polite live region). After 1.5 s, "Simulating 10,000 paths…" appears |
| Outdated results | Each request carries a settings key (a hash of the canonical settings). The client cancels in-flight requests on change and **renders only a response whose key matches the current settings.** The server is deterministic and caches by key |
| Errors and refusals | Engine refusals (unreachable stress, overflow, short window) replace the results panel with the refusal reason, the setting to change and "Last valid result" (dimmed, labelled stale). This applies to comparison panels too (ChatGPT r1 note) |
| Zero and non-finite | Zero-count bins render as gaps; "0 of 10,000 paths" is never shown as 0%; non-finite diagnostics show "unavailable" with a reason |
| Reproducibility | A results footer shows the generator, settings, paths, seed and engine version. "Copy settings" gives a shareable state |
| Saved scenarios | Saved locally (browser storage) in M6. No accounts |

## 9. Language
| Concept | Label (accessible) | Precise form (secondary line or tooltip) |
|---|---|---|
| λ, the correlation stress | **Correlation stress: 50% toward +1** | "Every pairwise correlation moves 50% of the way to perfect correlation: ρ′ = ρ + 0.5 (1 − ρ). Average pairwise correlation 0.xx → 0.yy" (computed by the engine, not hard-coded) |
| k, the volatility multiplier | **Volatility ×1.5** | "Every holding's daily volatility scaled by 1.5" |
| 99% VaR | **1-in-100 month loss** | "99% value at risk, 21 trading days" |
| 97.5% ES | **Average loss in the worst 2.5%** | "97.5% expected shortfall" |
| Breach | **Limit broken** | "Day on which loss exceeded the one-day 99% VaR" |
| Breach ratio | **Breaks per expected break** | "Observed breaches ÷ expected (1% of days)" |

- "Diversification lost" is retired. It was not mathematically accurate: λ moves correlations, and diversification benefit depends on weights and volatilities too.
- Findings use the past tense for evidence ("broke", "stayed") and the conditional for scenarios ("could cost").
- Causal verbs ("caused", "isolates", "because") are not used for associations.
- Every finding names its portfolio, period and model.

## 10. Accessibility (acceptance-level)
- WCAG 2.2 AA: text contrast per §3.2, and non-text contrast ≥ 3:1 for controls and essential graphics.
- Full keyboard operation with a visible focus ring (2 px ivory, 2 px offset).
- Native controls: range inputs with `aria-valuetext` ("Volatility 1.5 times").
- Every chart has a table view, an accessible summary and focusable marks.
- The evidence grammar never relies on colour alone (glyph, frame and hatching).
- Status changes are announced through a live region.
- `prefers-reduced-motion` and `forced-colors` are supported; hatching survives forced colours.
- 200% zoom and a 320 px width are usable.

## 11. Engineering contract (for the agreed stack: React + TypeScript on FastAPI)
| Endpoint | Returns |
|---|---|
| `GET /api/portfolios` | Available portfolios and weights summary |
| `GET /api/overview?portfolio=` | Generated finding text parameters, slope-chart data, the two figures, saved-scenario summary |
| `POST /api/scenario` | Body: canonical settings. Response: `settings_key`; histogram bins (shared edges, counts per case, beyond-clip counts); exceedance curve points with 95% bands; the comparison table with intervals; average pairwise correlation before and after; engine version; seed. Or a structured refusal `{code, message, setting}` |
| `GET /api/reliability?portfolio=&dimension=` | Dot-plot data with intervals, anatomy, ES scorecard, H1–H3 |
| `GET /api/diversification?portfolio=` | Top pairs with rolling series (aggregate only), attribution |

- Every response carries its period, the "observed" or "hypothetical" flag, and the verification label, so the UI cannot mislabel data.
- The holdout lock and input guards stay in the engine. The API exposes no date parameter that reaches 2021–2024 (tested).
- **Payloads are aggregate only:** no raw daily return series leave the server. Rolling correlations are derived statistics.
- **Synthetic demo-data mode:** a server flag (decision 4), with the same contract.

## 12. Acceptance criteria for M6 (design)
1. Every screen passes the §10 checks, including an automated contrast check and a manual keyboard walkthrough.
2. **Evidence grammar:** no hypothetical figure appears without ◇, and no observed figure without ●, both checked by a test over the API flags.
3. **Live updates:** a test that fires 20 rapid setting changes shows only the final settings' results; refusals display in every panel.
4. **Accuracy:**
   - Every displayed figure traces to an engine or evidence output.
   - All one-day 99% results and the 205 / 122 / 188 baseline are unchanged.
   - The order-statistic interval has unit tests and ChatGPT's check.
5. **Performance:** a cached update in under 300 ms; an uncached 10,000-path scenario in under 2 s on Alejandro's machine.
6. **Demo:** the five-minute demo (M6_RECOMMENDATIONS §1) runs end to end without the Methodology drawer being needed to make sense of it.

## 13. Open items
- **Mark:** approve the geometric construction (§1.1), or ask for alternatives.
- **Light "Paper" theme:** deferred until after release (D-017).
- **Stack confirmation:** Node.js LTS installation, M6 decision 2.
- **Order-statistic VaR interval** (§6.4): approve it as the one new reporting computation.
