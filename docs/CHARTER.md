# Project charter

## Decision and audience

Proceed with **Black Swan | Portfolio Risk Under Stress**. A risk analyst deciding whether to trust tomorrow's portfolio loss threshold can compare its historical coverage, the severity of its misses, how quickly the threshold adjusts, and how much diversification the portfolio retained in earlier stress episodes. A technology reviewer can reproduce the result and inspect the data contract, model timing and tests.

**Primary question.** For fixed, long-only allocations to U.S. industries, how closely do three one-day 99% loss forecasts attain their 1% exception rate, how accurately do they forecast the loss quantile, and how do these measures change across historical stress periods?

**Secondary question.** How do average industry co-movement and realized diversification change relative to the immediately preceding window of the same length?

## Phase I release boundary

1. A local interactive app allows fixed, long-only industry allocations that total 100%, with an equal-industry default. Compare at least one prespecified concentrated allocation against it. Use a research/demo mode distinction.
2. Show actual versus forecast losses, exceptions, average quantile score and breach clustering for three models on identical dates. Add one 2021–2024 locked evaluation after implementation is frozen. Display methodology and data vintage in the app.
3. Include retrospective crisis replay, a matched-window diversification ratio, an average-correlation comparison and a historical drawdown calculated from compounded daily portfolio returns. Label industry assets, portfolio rebalancing and units.
4. Reproduce the headline result from a clean checkout using the official archived provider file. Publish source retrieval, tests, summary research, a professional README, screenshots or a short demo if practical, a short technical report, truthful résumé bullets and an interview guide.
5. Spend $0 on data, hosting and paid software. Target 12 hours of Alejandro's time with 3 hours held in reserve. Keep GitHub publication and any external account action for the release step in the owner's chosen repository.

## Minimum viable release and optional work

If time becomes tight, retain the three-model comparison, one portfolio preset plus editable weights, two crisis windows, the held-back evaluation, one diversification display, the reproducibility checks and the written release materials. October 1987 and the dot-com episode already have aggregate evidence and may be simple preset filters. A case for 2008 and 2020, including one counterexample from the broader record, takes priority over extra pages.

Historical replay is the Phase I scenario tool. A hypothetical one-day simulation is an extension only if it answers a new question and its output is labeled separately. Gaussian VaR for a linear portfolio is available analytically. Monte Carlo sampling would add error to that particular calculation. A block bootstrap has a distinct role here in estimating uncertainty of paired scores. A later multi-day simulator should resample whole industry-return rows in common contiguous blocks and validate against observed multi-day losses.

Expected Shortfall and a volatility-matched Student-t challenger are first candidates for Phase II. Compare distributional shape and volatility updating separately, choose degrees of freedom using research data only, and use joint VaR/ES scoring before claiming improved severity estimates. Network edges, causal shock transmission, portfolio optimization, GARCH and copulas require separate evidence of value. The public description should characterize co-movement and portfolio model risk. Industry returns alone cannot identify a causal pathway or the risk of an entire financial system.

## Decisions reserved for Alejandro

Choose a commercial use case for the second allocation, interpret a matched crisis comparison in your own words, review the holdout result and authorize the final public release. Independent ownership of those decisions will give the interview discussion substance.
