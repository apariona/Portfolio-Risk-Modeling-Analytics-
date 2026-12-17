# M6 recommendations: visual direction, product architecture and user experience

**Status:** decided (D-017, 2026-12-16): Nocturne 1.0, React + FastAPI, the tail lens. The final specification is [DESIGN_SPEC.md](DESIGN_SPEC.md). Originally proposed by Claude, 2026-12-16, for joint agreement by Alejandro, ChatGPT and Claude. **Nothing will be built until the three of us agree** on the decisions in §8. The engine, models and research scope stay fixed. Holdout locked, protocol not frozen, no merge.

**Inputs:**
- the design backlog ([DESIGN_BACKLOG.md](DESIGN_BACKLOG.md));
- the preliminary decision for a custom front end (STATUS A5);
- ChatGPT's M6 notes in its r1 check;
- the licensing position ([LICENSING.md](LICENSING.md));
- the current app: 7 Streamlit pages, about 1,300 lines of UI code over a UI-free engine.

## 1. What the product is for
**Primary user:** a portfolio risk analyst or PM at a small or mid-sized fund. **Secondary:** a reviewer or interviewer judging Alejandro's work in 5 minutes.

Four questions the product must answer, each in one screen:
1. **How much could this portfolio lose?** Scenario range and tail loss, in dollars.
2. **What if markets get worse?** Volatility shock and diversification breakdown: the differentiator.
3. **Which risk number can I trust, and when?** Model reliability by market condition: the second differentiator.
4. **Why do risk models fail?** Speed versus co-movement versus tail shape, stated as associations, not causes.

**Purpose (Alejandro, 2026-12-16):** an exceptional undergraduate portfolio project that shows ability across finance, data science, technology and business. The rules that follow from it:
- demonstrable impact over feature count;
- sophistication over complexity;
- a memorable five-minute demo over exhaustive functionality.

**The five-minute demo the design is built around:**
1. **Overview (1 min).** "The standard risk limit failed when it mattered": bell-curve limits were broken 6.6× too often in turbulent markets, while filtered historical simulation held near 1×.
2. **Scenarios (2 min).** Move volatility and diversification loss, and the 1-in-100 month loss goes from $171k to $273k. The three generators disagree, and the reason is explained.
3. **Model reliability (1 min).** The breach anatomy shows what would have covered the failures, and the pre-specified findings.
4. **Methodology drawer (1 min).** Holdout lock, independent review, and verification labels.

**Product stance:**
- Every screen says what period it describes (the data end on 31 Dec 2020) and that scenarios are not forecasts.
- Uncertainty is visible, and refusals are shown honestly.

## 2. Information architecture (recommended)
Consolidate seven pages into **four workspaces plus a reference drawer**:

| Workspace | Answers | Built from today's pages |
|---|---|---|
| **Overview** | Q1 at a glance: holdings, concentration, headline tail loss, the model to trust | Portfolio |
| **Scenarios** | Q1, Q2: simulated range, stress, historical crisis replays as named scenarios | Monte Carlo, Crisis Replay |
| **Model Reliability** | Q3, Q4: breach ratios by condition, failure anatomy, severity, research findings | Risk Models, Model Intelligence |
| **Diversification** | how holdings move together, and when diversification failed | Dependence & Diversification |
| *Methodology drawer* | definitions, tests, limitations, evidence, licensing; available from every screen | Methodology and the per-page expanders |

**Persistent control:** the portfolio selector only.

**Observed and hypothetical are never mixed** (Alejandro, 2026-12-16):
- **Scenario controls live only in Scenarios.** Overview shows a *read-only* summary of the saved stress, with a link to Scenarios.
- **The two kinds of result are labelled differently.**
  - Observed results (1987–2020 evidence): solid marks, neutral ink, an "Observed" tag.
  - Hypothetical results (projections from 31 Dec 2020): one reserved scenario colour, hatched marks, a dashed frame and a "Hypothetical" tag.
- **No scenario input can change an evidence panel.**
- **Navigation separates them too.** Direction 3 groups the workspaces as "What could happen" and "What did happen".
- **Crisis replays** (1987, 2008, 2020) sit in Scenarios as "historical analogues". They apply observed returns to today's holdings, which makes them hypothetical.

This replaces the earlier proposal of a scenario bar across all workspaces.

## 3. Product architecture: options
The engine (`blackswan/`) is already UI-free and tested; every option keeps it unchanged.

