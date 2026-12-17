# Holdout results, 2021–2024: one authorized run under protocol 1.0.0

- **Run:** 2026-12-16 08:17 UTC. Authorized by Alejandro after ChatGPT verified the frozen protocol (canonical SHA-256 `91d3f150…bc17`, tag `protocol-v1.0.0`).
- **Scope:** 1,005 trading days, 2021-01-04 to 2024-12-31; three pre-registered portfolios.
- **Files:** [`evidence/holdout_2021_2024/`](../evidence/holdout_2021_2024/), committed exactly as produced.
- **Run history:** first and only run. There were no errors and nothing was rerun.
- **Status:** computed by `holdout_study.py`, which ChatGPT reviewed. The figures have not yet been independently reproduced.

**How to read this.** This is a low-power replication. Each model expects about 10 breaches at 99% and about 25 at 97.5%. Under the protocol, the holdout can contradict a development result but cannot confirm one. A non-rejection is weak evidence.

## Pre-registered hypotheses (binding 20-day blocks; 60-day sensitivity beside them)

| | Development 1987–2020 | Holdout 2021–2024 | Holdout conclusion |
|---|---|---|---|
| **H1** Tech & Comms, V − C > 0 | 0.981 [0.471, 1.671], supported | 0.689 [0.250, 1.290], interval entirely above 0. With 60-day blocks: [0.199, 1.405] | **Not contradicted** |
| **H2** C/T larger for equal_49 than for tech_comms | 0.065 [0.005, 0.137], supported (inconclusive with 60-day blocks) | 0.019 [−0.770, 0.715], interval includes 0. With 60-day blocks: [−1.045, 0.764] | **Not contradicted.** The interval is too wide to be informative. |
| **H3** Fin & RE, V − C (no direction) | 1.523 [0.769, 2.545], above 0 | 0.411 [−0.012, 0.774], includes 0. With 60-day blocks: [0.004, 0.836] | Reported |

Notes on the hypothesis rows:
- **Intervals:** H1 and H2 use 97.5% intervals; H3 uses a two-sided 95% interval.
- **H2 diagnostics:** all 4,000 ratio draws are finite at both block lengths. The draws of the denominator T include a few nonpositive values, all kept, as listed in `h2_denominator_diagnostics.csv`.

## 99% VaR: breaches against about 10 expected

| Model | equal_49 | tech_comms | fin_re |
|---|---|---|---|
| Gaussian (bell curve) | 10 | 15 | 10 |
| V1C0 | 9 | 9 | 14 |
| V0C1 | 11 | 13 | 7 |
| EWMA Gaussian | **17** (p = 0.045) | **17** (p = 0.045) | **18** (p = 0.023) |
| Historical | 8 | 8 | 5 |
| FHS | 7 | 6 | 8 |

Notes on the VaR table:
- **Coverage:** EWMA Gaussian is the only model whose coverage is rejected at 5% (Kupiec) in all three portfolios.
- **Clustering:** the Christoffersen independence test rejects at 5% for equal_49 FHS (p = 0.036), fin_re Gaussian (p = 0.003) and fin_re V0C1 (p = 0.036). With so few breaches these tests have little power.
- **Traffic light:** tech_comms Gaussian was the only model with rolling 250-day windows in the red zone, 23% of windows, the first ending 2022-08-26.

**The development headline did not recur.** From 1987 to 2020 the equal_49 bell-curve limit broke 205 times against 85.7 expected, a ratio of 2.39. From 2021 to 2024 it broke 10 times against 10.05 expected. The holdout contains no stress comparable to 1987, 2008 or 2020 at the daily scale. This is reported as observed, and it is the main caution for anyone reading the app's development figures.

## 97.5% ES
- **Joint score (FZ0):** FHS beats the Gaussian baseline in all three portfolios; the paired interval is entirely below 0. EWMA Gaussian beats it for equal_49 and tech_comms. Historical does not beat the Gaussian baseline in any portfolio.
- **McNeil-Frey:** the test rejects the Gaussian ES for equal_49 (p = 0.018) and tech_comms (p = 0.003). The Gaussian ES understated losses on exceedance days.
- **Coherence:** 0 incoherent VaR/ES pairs.

## Conditions (exploratory)
- **Unjudged cells:** every turbulent-volatility cell and most correlation cells have fewer than 5 expected breaches, so they are reported but not judged.
- **Judged calm cells:** the Gaussian model broke far less often than designed (ratios 0.15–0.31). This is the same direction as in the development period.
