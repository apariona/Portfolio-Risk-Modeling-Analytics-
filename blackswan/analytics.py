"""Application-facing analytics: pure functions over the development-period panel.

Every public function first truncates its input to the development data
(1984-01-01 to 2020-12-31). The reserved 2021-2024 period is never computed,
scored or displayed until the protocol is frozen and the holdout authorized (D-007, D-013).
"""
import numpy as np
import pandas as pd

from .backtests import backtest_table, traffic_light
from .risk import END, PERIODS, START, active_weights, diversification, forecasts, portfolio_loss, score

WARMUP_START = "1984-01-01"
EPISODES = {name: dates for name, dates in PERIODS.items() if name != "All research dates"}


def development_panel(panel):
    """Industry returns restricted to warm-up plus development dates."""
    return panel.loc[WARMUP_START:END]


def weight_vector(panel, weights):
    """Positive holdings as a Series; None means equal weight across every column."""
    if weights is None:
        return pd.Series(1.0 / panel.shape[1], index=panel.columns)
    return active_weights(panel, weights)


def concentration(w):
    hhi = float(np.square(w).sum())
    return {"holdings": int((w > 0).sum()), "hhi": hhi, "effective_holdings": 1.0 / hhi,
            "largest_weight": float(w.max()), "largest_holding": str(w.idxmax())}


def risk_profile(panel, weights, end=END, window=500):
    """Ex-ante exposure from the zero-mean second-moment matrix of the last `window` days up to `end`.

    Risk contribution_i = w_i (M w)_i / (w' M w); the contributions sum to one.
    The diversification ratio is sum(w_i sigma_i) / portfolio sigma, consistent with the forecast models."""
    w = weight_vector(panel, weights)
    returns = development_panel(panel).loc[:end, w.index].tail(window)
    if len(returns) < window or returns.isna().any().any():
        raise ValueError("Insufficient complete history for the exposure window.")
    second = returns.T @ returns / len(returns)
    marginal = second @ w
    variance = float(w @ marginal)
    sigma = np.sqrt(np.diag(second))
    table = pd.DataFrame({"weight": w, "standalone_vol": sigma, "risk_contribution": w * marginal / variance},
                         index=w.index)
    summary = {"portfolio_vol": np.sqrt(variance),
               "weighted_standalone_vol": float((w * sigma).sum()),
               "diversification_ratio": float((w * sigma).sum() / np.sqrt(variance)),
               "window_start": str(returns.index[0].date()), "window_end": str(returns.index[-1].date())}
    return table.sort_values("risk_contribution", ascending=False), summary


def forecast_frame(panel, weights):
    """Realized losses and the three Phase 0 forecasts on every development target date."""
    research = development_panel(panel)
    return forecasts(portfolio_loss(research, weights)).loc[START:END]


def evaluate(frame):
    """Scores, formal backtests and rolling 250-day exception counts for each model."""
    rolling = pd.DataFrame({model: traffic_light(frame["loss"] > frame[model])["exceptions"]
                            for model in frame.columns.drop("loss")}) if len(frame) >= 250 else pd.DataFrame()
    return {"scores": pd.DataFrame(score(frame)), "backtests": backtest_table(frame), "rolling_exceptions": rolling}


def wealth_path(panel, weights, start, end):
    """Growth of 1 under daily rebalancing, and drawdown from the running peak (starting value included)."""
    returns = -portfolio_loss(development_panel(panel).loc[start:end], weights)
    wealth = (1 + returns).cumprod()
    peak = np.maximum.accumulate(np.concatenate([[1.0], wealth.to_numpy()]))[1:]
    return pd.DataFrame({"return": returns, "wealth": wealth, "drawdown": wealth / peak - 1})


def replay(panel, weights, frame, start, end):
    """Episode view: model performance, the path of wealth, and diversification versus the preceding window."""
    window = frame.loc[start:end]
    if window.empty:
        raise ValueError("No development dates in the selected window.")
    research = development_panel(panel)
    w = weight_vector(research, weights)
    held = list(w.index)
    weights = None if weights is None else w.to_dict()   # positive holdings only
    during = research.loc[window.index, held]
    before = research.loc[research.index < during.index[0], held].tail(len(during))
    path = wealth_path(panel, weights, window.index[0], window.index[-1])
    worst = window["loss"].idxmax()
    comparison = pd.DataFrame([{"segment": name, "first_date": str(seg.index[0].date()),
                                "last_date": str(seg.index[-1].date()), **diversification(seg, weights)}
                               for name, seg in (("Preceding", before), ("Event", during))])
    return {"frame": window, "scores": pd.DataFrame(score(window)), "path": path,
            "total_return": float(path["wealth"].iloc[-1] - 1), "max_drawdown": float(path["drawdown"].min()),
            "worst_day": {"date": str(worst.date()), "loss": float(window.loc[worst, "loss"]),
                          **{m: float(window.loc[worst, m]) for m in window.columns.drop("loss")}},
            "diversification": comparison, "complete_preceding_window": len(before) == len(during)}


def rolling_dependence(panel, weights, window=63, step=5):
    """Average pairwise correlation, diversification ratio and volatility on rolling windows of held industries."""
    w = weight_vector(panel, weights)
    values = development_panel(panel)[w.index].to_numpy()
    dates = development_panel(panel).index
    weights_array = w.to_numpy()
    upper = np.triu_indices(len(w), 1)
    rows = []
    for stop in range(window, len(values) + 1, step):
        block = values[stop - window:stop]
        vols = block.std(axis=0, ddof=1)
        port = block @ weights_array
        pairs = np.corrcoef(block, rowvar=False)[upper] if len(w) > 1 else np.array([])
        rows.append({"date": dates[stop - 1],
                     "mean_pair_correlation": float(pairs.mean()) if pairs.size else np.nan,
                     "diversification_ratio": float(weights_array @ vols / port.std(ddof=1)),
                     "portfolio_vol": float(port.std(ddof=1)),
                     "average_standalone_vol": float(weights_array @ vols)})
    return pd.DataFrame(rows).set_index("date")


def correlation_matrix(panel, columns, start, end):
    return development_panel(panel).loc[start:end, list(columns)].corr()
