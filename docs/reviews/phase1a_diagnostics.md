# Phase I-A diagnostics: record for independent verification

**Status:** computed by Claude on 2026-12-15. **Not yet independently reviewed** (D-006). ChatGPT is asked to verify the formulas, the counts and the numbers, and to challenge the interpretation.

**Data scope:**
- Source: the pinned December 2024 archive (SHA-256 `18c29af8…2342`).
- Portfolio: the equal-weight 49-industry allocation.
- Dates: development target dates only, 1987-01-02 to 2020-12-31, n = 8,570.
- No date on or after 2021-01-01 is used.

**Outputs:** aggregate output files are in [evidence/phase1a_diagnostics/](../../evidence/phase1a_diagnostics/).

## Reproduce

```
py -3.12 -m unittest discover -s tests -v
py -3.12 review_diagnostics.py --input path\to\49_Industry_Portfolios_daily_CSV.zip
```

- `review_diagnostics.py` writes `runs/review_diagnostics/backtests.csv` and `forbes_rigobon.csv`.
- Without `--input`, it downloads the pinned ZIP and checks its checksum.
- The backtest code is [blackswan/backtests.py](../../blackswan/backtests.py). Its hand-calculation tests are in [tests/test_backtests.py](../../tests/test_backtests.py).

## 1. Exception indicators and transition counts

I_t = 1 when the loss L_t is strictly greater than the forecast VaR_t; otherwise I_t = 0. The forecasts are the existing Phase 0 forecasts, unchanged, and p = 0.01.

Transitions are counted over consecutive pairs (I_{t−1}, I_t), giving n − 1 = 8,569 pairs.

| Model | n | x | n00 | n01 | n10 | n11 | π̂01 | π̂11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rolling Gaussian | 8570 | 205 | 8183 | 181 | 181 | 24 | 0.02164 | 0.11707 |
| Historical simulation | 8570 | 122 | 8334 | 113 | 113 | 9 | 0.01338 | 0.07377 |
| EWMA Gaussian | 8570 | 188 | 8206 | 175 | 175 | 13 | 0.02088 | 0.06915 |

**Consistency check:** n00 + n01 + n10 + n11 = 8,569 for each model, and n11 equals the "adjacent exception pairs" column in the frozen evidence (24, 9, 13). Also n01 = n10, which must hold whenever the sequence starts and ends in the same state.

## 2. Formulas

All formulas use the convention 0·ln 0 = 0.

### Kupiec unconditional coverage
Uses all n observations, with π̂ = x / n.

$$LR_{uc} = -2\big[(n-x)\ln(1-p) + x\ln p - (n-x)\ln(1-\hat\pi) - x\ln\hat\pi\big] \sim \chi^2_1$$

The exact binomial tail P(X ≥ x | n, p) is also reported.

### Christoffersen independence
Uses the n − 1 transitions.
- π̂01 = n01 / (n00 + n01)
- π̂11 = n11 / (n10 + n11)
- π̂ = (n01 + n11) / (n − 1)

$$LR_{ind} = -2\big[\ln L(\hat\pi) - \ln L(\hat\pi_{01}, \hat\pi_{11})\big] \sim \chi^2_1$$

$$\ln L(\pi_{01}, \pi_{11}) = n_{00}\ln(1-\pi_{01}) + n_{01}\ln\pi_{01} + n_{10}\ln(1-\pi_{11}) + n_{11}\ln\pi_{11}$$

### Christoffersen conditional coverage
Uses the same n − 1 transitions.

$$LR_{cc} = -2\big[\ln L(p) - \ln L(\hat\pi_{01}, \hat\pi_{11})\big] \sim \chi^2_2$$

- This makes LR_cc = LR_uc,transitions + LR_ind hold exactly.
- LR_uc,transitions is the Kupiec statistic on observations 2…n. It is reported separately and differs slightly from the full-sample Kupiec statistic: 120.698 versus 120.670 for the Gaussian model.

### Edge cases
- **Independence or conditional coverage untestable** (zero exceptions, all exceptions, or the only exception on the last date): LR_ind and LR_cc are returned as NaN, with a warning.
- **Expected exceptions below 5, or fewer than 5 transitions out of an exception state:** a warning flags the χ² approximation as unreliable.

### Chi-square tails
Computed in closed form:
- 1 degree of freedom: erfc(√(s/2))
- 2 degrees of freedom: e^(−s/2)

The tests check them against the 5% critical values 3.841459 and 5.991465.

## 3. Results

| Model | LR_uc | p | P(X ≥ x) exact | LR_ind | p | LR_cc | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rolling Gaussian | 120.670 | 4.5e-28 | 3.0e-28 | 41.841 | 9.9e-11 | 162.539 | 5.1e-36 |
| Historical simulation | 13.729 | 2.1e-4 | 1.2e-4 | 15.987 | 6.4e-5 | 29.724 | 3.5e-7 |
| EWMA Gaussian | 92.020 | 8.6e-22 | 5.5e-22 | 12.977 | 3.2e-4 | 105.021 | 1.6e-23 |

### Basel-style traffic light
Rolling windows of 250 target dates, 8,321 windows in all. Zones: green 0–4, yellow 5–9, red 10+ exceptions.

| Model | Max exceptions in a window | Green | Yellow | Red | First red window ends |
|---|---:|---:|---:|---:|---|
| Rolling Gaussian | 31 | 50.0% | 29.9% | 20.1% | 1987-12-28 |
| Historical simulation | 22 | 74.0% | 17.7% | 8.3% | 1990-09-24 |
| EWMA Gaussian | 13 | 36.2% | 58.4% | 5.4% | 1994-10-04 |

