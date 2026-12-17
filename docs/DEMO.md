# Black Swan: five-minute demo guide

**For Alejandro's interviews.** Prepared by Claude, 2026-12-16, for M6 release candidate `7c52b56`.
- **Figures:** every figure below is what the app shows for the default settings: the 49-Industry Benchmark, $1,000,000, the Severe scenario. They come from the committed evidence and from fixed-seed simulations, and they reproduce exactly.
- **Verification:** see D-006 and D-018 for each figure's status.

**Data mode (D-019, Stage 2 review):** the app starts in synthetic mode by default. The figures below are from real-data mode (`-RealData`) on your own machine. A public recording uses synthetic mode, keeps the synthetic band visible, and does not quote these figures.

**Before the interview**
- Run `powershell -ExecutionPolicy Bypass -File .\start-blackswan.ps1 -RealData` for a live interview on your own machine, or leave out `-RealData` for synthetic mode.
- Open every workspace once, so its evidence is already computed.
- Leave the app on Overview.
- Close other tabs, and use a window at least 1280 px wide.

## The one-sentence pitch
> "Black Swan asks a simple question that banks answer every day: does a portfolio's risk limit actually hold when markets change? It tests four models on 34 years of real data, without ever looking at the future, and then lets you stress the portfolio yourself."

## The walkthrough (about 5 minutes)

### 0:00–1:15 · Overview: the problem, in one sentence

**Point to:** the headline.
> "From 1987 to 2020, this portfolio's bell-curve risk limit was broken 205 times. It was designed to be broken about 86."

**Say:**
- **The bell curve is a 99% limit.** It's the textbook model: losses should exceed it on 1% of days. They exceeded it 2.4 times as often.
- **The chart shows when it fails.** In calm markets it was too cautious (0.64×). In turbulent markets it broke at 6.6× its designed rate, exactly when it matters.
- **One model held up.** Filtered historical simulation stayed within its 95% binomial reference interval in every market condition for this portfolio. Choose the wording carefully: that is a test outcome, not proof the model is reliable. Switching the portfolio changes the sentence. For Tech & Comms, the app says FHS broke more often than designed in calm markets, because the findings are generated from each portfolio's own evidence.

**Interview signal:** you translate statistics into a decision a risk manager cares about.

### 1:15–3:00 · Scenarios: the interactive moment

**Navigate:** click "Explore scenarios".
- **Point to the context bar:** the portfolio and its $1,000,000 value stay visible.
- **Point to the figures:**
  - **Calibrated 99% VaR over one month:** $171,300.
  - **Severe stress:** volatility ×1.5 and correlations pushed halfway toward +1. VaR becomes $272,800.
- **Point to the headline:** "a loss larger than the calibrated VaR occurred in 8.72% of stressed paths, against 1.00% of calibrated paths". A 1-in-100 event became roughly 1-in-11.

**Drag the correlation slider to 100%.**
- The figures update live, and the label says when they're updating.
- Say: "This is diversification failing. Everything moves together."

**Open the Tail lens.**
- It shows the modelled chance of losing more than each amount, on a log scale.
- The bands are 95% sampling intervals, pointwise.
- Dashed lines mark the far tail, where fewer than 20 simulated paths remain, so the estimate is unstable.

**Scroll to "Model uncertainty, illustrated."**
- Historical replay gives $265,500 → $407,400, against $171,300 → $272,800 with fat tails.
- Say: "The intervals only cover simulation noise. The bigger uncertainty is which model you believe, so I show that separately instead of hiding it."

**Interview signal:** you're honest about uncertainty, which senior people notice immediately.

### 3:00–4:15 · Model reliability: the rigour

- **Breach anatomy.** Of the 205 bell-curve breaks:
  - 77 disappear once volatility updates quickly;
  - 15 more only when correlation does too;
  - FHS holds on 54 of the rest;
  - 59 are still breaks under FHS too.
- **Pre-registered hypotheses.** "I wrote down three hypotheses before running the analysis."
  - **H1:** for Technology & Communications, fast-updating volatility mattered more than fast-updating correlation. Supported: +0.98 bp of quantile loss, 97.5% interval 0.47 to 1.67.
  - **H2:** correlation's share of the gain is larger for the 49-industry benchmark. Supported at the binding 20-day blocks, inconclusive at 60. "I report the weaker result too."
  - **H3:** Financials & Real Estate, no direction predicted. Volatility's effect exceeded correlation's: +1.52, 95% interval 0.77 to 2.54.
- **The holdout.** "2021–2024 is locked. The app can't load it, and that's tested. It's reserved for one final out-of-sample check."

**Interview signal:** you have scientific discipline, not curve-fitting.

### 4:15–5:00 · Close

**Diversification (optional, 20 seconds):** "Average correlations exceeded their long-run median in each crisis shown: 1987, 2008 and 2020."

**Technology:** "Python engine; FastAPI; React and TypeScript with hand-built SVG charts. 148 automated tests, independent review by a second AI, and a security fix found in that review."

**Close:**
> "The lesson for a risk desk: a model that looks calibrated on average can fail exactly when markets turn. Black Swan measures when, by how much, and which model held up."

## Likely questions

**Why not just use one good model?**
- The evidence shows that model choice is itself a risk.
- The generator table makes that visible: Historical replay's stressed VaR is about 50% higher than fat tails'.

**Is FHS the answer, then?**
- Not proven. It fell within its reference intervals on this portfolio.
- It broke more often than designed in calm markets for two others.
- Those intervals also assume independent breaches.
- The 2021–2024 holdout is the real test, and it hasn't been run.

**What is a "95% simulation interval"?**
- It's how much the figure would move if the 10,000 simulated paths were redrawn.
- It covers sampling noise only: not the model, and not the real world.

**Where does the data come from?**
- Kenneth French's 49 industry portfolios, daily returns, from a pinned archive.
- The raw data is never redistributed; only aggregate results are committed.

**What would you do next?**
- Run the locked holdout once, as pre-registered.
- Add a synthetic-data mode, so a public demo needs no licensed data.

## Avoid saying
- "Predicts": the figures are modelled probabilities.
- "Proves" or "validated": say "fell within the reference interval" instead.
- That FHS is "reliable".
- Anything about 2021–2024 results: there are none yet.
