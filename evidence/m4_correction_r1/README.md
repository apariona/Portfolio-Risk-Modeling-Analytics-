# M4 corrections r1: before/after figures (2026-12-16)

Aggregate Monte Carlo figures on development data (calibration: last 500 trading days to 31 Dec 2020), computed
with identical settings before and after the corrections agreed with ChatGPT (D-014 addendum, items 12-15).
Settings: 21-day horizon, 10,000 paths, seed 20261215, daily rebalancing, zero assumed return; walk-forward
validation as in D-014 item 8 (857 windows of 10 days, 2,000 paths each).

How to read the changes:
- About -0.09% in Normal and Fat-tails risk figures: population covariance (ddof = 0), a factor of sqrt(499/500).
- Under 0.01% for historical replay: the pool was already the data; only the drift term changed.
- Up to about 2 Monte Carlo standard errors at 100% diversification breakdown (lam = 1) for Normal and Fat tails:
  the target is singular, so the factor changed from a silently ridged Cholesky to the exact PSD root and the
  random draws are re-mapped. The movements are consistent with residual Monte Carlo variability (ChatGPT's r1 check),
  not proof that every difference is noise; the ridge removal itself is an intentional correction.
- Validation: one more 95% breach for Fat tails (43 -> 44 of 857); every other count unchanged.

No raw or daily data is stored here.
