import unittest
from io import BytesIO
from math import sqrt
from statistics import NormalDist
from zipfile import ZipFile

import numpy as np
import pandas as pd

from blackswan.data import Source, ingest, read_panel
from blackswan.risk import forecasts, portfolio_loss, score, diversification
from blackswan.uncertainty import score_intervals


class DataTests(unittest.TestCase):
    def test_both_sections_units_and_sentinels(self):
        payload = BytesIO()
        with ZipFile(payload, "w") as z:
            z.writestr("sample.csv", "Synthetic test sample\nAverage Value Weighted Returns -- Daily\n"
                       ", A,B\n20000103,1,-99.99\n20000104,-999,2\n\n"
                       "Average Equal Weighted Returns -- Daily\n"
                       ", A,B\n20000103,9,8\n20000104,8,7\n")
        panel, audit = ingest(Source("local", 2), payload.getvalue())
        self.assertEqual(panel.iloc[0, 0], .01)
        self.assertTrue(pd.isna(panel.iloc[0, 1]))
        self.assertTrue(pd.isna(panel.iloc[1, 0]))
        self.assertEqual(audit["panels"]["value"]["missing_cells"], 2)
        self.assertEqual(audit["panels"]["equal"]["missing_cells"], 0)
        self.assertEqual(list(panel.columns), ["A", "B"])

    def test_duplicate_or_reversed_dates_rejected(self):
        for date in ["20000104", "20000103"]:
            with self.subTest(date=date), self.assertRaises(ValueError):
                read_panel(["Title", ",A", "20000104,1", date + ",2"], "Title", 1)

    def test_malformed_row_rejected(self):
        with self.assertRaises(ValueError):
            read_panel(["Title", ",A,B", "20000104,1"], "Title", 2)

    def test_pinned_archive_cannot_silently_change(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            ingest(Source("local", 2, "wrong-hash"), b"test")

    def test_loss_sign_and_fixed_weights(self):
        panel = pd.DataFrame([[.03, -.05], [.01, .03]])
        np.testing.assert_allclose(portfolio_loss(panel), [.01, -.02])
        panel.iloc[0, 0] = np.nan
        with self.assertRaises(ValueError):
            portfolio_loss(panel)


class ForecastTests(unittest.TestCase):
    def test_hand_calculations_and_calendar_alignment(self):
        series = pd.Series([.01, -.02, .03, -.04, .99], index=pd.date_range("2000-01-03", periods=5))
        row = forecasts(series, 4, .8, .5)
        self.assertEqual(row.index[0], series.index[-1])
        z = NormalDist().inv_cdf(.8)
        self.assertAlmostEqual(row.Historical.iloc[0], .03)
        self.assertAlmostEqual(row.Gaussian.iloc[0], z * sqrt(.003 / 4))
        self.assertAlmostEqual(row["EWMA Gaussian"].iloc[0], z * sqrt((.0001+2*.0004+4*.0009+8*.0016)/15))

    def test_today_and_future_cannot_change_earlier_forecasts(self):
        series = pd.Series(np.random.default_rng(13).normal(0, .01, 600))
        base = forecasts(series)
        changed = series.copy()
        changed.loc[550:] = -.3
        alt = forecasts(changed)
        pd.testing.assert_frame_equal(base.drop(columns="loss").loc[:550], alt.drop(columns="loss").loc[:550])
        self.assertNotEqual(base.Gaussian.loc[551], alt.Gaussian.loc[551])

    def test_invalid_quantile_or_history_rejected(self):
        with self.assertRaises(ValueError):
            forecasts(pd.Series([0., .1, .2, .3]), 3, .99)

    def test_ties_strict_breach_and_quantile_score(self):
        frame = pd.DataFrame({"loss": [0., .1, .2], "A": [.1, .1, .1]})
        result = score(frame, confidence=.9)[0]
        self.assertEqual(result["breaches"], 1)
        self.assertAlmostEqual(result["mean_quantile_loss_bp"], 1000 / 3)

    def test_identical_industries_have_no_diversification_benefit(self):
        panel = pd.DataFrame({"A": [.1, .2, -.1], "B": [.1, .2, -.1]})
        for v in diversification(panel).values():
            self.assertAlmostEqual(v, 1.)

    def test_paired_bootstrap_matches_explicit_resampling(self):
        frame = pd.DataFrame({"loss": [.15, .2, .09, -.05, .03],
                              "Gaussian": [.1] * 5, "Historical": [.11] * 5})
        result = score_intervals(frame, (2,), repetitions=30, seed=7).iloc[0]
        def daily(q):
            err = frame.loss.to_numpy() - q
            return 10000 * np.maximum(.99 * err, -.01 * err)
        diff = daily(.11) - daily(.1)
        rng = np.random.default_rng(7)
        start = rng.integers(0, 5, (30, 2))
        last = rng.integers(0, 5, 30)
        draws = [diff[[a, (a + 1) % 5, b, (b + 1) % 5, c]].mean()
                 for (a, b), c in zip(start, last)]
        np.testing.assert_allclose([result.lower_bp, result.upper_bp], np.quantile(draws, [.025, .975]))
