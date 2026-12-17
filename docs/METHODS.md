# Research protocol and evidence

## Source and portfolio

The primary source is the December 2024 archive of the Kenneth R. French 49 Industry Portfolios, daily CSV ZIP. It contains two dated wide panels. The first gives value-weighted stock returns within each industry. The second gives equal-weighted stock returns within each industry. Stock assignment uses the industry definition associated with the four-digit SIC code at the end of June. Inputs are simple returns in percentage points. The parser isolates each named section, strips padded industry labels, parses eight-digit dates, converts the two documented missing codes to NaN, and divides returns by 100 once. It rejects malformed row widths, duplicate or unordered dates, mismatched sections and invalid simple returns. Daily source data are rounded. No risk-free rate, market factor, annualization or price reconstruction is required for the one-day tests. [Construction](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_49_ind_port.html)

| Source | Rows per panel | Actual dates in file | Missing cells per value-weighted panel | Use |
|---|---:|---|---:|---|
| December 2024 archive, 49 industries | 25,901 | 1926-07-01 to 2024-12-31 | 67,186 | Pinned benchmark, with 2021–2024 reserved for Phase I scoring |
| October 2026 CRSP vintage, 49 industries | 26,360 | 1926-07-01 to 2026-10-30 | 67,250 | Vintage comparison |
| October 2026 CRSP vintage, 12 industries | 26,360 | 1926-07-01 to 2026-10-30 | 0 | Reduced-universe fallback |

