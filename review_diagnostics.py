"""Reproduce the Phase I-A diagnostics for independent review (development period only).

Writes aggregate tables only: backtest statistics with transition counts, and the
Forbes-Rigobon heteroskedasticity diagnostic for the four replay episodes.
Formulas and interpretation: docs/reviews/phase1a_diagnostics.md.

    python review_diagnostics.py --input path/to/49_Industry_Portfolios_daily_CSV.zip
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from blackswan.backtests import backtest_table
from blackswan.data import SOURCES, download, ingest
from blackswan.risk import END, portfolio_loss, run_study


def forbes_rigobon(panel, comparisons):
    """Adjusted correlation rho* = rho / sqrt(1 + delta * (1 - rho^2)), delta = var_event / var_pre - 1.

    delta uses the equal-weight portfolio's variance ratio as the proxy for the common
    shock. This is a one-factor approximation, reported as a diagnostic, not a finding."""
    research = panel.loc["1984-01-01":END]
    rows = []
    for period, group in comparisons.groupby("period", sort=False):
        seg = group.set_index("segment")
        pre = research.loc[seg.loc["preceding", "first_date"]:seg.loc["preceding", "last_date"]]
        event = research.loc[seg.loc["event", "first_date"]:seg.loc["event", "last_date"]]
        var_pre, var_event = portfolio_loss(pre).var(ddof=1), portfolio_loss(event).var(ddof=1)
        delta = var_event / var_pre - 1
        upper = np.triu_indices(event.shape[1], 1)
        pairs = event.corr().to_numpy()[upper]
        rho = pairs.mean()
        rows.append({
            "period": period, "days": len(event),
            "preceding_first": str(pre.index[0].date()), "preceding_last": str(pre.index[-1].date()),
            "event_first": str(event.index[0].date()), "event_last": str(event.index[-1].date()),
            "mean_pair_corr_preceding": pre.corr().to_numpy()[upper].mean(),
            "mean_pair_corr_event": rho,
            "portfolio_var_preceding": var_pre, "portfolio_var_event": var_event,
            "variance_ratio": var_event / var_pre, "delta": delta,
            "adjusted_mean_corr": rho / np.sqrt(1 + delta * (1 - rho ** 2)),
            "mean_of_pairwise_adjusted": float(np.mean(pairs / np.sqrt(1 + delta * (1 - pairs ** 2)))),
        })
        # Variant: the portfolio variance ratio already contains any correlation increase,
        # which makes the adjustment partly circular. Average standalone industry variance
        # isolates the volatility increase.
        delta_vol = event.var(ddof=1).mean() / pre.var(ddof=1).mean() - 1
        rows[-1].update({
            "delta_avg_industry_variance": delta_vol,
            "adjusted_mean_corr_industry_delta": rho / np.sqrt(1 + delta_vol * (1 - rho ** 2)),
        })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, help="Privately retained copy of the pinned archive ZIP.")
    parser.add_argument("--out", type=Path, default=Path("runs/review_diagnostics"))
    args = parser.parse_args()
    source = SOURCES["archive49"]
    panel, audit = ingest(source, args.input.read_bytes() if args.input else download(source))
    _, comparisons, daily = run_study(panel)
    args.out.mkdir(parents=True, exist_ok=True)
    tests = backtest_table(daily)
    tests.to_csv(args.out / "backtests.csv", index=False, float_format="%.10g")
    fr = forbes_rigobon(panel, comparisons)
    fr.to_csv(args.out / "forbes_rigobon.csv", index=False, float_format="%.10g")
    print(f"archive sha256 {audit['sha256']} | {len(daily)} dates {daily.index[0].date()}..{daily.index[-1].date()}")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(tests[["model", "n", "exceptions", "lr_uc", "p_uc", "n00", "n01", "n10", "n11",
                     "lr_ind", "p_ind", "lr_cc", "p_cc"]].to_string(index=False))
        print(fr[["period", "mean_pair_corr_preceding", "mean_pair_corr_event", "variance_ratio",
                  "adjusted_mean_corr", "mean_of_pairwise_adjusted", "delta_avg_industry_variance",
                  "adjusted_mean_corr_industry_delta"]].to_string(index=False))
    print(f"Saved in {args.out}")


if __name__ == "__main__":
    main()
