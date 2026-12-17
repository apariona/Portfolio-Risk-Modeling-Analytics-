"""Paired circular-block intervals on the realized sequence of daily score gaps."""
import numpy as np
import pandas as pd

from .holdout import check_dates
from .risk import CONFIDENCE, quantile_loss


def score_intervals(frame, block_lengths=(20, 60), repetitions=4000, seed=20261214,
                    confidence=CONFIDENCE, baseline="Gaussian", authorization=None):
    """Reuse each sampled date across models. Each block wraps at the sample end.

    `confidence` must equal the level the thresholds in `frame` were forecast at.
    Each non-baseline model is compared with `baseline` (challenger minus baseline)."""
    if baseline not in frame.columns or baseline == "loss":
        raise ValueError(f"Baseline model {baseline!r} is not a forecast column.")
    check_dates(frame.index, authorization)
    daily = {model: quantile_loss(frame.loss, prediction, confidence) * 10000
             for model, prediction in frame.drop(columns="loss").items()}
    challengers = [name for name in daily if name != baseline]
    if not challengers:
        raise ValueError("At least one challenger model is required.")
    gaps = np.column_stack([daily[name] - daily[baseline] for name in challengers])
    rng = np.random.default_rng(seed)
    n = len(frame)
    rows = []
    for size in block_lengths:
        if not 1 <= size <= n:
            raise ValueError("Block length outside evaluation window.")
        full, tail = divmod(n, size)
        # Prefix sums calculate the mean of a draw without materializing daily paths.
        doubled = np.concatenate([gaps, gaps[:size]], axis=0)
        prefix = np.vstack([np.zeros(gaps.shape[1]), np.cumsum(doubled, axis=0)])
        starts = rng.integers(0, n, size=(repetitions, full))
        sums = (prefix[starts + size] - prefix[starts]).sum(axis=1)
        if tail:
            last = rng.integers(0, n, size=repetitions)
            sums += prefix[last + tail] - prefix[last]
        lo, hi = np.quantile(sums / n, [0.025, 0.975], axis=0)
        for j, model in enumerate(challengers):
            rows.append({f"model_minus_{baseline}": model, "block_days": size, "repetitions": repetitions,
                         "seed": seed, "gap_bp": gaps[:, j].mean(), "lower_bp": lo[j], "upper_bp": hi[j]})
    return pd.DataFrame(rows)
