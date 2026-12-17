"""Independently reproduce all dated forecasts from the pinned ZIP using a scalar loop."""
import argparse
from collections import deque
import csv
from io import StringIO
from math import ceil, sqrt
from pathlib import Path
from statistics import NormalDist, fmean
from zipfile import ZipFile

import numpy as np
from blackswan.data import SOURCES, ingest
from blackswan.risk import run_study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Path to the official December 2024 daily 49-industry ZIP")
    path = parser.parse_args().archive
    panel, audit = ingest(SOURCES["archive49"], path.read_bytes())
    _, _, production = run_study(panel)
    with ZipFile(path) as archive:
        rows = csv.reader(StringIO(archive.read(audit["member"]).decode("latin1")))
        for row in rows:
            if row and row[0].strip() == "Average Value Weighted Returns -- Daily":
                break
        header = next(rows)
        if len(header) != 50:
            raise ValueError("Unexpected width.")
        history = deque(maxlen=500)
        weights = [.94 ** i for i in reversed(range(500))]
        z = NormalDist().inv_cdf(.99)
        reference = []
        dates = []
        for row in rows:
            if not row or row[0] > "20201231":
                break
            if row[0] < "19840101":
                continue
            loss = -fmean(float(cell) for cell in row[1:]) / 100
            if row[0] >= "19870101":
                if len(history) != 500:
                    raise ValueError("Invalid warm-up length.")
                square = [x*x for x in history]
                gaussian = z * sqrt(fmean(square))
                hist = sorted(history)[ceil(501 * .99) - 1]
                ewma = z * sqrt(sum(w*x for w,x in zip(weights,square)) / sum(weights))
                reference.append([loss, gaussian, hist, ewma])
                dates.append(row[0])
            history.append(loss)
    if dates != production.index.strftime("%Y%m%d").tolist():
        raise AssertionError("Date alignment failed.")
    difference = np.abs(np.array(reference) - production[["loss","Gaussian","Historical","EWMA Gaussian"]].to_numpy())
    if not np.all(difference < 1e-12):
        raise AssertionError("Independent forecast mismatch.")
    print(f"PASS | {len(dates)} dates | {3*len(dates)} thresholds | max absolute difference {difference.max():.3g}")
    # The published snapshot anchors aggregate exceptions as well as numerical tolerances.
    counts = [(production.loss > production[column]).sum()
              for column in ["Gaussian", "Historical", "EWMA Gaussian"]]
    reference = np.array(reference)
    scalar_counts = (reference[:, :1] > reference[:, 1:]).sum(axis=0).tolist()
    if scalar_counts != counts:
        raise AssertionError(f"Reference counts {scalar_counts} differ from vector counts {counts}")
    if counts != [205, 122, 188]:
        raise AssertionError(f"Unexpected exception counts: {counts}")
    print("PASS | reference exception totals: 205, 122, 188")


if __name__ == "__main__":
    main()