All missing cells counted above used the -99.99 marker. Both -99.99 and -999 are supported. The paired equal-weighted panels had identical missing-cell totals on these downloads. The latest incomplete 49-industry date was June 30, 1969 in the archive and March 11, 1971 in the current file. All three files were complete from 1984 in the inspected panels. Source hashes, exact URLs, column names and audit counts are in evidence/*/data_audit.json. The October files are rolling endpoints. The dated archive and checksum support exact reproduction when the rolling endpoints change. French documents historical revisions and the CRSP vintage change. The historical replay uses a later reconstructed vintage and cannot certify that every historical row was available in its current form on the forecast date. [Data library and terms](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) · [Dated archive](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/data_library_202412_archive.html) · [CRSP changes](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library/changes_crsp.html)

The portfolio holds 1/49 in each of the 49 value-weighted industry sleeves and restores those target weights daily. The 12-industry fallback instead holds 1/12 per sleeve. All results exclude fees, market impact and taxes. These are hypothetical allocations to research portfolios. The input industry returns are observed historical data. Portfolio losses are historical reconstructions under the stated allocation. Model thresholds are forecasts. Historical simulation estimates a quantile from earlier observations. The bootstrap below estimates uncertainty in model comparisons.

## Forecast specification

For a trading date t, portfolio loss is L(t) = -sum[w(i) × r(i,t)]. Each model estimates the 99th percentile of tomorrow's loss, expressed as a positive loss threshold when appropriate. The rolling input for target t is precisely the previous 500 trading observations. Data begin in 1984 to provide warm-up. Only target dates from January 1987 to December 2020 are scored in Phase 0. The 2021–2024 outcomes have not been scored. The archived data audit covers all available dates.

Since Phase I-A, every scoring and backtest function refuses dates on or after 2021-01-01 unless it receives an authorization. An authorization can only be issued for a frozen protocol whose hash matches the committed record. The evaluation settings are recorded in `protocol/protocol.json`, currently a draft. See DECISIONS D-007.

| Model | Threshold using only past losses |
|---|---|
| Rolling Gaussian | z(0.99) × sqrt(mean(L²)) over 500 days. The one-day conditional mean is fixed at zero, with z ≈ 2.32635. |
| Historical simulation | Sort the 500 losses and take the 496th smallest. Rank = ceil((500 + 1) × 0.99). For continuous exchangeable losses, the reference next-observation exceedance probability is 5/501. Dependence and ties can change actual coverage. |
| EWMA Gaussian | Same zero mean and z. Normalize 500 variance weights proportional to 0.94^j for j = 0,…,499, where j = 0 denotes the most recent loss. Multiply z by the square root of the weighted mean of squared losses. The decay is fixed in advance of the comparison. |

The two Gaussian forecasts isolate the effect of how quickly the volatility estimate adapts. Historical simulation changes the distributional assumption and retains equal observation weights. It has few effective tail observations at 99%. No covariance matrix inversion is needed. For fixed weights, projecting daily returns onto the portfolio retains their realized cross-industry dependence. Under a zero-mean multivariate Gaussian, the variance equals wᵀΣw with the same second-moment estimator. Simulating a multivariate Gaussian would converge to the same one-day linear portfolio VaR.

An exception occurs when the realized loss is strictly greater than the forecast threshold. Coverage is exceptions divided by forecast dates. Adjacent exception pairs count dates on which both today and the preceding observation in the displayed slice breached. For forecast q and loss L, daily quantile loss equals 0.99 × (L − q) above the threshold and 0.01 × (q − L) below. Report the average multiplied by 10,000 in basis points. This score penalizes excessively wide thresholds on ordinary days and assigns much more weight to underestimated losses. A score is a forecast evaluation metric, never an investment return or a trading cost. [Quantile scoring, Oxford research archive](https://ora.ox.ac.uk/objects/uuid%3Ad3692d6a-8e69-4d3f-a743-61294e590b1f/files/m850c36a43abafe66ac27e2a77864ec3f) · [Federal Reserve backtesting example](https://www.federalreserve.gov/econres/notes/feds-notes/banks-backtesting-exceptions-during-the-covid-19-crash-causes-and-consequences-20210708.html)

## Findings and uncertainty

| December 2024 archive, 8,570 target dates | Exceptions | Exception rate | Average VaR, % | Mean quantile loss, bp | Adjacent exception pairs |
|---|---:|---:|---:|---:|---:|
| Rolling Gaussian | 205 | 2.39% | 2.36 | 5.08 | 24 |
| Historical simulation | 122 | 1.42% | 2.95 | 4.68 | 9 |
| EWMA Gaussian | 188 | 2.19% | 2.23 | 3.83 | 13 |

At nominal coverage the expected count is 85.7. Historical simulation raised the average threshold and had the fewest breaches. The volatility-weighted Gaussian produced the lowest average quantile loss even though it breached 66 more times than historical simulation. A risk committee concerned with exception frequency and a forecasting team optimizing quantile accuracy would rank the two differently. None achieved nominal coverage on this portfolio over these dates.

### Formal backtests (Phase I-A; real-data figures independently unreviewed)

The code is in `blackswan/backtests.py`. The full formulas, transition counts and caveats are in [reviews/phase1a_diagnostics.md](reviews/phase1a_diagnostics.md).

**Tests:**
- **Kupiec likelihood ratio, χ²(1).** Tests unconditional coverage: whether the exception rate equals 1%.
- **Christoffersen independence, χ²(1).** Tests whether an exception makes the next one more likely, using the n − 1 consecutive transitions.
- **Christoffersen conditional coverage, χ²(2).** Tests both properties at once, on the same transitions.
- **Rolling 250-day Basel-style traffic light.** Zones: green 0–4, yellow 5–9, red 10+ exceptions.

**Results, development period:**

| Model | Kupiec LR (p) | P(exception \| exception yesterday) | Independence LR (p) | Share of 250-day windows red / yellow |
|---|---|---:|---|---|
| Rolling Gaussian | 120.7 (5e-28) | 0.117 | 41.8 (1e-10) | 20.1% / 29.9% |
| Historical simulation | 13.7 (2e-4) | 0.074 | 16.0 (6e-5) | 8.3% / 17.7% |
| EWMA Gaussian | 92.0 (9e-22) | 0.069 | 13.0 (3e-4) | 5.4% / 58.4% |

**Interpretation:**
- All three models reject correct coverage and independence. Historical simulation is the closest to its target but is still statistically miscalibrated.
- EWMA is in the red zone least often but in the yellow zone most often. Its exceptions are more frequent but less clustered into severe runs.

**Limitations:**
- The p-values are asymptotic.
- The traffic-light windows overlap.
- The traffic light is a diagnostic modelled on the Basel Committee's 1996 framework. It is not a regulatory determination: the portfolio is hypothetical, not a bank's trading-desk P&L.
- Each result carries warnings when the expected exception count or the transition counts are too small for reliable inference.

Compute daily score differences on the same dates. Draw contiguous circular blocks of 20 sessions with replacement, preserving aligned model scores. Truncate each simulated sequence to 8,570 dates. Use 4,000 resamples and a documented fixed random seed. Repeat with 60-session blocks as sensitivity. At 20 sessions the approximate 95% percentile intervals for challenger minus rolling-Gaussian mean score were [-0.766, -0.091] bp for historical simulation and [-2.159, -0.570] bp for EWMA. At 60 sessions they were [-0.905, -0.003] and [-2.335, -0.454] bp respectively. These intervals summarize uncertainty on this score sequence under the block assumptions. Long-lived structural breaks can make that approximation unreliable, and the intervals do not establish superiority on future data. The historical result is especially sensitive near zero. The test does not compare the two challengers directly.

On the October 2026 49-industry release the exception counts were 204 / 122 / 187. On the broader 12-industry allocation the counts were 204 / 123 / 179. Model ordering by exceptions and by quantile loss survived both checks. The 12 and 49 portfolios share underlying securities and trading history, so this is sensitivity evidence from related assets.

## Historical replay and diversification

For each event measure the average Pearson correlation across the 1,176 unique industry pairs. Compute the diversification ratio as weighted mean of standalone realized daily volatilities divided by the realized daily portfolio volatility. A ratio close to one means this allocation delivered little volatility reduction relative to the weighted standalone volatilities. Use sample standard deviations on the same dates. Compare against the immediately preceding equal-length window. Correlations and ratios are ex post summaries of the period. Short windows have substantial estimation noise. Using the mean of pairwise correlations requires no matrix inversion, including in windows shorter than the number of industries.

| Episode | Days | Breaches: rolling / historical / EWMA | Mean pair correlation, before → during | Diversification ratio, before → during |
|---|---:|---|---|---|
| October 1987 | 22 | 7 / 5 / 4 | .684 → .861 | 1.209 → 1.076 |
| January 2000–December 2002 | 752 | 14 / 10 / 13 | .420 → .383 | 1.583 → 1.617 |
| September–December 2008 | 85 | 20 / 16 / 5 | .506 → .818 | 1.443 → 1.109 |
| February–March 2020 | 41 | 11 / 9 / 6 | .429 → .818 | 1.516 → 1.108 |

The 2000–2002 interval runs for three years. It shows why a conclusion such as “correlations always spike in crises” depends on the episode and its horizon. The before-window can itself contain stress and serves as a local comparison, never a guaranteed calm regime. An event boundary chosen after the fact is for historical illustration. Counts from 22 or 41 observations have little power to discriminate accurately calibrated 1% models. Use identical full-period forecasts for comparisons. Keep crisis episodes out of model selection.

### What the crisis comparison does and does not show (corrected in Phase I-A, D-005)

**What it shows:** realized diversification deteriorated for the holder in October 1987, autumn 2008 and early 2020. The diversification ratio fell toward one, and average pairwise correlation measured over the episode rose.

**What it does not show:**
1. **That the dependence structure broke down.** Measured correlation can rise when the variance of a common shock grows relative to idiosyncratic variance, even if the underlying dependence is unchanged (Forbes & Rigobon, 2002). Scaling every variance by the same factor does not by itself raise correlation.
   - A one-factor adjustment brings the event-window averages for 2008 and 2020 back to or below their preceding levels. Variance ratios in those episodes were about 6–52×.
   - That makes a pure volatility explanation plausible, not proven. The adjustment depends on its own assumptions; see [reviews/phase1a_diagnostics.md](reviews/phase1a_diagnostics.md).
2. **What happens to diversification specifically on VaR breach days.** The windows were chosen with hindsight and are not conditioned on exceptions.

**How Phase I-B would test this (proposed, not approved):** an ex-ante comparison of models that update volatility, correlation or both (SPECS_PHASE1B.md §1, §4).

**The numbers above are unchanged frozen evidence. Only their interpretation is corrected.** This correction supersedes page 2 of `Black_Swan_Feasibility.pdf`, which is retained unedited as the Phase 0 record.

## Fallback and publication

If the fixed archive is unavailable, use a privately downloaded copy with the recorded checksum. If only the snapshot URL fails, the rolling 49 file supports the same study under its own vintage label. If the 49-industry format or universe becomes unusable, the 12-industry file completed the whole pipeline. These sources share a host. As an independent market-only fallback, we also retrieved FRED's NASDAQCOM CSV and checked the 1984–2020 slice in pandas. It provided 9,329 nonmissing closes (9,328 consecutive-observation price returns) and 324 blank observations. The close-to-close price index would support an internal one-portfolio test and has no cross-industry diversification measures. It did not contribute to the empirical findings. FRED flags Nasdaq's copyright and pre-approval requirement, so it is outside the public release scope. [FRED series and rights](https://fred.stlouisfed.org/series/NASDAQCOM)

For French data, use direct user-side retrieval, source attribution and aggregate public outputs. Do not bundle raw or normalized returns, reconstructable daily series, source ZIPs or client-side downloadable payloads. Use synthetic fixtures for public testing and interactive hosting if needed. Recheck provider terms before a public release or commercial distribution. Commercial relevance here means evaluating a practical risk-management decision. The present research permissions do not establish a commercial data license.
