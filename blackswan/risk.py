"""Walk-forward forecasts for one-day losses on a fixed-weight industry allocation."""
from math import ceil
from statistics import NormalDist

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from .holdout import check_dates


CONFIDENCE = 0.99
WINDOW = 500
DECAY = 0.94
START, END = "1987-01-01", "2020-12-31"
PERIODS = {
    "All research dates": (START, END),
    "October 1987": ("1987-10-01", "1987-10-31"),
    "Dot-com years": ("2000-01-01", "2002-12-31"),
    "GFC autumn": ("2008-09-01", "2008-12-31"),
    "COVID onset": ("2020-02-01", "2020-03-31"),
}


def active_weights(panel, weights):
    """Validate a long-only allocation keyed by industry. Omitted industries have zero weight."""
    if not weights or panel.columns.has_duplicates:
        raise ValueError("Supply weights for named, unique industries.")
    unknown = set(weights).difference(panel.columns)
    if unknown:
        raise ValueError(f"Unknown industries: {', '.join(sorted(unknown))}")
    values = pd.Series(weights, dtype="float64").reindex(panel.columns, fill_value=0.0)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Weights must be finite and nonnegative.")
    if not np.isclose(values.sum(), 1.0, rtol=0, atol=1e-10):
        raise ValueError("Weights must sum to 1.0.")
    return values.loc[values > 0]


def portfolio_loss(panel, weights=None):
    if weights is not None:
        weights = active_weights(panel, weights)
        panel = panel.loc[:, weights.index]
    if panel.empty or panel.isna().any().any():
        raise ValueError("Fixed universe requires complete returns on every included date.")
    if weights is None:
        return -panel.mean(axis=1)
    return -(panel * weights).sum(axis=1)


def forecasts(loss, window=WINDOW, confidence=CONFIDENCE, decay=DECAY):
    if not (0 < confidence < 1 and 0 < decay < 1 and 1 < window < len(loss)):
        raise ValueError("Invalid calibration settings or insufficient warm-up.")
    if not np.isfinite(loss.to_numpy()).all():
        raise ValueError("Missing or nonfinite portfolio loss.")
    rank = ceil((window + 1) * confidence)
    if rank > window:
        raise ValueError("Too few historical observations at this confidence.")
    # Row i ends immediately before the corresponding target date.
    history = sliding_window_view(loss.to_numpy()[:-1], window)
    weights = decay ** np.arange(window - 1, -1, -1, dtype=float)
    weights /= weights.sum()
    squares = np.square(history)
    z = NormalDist().inv_cdf(confidence)
    return pd.DataFrame({
        "loss": loss.iloc[window:].to_numpy(),
        "Gaussian": z * np.sqrt(squares.mean(axis=1)),
        "Historical": np.partition(history, rank - 1, axis=1)[:, rank - 1],
        "EWMA Gaussian": z * np.sqrt(squares @ weights),
    }, index=loss.index[window:])


def quantile_loss(loss, threshold, confidence=CONFIDENCE):
    """Daily pinball loss of a loss-quantile forecast, in decimal return units.

    Positive and negative errors are weighted asymmetrically at the target quantile.
    A loss exactly equal to the threshold is not an exception and scores zero."""
    if not 0 < confidence < 1:
        raise ValueError("Confidence must lie strictly between 0 and 1.")
    error = np.asarray(loss, dtype=float) - np.asarray(threshold, dtype=float)
    return np.where(error > 0, confidence * error, (confidence - 1) * error)


def validate_scoring_frame(frame, columns=None):
    """Refuse scoring inputs that could silently mislead (review 2026-12-16, P0-2): duplicate or unordered
    dates, and missing or non-finite losses or forecasts. A missing forecast must never count as a non-breach."""
    if frame.empty:
        raise ValueError("No target dates for scoring.")
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError("Scoring dates must be unique and in increasing order.")
    values = frame if columns is None else frame[list(columns)]
    numbers = values.to_numpy(dtype=float)
    if not np.isfinite(numbers).all():
        bad = values.columns[~np.isfinite(numbers).all(axis=0)].tolist()
        raise ValueError(f"Missing or non-finite values in {bad}; every target date needs a loss and a forecast.")


def score(frame, confidence=CONFIDENCE, authorization=None):
    if frame.empty:
        raise ValueError("No target dates for scoring.")
    check_dates(frame.index, authorization)
    validate_scoring_frame(frame)
    actual = frame["loss"]
    metrics = []
    for name, threshold in frame.drop(columns="loss").items():
        error = actual - threshold
        hits = error > 0
        pinball = quantile_loss(actual, threshold, confidence)
        metrics.append({
            "model": name, "days": len(frame), "breaches": int(hits.sum()),
            "breach_rate_pct": 100 * hits.mean(), "target_pct": 100 * (1 - confidence),
            "mean_quantile_loss_bp": 10000 * pinball.mean(),
            "mean_VaR_pct": 100 * threshold.mean(),
            "adjacent_breach_pairs": int((hits & hits.shift(1, fill_value=False)).sum()),
        })
    return metrics


def diversification(returns, weights=None):
    if weights is not None:
        weights = active_weights(returns, weights)
        returns = returns.loc[:, weights.index]
    vol = returns.std(ddof=1)
    port_vol = portfolio_loss(returns, weights.to_dict() if weights is not None else None).std(ddof=1)
    standalone = vol.mean() if weights is None else vol.dot(weights)
    pairs = returns.corr().to_numpy()[np.triu_indices(returns.shape[1], 1)]
    return {"mean_pair_correlation": float(pairs.mean()) if pairs.size else np.nan,
            "diversification_ratio": float(standalone / port_vol) if port_vol > 0 else np.nan}


def run_study(panel, weights=None):
    research = panel.loc["1984-01-01":END]
    frame = forecasts(portfolio_loss(research, weights))
    available = frame.loc[START:END]
    if not available.index.equals(research.loc[START:END].index):
        raise ValueError("The requested evaluation starts before warm-up is complete.")
    summary, comparisons = [], []
    for label, (start, end) in PERIODS.items():
        sub = available.loc[start:end]
        summary.extend({"period": label, **row} for row in score(sub))
        if label == "All research dates":
            continue
        during = research.loc[sub.index]
        before = research.loc[research.index < during.index[0]].tail(len(during))
        if len(before) != len(during):
            raise ValueError("Insufficient history for matched comparison.")
        for role, subset in [("preceding", before), ("event", during)]:
            comparisons.append({"period": label, "segment": role, "days": len(subset),
                                "first_date": str(subset.index[0].date()),
                                "last_date": str(subset.index[-1].date()), **diversification(subset, weights)})
    return pd.DataFrame(summary), pd.DataFrame(comparisons), available