| | A. React + TypeScript SPA, FastAPI | B. No-build web front end, FastAPI | C. Streamlit, restyled |
|---|---|---|---|
| Front end | React + TS (Vite), charts in Plotly.js or ECharts | Hand-written HTML/CSS/JS modules with Plotly.js vendored; no bundler | Existing pages with custom CSS/components |
| Backend | FastAPI (+ uvicorn) exposing the engine as JSON | Same | None |
| Visual control | Full | Full | Limited (layout, inputs, accessibility labels, number formatting) |
| Interaction speed | Fast: client-side state; server only for compute | Fast | Every click reruns the page script |
| New dependencies | FastAPI, uvicorn (Python); **Node.js LTS on Alejandro's machine** (build-time only) | FastAPI, uvicorn; no Node | None |
| Demo / hosting later | A static build plus a synthetic-data API, or fully precomputed JSON | Same | Needs a Python host |
| Effort (Claude) | Highest | Medium | Lowest |
| Long-term maintainability | Best (types, components, ecosystem) | Fine at this size; degrades as it grows | Already at its limits (backlog items) |
| Portfolio and interview value | Highest (industry-standard stack) | Moderate | Low |

**Recommendation: A**, provided Alejandro approves installing Node.js LTS. The built front end is static files served by FastAPI, so *running* the app still needs only Python. If installing Node is not wanted, **B** is a credible fallback with the same API, and could be upgraded to A later. C is not recommended: most backlog items are Streamlit limits.