### Interpretation
- **All three models reject unconditional coverage, independence and conditional coverage at any conventional level.**
- **The traffic light adds a decision-relevant contrast.** EWMA is in the red zone least often, but in the yellow zone most often. Its exceptions are more frequent but less concentrated. Historical simulation is green most often but has longer red spells.
- **This is the same tension as coverage versus quantile loss, now in a form a bank risk manager recognizes.** It is not a regulatory determination. The portfolio is hypothetical, the windows overlap, and real supervisory practice uses trading-desk P&L and discretion.
- **Caveat on the p-values:** the windows overlap and exceptions cluster, so these are descriptive p-values, not independent tests.

## 4. Forbes–Rigobon heteroskedasticity diagnostic

> **Correction note (2026-12-16, after ChatGPT's independent review).** The arithmetic below was independently checked and is consistent. Two statements overstate it:
> - "Measured correlation rises mechanically when volatility rises" should read: it *can* rise when the variance of a common shock grows relative to idiosyncratic variance, even without a structural change. Scaling all variances uniformly does not raise correlation.
> - "(B) isolates the rise in volatility" should read: (B) is a cruder proxy that avoids proxy A's circularity. Average industry variance neither identifies an exogenous common shock nor holds idiosyncratic variance fixed, and adjusting an averaged correlation is not the same as averaging pairwise adjustments.
>
> Treat this section as an illustrative sensitivity, not evidence that dependence was structurally unchanged. It belongs in the methodology, not a product headline. The original text is kept below as the review record.

### Purpose
Measured correlation rises mechanically when volatility rises, even if the underlying dependence is unchanged (Forbes & Rigobon, 2002). This diagnostic asks how much of each episode's rise in mean pairwise correlation that mechanism could account for.

### Formula
$$\rho^* = \frac{\rho}{\sqrt{1 + \delta(1-\rho^2)}}$$

- ρ is the event-window correlation.
- δ is the relative increase in the variance of the common shock, measured against the preceding window.

### Windows
These are the same matched windows as the frozen `diversification.csv`. The preceding window has the same number of trading days and ends on the trading day before the event begins.

| Episode | Preceding | Event | Days |
|---|---|---|---:|
| October 1987 | 1987-08-31 – 1987-09-30 | 1987-10-01 – 1987-10-30 | 22 |
| Dot-com years | 1997-01-09 – 1999-12-31 | 2000-01-03 – 2002-12-31 | 752 |
| GFC autumn | 2008-05-01 – 2008-08-29 | 2008-09-02 – 2008-12-31 | 85 |
| COVID onset | 2019-12-03 – 2020-01-31 | 2020-02-03 – 2020-03-31 | 41 |

### Two proxies for δ
- **(A) Equal-weight portfolio variance ratio − 1.** This is the proxy in my original review. **Self-critique:** portfolio variance itself rises when correlations rise, so proxy A partly attributes the correlation change to volatility. It is circular and over-corrects.
- **(B) Mean standalone industry variance ratio − 1.** This isolates the rise in volatility.

| Episode | ρ̄ preceding | ρ̄ event | Variance ratio (A) | ρ* (A) | Mean pairwise ρ* (A) | Industry variance ratio (B) | ρ* (B) |
|---|---:|---:|---:|---:|---:|---:|---:|
| October 1987 | .684 | .861 | 28.61 | .301 | .390 | 22.22 | .337 |
| Dot-com years | .420 | .383 | 1.61 | .311 | .318 | 1.65 | .307 |
| GFC autumn | .506 | .818 | 10.85 | .396 | .422 | 6.18 | .496 |
| COVID onset | .429 | .818 | 52.49 | .193 | .231 | 26.09 | .268 |

- "ρ* (A)" applies the adjustment to the mean correlation. "Mean pairwise ρ* (A)" adjusts each of the 1,176 pairs first, then averages.
- The "variance ratio" columns show 1 + δ.

### What this supports
- Under both proxies, the adjusted event correlation is at or below the preceding window's level. So the measured rise in correlation during 2008 and 2020 is of the size a stable one-factor structure plus a volatility surge would produce.
- That makes the "structural dependence breakdown" reading **unproven**, not refuted.

### What it does not support
Any claim that the dependence structure did *not* change. The adjustment rests on three assumptions:
- a single common factor;
- an exogenous shock source;
- no change in idiosyncratic variance.

It is known to lean toward "no contagion" when those assumptions fail (Corsetti, Pericoli & Sbracia, 2005). The ex-ante model comparison in [SPECS_PHASE1B.md](../SPECS_PHASE1B.md) §1 is the proper test.

### For the holder of the portfolio
Realized diversification fell regardless; the frozen evidence shows the diversification ratio dropped from 1.44 to 1.11 in the 2008 episode. The open question is predictive: would a model that updates only volatility have anticipated the drop?

## Requested checks for ChatGPT
1. Recompute the transition counts and the three LR statistics from the formulas, independently of `backtests.py`.
2. Confirm the conditional-coverage construction, and say whether you prefer the χ²(2) test on n − 1 transitions or a sum with the full-sample Kupiec statistic.
3. Assess δ proxy B, and whether the diagnostic deserves a place in public materials at all.
4. Check the traffic-light zone cutoffs against the Basel (1996) binomial table.