**Architecture principles, for any option:**
- **A thin API over the engine:** each workspace gets one endpoint returning everything that screen needs.
- **The holdout lock and input guards stay in the engine,** so the API cannot bypass them.
- **A data-mode switch is designed in from day one:**
  - *local licensed data* (Alejandro's machine);
  - *synthetic demo data* (shareable, licensing-safe).
- **Refusals** (unreachable stress, short window, overflow) come back as structured errors that the UI shows in place, including in comparison panels (ChatGPT's r1 note).
- **Performance budget:** interactions under 300 ms from cache; Monte Carlo under 2 s for 49 holdings × 10,000 paths, which the engine already meets.

## 4. Visual direction: three candidates to choose from
I recommend picking one direction from mockups, not from words. Shared foundations whichever is chosen:
- **Numbers:** tabular numerals; dollars first, percentages second.
- **Colour:** one accent colour, plus a reserved loss red and a model-identity palette (six fixed colours, colour-blind-validated).
- **Charts:** quiet axes and direct labels; no chart without a one-line takeaway above it.
- **Modes:** light and dark, each designed separately rather than auto-inverted.

1. **Institutional precision** (recommended starting point).
   - *Look:* graphite and off-white surfaces, one cool accent, dense but calm; feels like a professional risk terminal.
   - *Strength:* credibility with finance users.
   - *Risk:* can look generic if under-designed.
2. **Editorial research.**
   - *Look:* paper-white background, serif headlines, annotated charts in the style of a quality financial newspaper.
   - *Strength:* explains well and suits the "why models fail" story.
   - *Risk:* less "product", more "report".
3. **Modern fintech.**
   - *Look:* soft neutrals, generous space, rounded cards, a vivid accent.
   - *Strength:* approachable and demo-friendly.
   - *Risk:* can undercut quantitative seriousness.

## 5. UX principles
1. **Answer first.** Each workspace opens with a plain-language headline, three key numbers and one primary chart. Detail sits behind drawers, tabs or hover.
2. **One scroll at most per workspace** at 1440 × 900. This replaces today's long pages.
3. **Honest uncertainty, everywhere.**
   - Fan charts show probability bands, with sample paths off by default.
   - Intervals are labelled with what they assume.
   - "0 of N paths", never "0%".
   - The McNeil–Frey floor reads "0.00025 (resampling floor)".
4. **Consistent model identity.** The six models keep the same plain-language names and colours everywhere; jargon lives in the methodology drawer.
5. **Non-causal language by default.** Copy uses "historically associated with" and "would have covered", following the review.
6. **Accessibility.** WCAG 2.2 AA contrast; full keyboard use; screen-reader labels on controls and charts; a table view for every chart; no information carried by colour alone.
7. **Backlog items resolved by design:**
   - thousands separators;
   - labelled radio options;
   - tail attribution with percentages and an aggregated "remaining holdings" bar;
   - no overlapping annotations;
   - smaller, sortable dependence views instead of dense 49 × 49 heatmaps.

## 6. Proposed process for M6 (keeps Alejandro's time near the 2–3 h budget)
| Step | Who | Output | Alejandro's time |
|---|---|---|---|
| M6.0 Agree this document | All three | Decisions in §8 recorded as D-017 | 30 min |
| M6.1 Visual mockups | Claude drafts; ChatGPT critiques | Overview and Scenarios screens in each of the three directions, static, with real layouts and placeholder-safe numbers | 30 min to choose |
| M6.2 Design spec | Claude, ChatGPT review | Design tokens, components, screen specs, API contract, acceptance criteria | 20 min |
| M6.3 Build | Claude | API, four workspaces, methodology drawer, synthetic mode; Streamlit kept until parity | — |
| M6.4 Review and hardening | ChatGPT reviews; Alejandro tests | Accessibility and performance checks; refusal handling; screenshots | 45 min |

Mockups (M6.1) are design artifacts for the decision, not implementation; they touch no application code.

## 7. Acceptance criteria for M6 (proposed)
- **Parity:** every capability and every disclosure of the current app is present. The engine and research results are unchanged; the baseline stays at 205 / 122 / 188.
- **Tests:** API tests over the engine; a smoke test for each workspace; and refusal-path tests, including comparison panels.
- **Holdout and evidence:** the holdout is not reachable through the API (tested), and no raw daily series is exposed in synthetic mode.
- **Accessibility:** AA contrast checked for both themes; keyboard walkthrough; colour palette validated for colour-blindness.
- **Performance:** within the budget in §3.
- **Licensing:** a hosted demo, if any, uses synthetic or precomputed aggregate data only (pending A4).

## 8. Decisions needed from the three of us
| # | Decision | Claude's recommendation | Why |
|---|---|---|---|
| 1 | **Information architecture** | Four workspaces (Overview, Scenarios, Model Reliability, Diversification) plus a methodology drawer. Scenario controls only in Scenarios; Overview gets a read-only scenario summary (§2). | It matches the five-minute demo, and observed and hypothetical results can't be confused. |
| 2 | **Stack** | React + TypeScript front end on a thin FastAPI layer (option A), if Alejandro agrees to install Node.js LTS. The fallback is a front end with no build step (B). | A is the industry-standard stack and the most credible for interviews. Claude writes the code; Alejandro's cost is one install, and running the app still needs only Python. |
| 3 | **Visual direction** | Pick from the six mockups (§9). My preference is **Obsidian** as the base, borrowing the headline-sentence storytelling and slope chart from **Field Notes**. | Obsidian reads as a professional risk tool; Field Notes makes the story memorable in a demo. Signal is the most approachable but the least distinctive. |
| 4 | **Synthetic demo-data mode** | Design the data-mode switch now. Build the synthetic data in M6 only if a public demo is wanted before the licensing reply (A4). | It keeps the time budget down while keeping licensing-safe hosting possible. |
| 5 | **Streamlit** | Keep it runnable until the new front end reaches parity, then retire it. | A working app exists at all times. |
| 6 | **New dependencies** (recorded in DECISIONS before use) | FastAPI and uvicorn (Python); React, TypeScript and Vite (build-time); the chart library is **Plotly.js**. | Plotly.js gives continuity with today's charts and has built-in accessibility hooks; ECharts would add a second charting idiom. |

## 9. Mockups for review (M6.1)
**Status:** static design artifacts, not application code. Six screens on one private design canvas (Claude, 2026-12-16): https://claude.ai/artifact/H6ogtpKLRzzyjicf1Tg2mR. Alejandro can share it or export images for ChatGPT.

| Direction | Character | Signature idea |
|---|---|---|
| 1. **Obsidian** (institutional precision) | Graphite terminal; Geist type; amber reserved for hypotheticals | Evidence dot-plot by market condition with reference intervals; a hatched, dashed scenario frame |
| 2. **Field Notes** (editorial research) | Paper, Newsreader serif, oxblood and teal emphasis; indigo for hypotheticals | Headline-sentence findings; a slope chart from calm to turbulent; a sentence-shaped scenario builder ("Draw returns with [fat tails], raise volatility [by half] …") |
| 3. **Signal** (modern fintech) | Light bento cards, Space Grotesk; orange for hypotheticals | Navigation grouped as "What could happen" and "What did happen"; one hero card per answer |

**Figures and their status:**
- *Real outputs:* every number shown comes from the committed evidence (`evidence/phase1b_development_r1`) or the M4 engine run (`evidence/m4_correction_r1`): equal-weight 49 industries, $1,000,000 notional, Fat-tails generator, 21 days, 10,000 paths. For example, $171,300 → $272,800, and 205 / 83 breaks.
- *Drawn, not computed:* the fan-chart curve shapes. They are anchored on the real 1% quantiles ($829k calibrated, $727k stressed).
- *Not yet verified:* the inner fan bands are approximate and will be computed in the build.

**Questions for ChatGPT:**
1. Does any screen risk confusing observed and hypothetical results?
2. Is any wording causal or overstated?
3. Which direction best serves a five-minute interview demo?
