"""M2 application engine: presets, cache, exposure analytics, replay and dependence."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from blackswan import analytics as an
from blackswan.cache import load_source_bytes
from blackswan.data import SOURCES, Source
from blackswan.industries import NAMES
from blackswan.presets import load_presets
from blackswan.risk import run_study
from test_integration import synthetic_panel

ROOT = Path(__file__).resolve().parent.parent


class PresetAndIndustryTests(unittest.TestCase):
    def test_names_match_the_pinned_archive_labels(self):
        audit = json.loads((ROOT / "evidence/archive49/data_audit.json").read_text())
        self.assertEqual(list(NAMES), audit["panels"]["value"]["labels"])

    def test_presets_from_protocol(self):
        presets = load_presets()
        self.assertIsNone(presets["equal_49"].weights)
        self.assertEqual(presets["equal_49"].role, "benchmark")
        self.assertEqual(presets["tech_comms"].role, "primary")
        self.assertEqual(presets["fin_re"].role, "secondary")
        self.assertEqual(presets["metals_industrial"].role, "exploratory")
        self.assertEqual(presets["tech_comms"].weights, {"Softw": .25, "Hardw": .25, "Chips": .25, "Telcm": .25})
        for preset in presets.values():
            if preset.weights:
                self.assertTrue(set(preset.weights) <= set(NAMES))
                self.assertAlmostEqual(sum(preset.weights.values()), 1.0)


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.payload = b"pinned bytes"
        SOURCES["unit"] = Source("local", 1, sha256(self.payload).hexdigest())
        self.calls = 0

    def tearDown(self):
        del SOURCES["unit"]

    def fetch(self, source):
        self.calls += 1
        return self.payload

    def test_download_once_then_reuse_and_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_source_bytes("unit", tmp, self.fetch), self.payload)
            self.assertEqual(load_source_bytes("unit", tmp, self.fetch), self.payload)
            self.assertEqual(self.calls, 1)
            cached = next(Path(tmp).glob("unit-*.zip"))
            cached.write_bytes(b"corrupted")
            self.assertEqual(load_source_bytes("unit", tmp, self.fetch), self.payload)
            self.assertEqual(self.calls, 2)

    def test_wrong_download_rejected_and_not_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                load_source_bytes("unit", tmp, lambda source: b"tampered")
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_unpinned_source_not_cached(self):
        with self.assertRaises(ValueError):
            load_source_bytes("current49", "unused", self.fetch)


class AnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = synthetic_panel(end="2024-12-31")
        cls.full.loc["2021-01-01":] = -0.9       # reserved period must never leak into results
        cls.dev = cls.full.loc[:"2020-12-31"]

    def test_reserved_period_excluded_everywhere(self):
        self.assertLessEqual(an.development_panel(self.full).index.max(), pd.Timestamp("2020-12-31"))
        pd.testing.assert_frame_equal(an.forecast_frame(self.full, None), an.forecast_frame(self.dev, None))
        self.assertLessEqual(an.rolling_dependence(self.full, None).index.max(), pd.Timestamp("2020-12-31"))
        _, summary = an.risk_profile(self.full, None, end="2024-12-31")
        self.assertLessEqual(summary["window_end"], "2020-12-31")

    def test_forecast_frame_matches_run_study(self):
        for weights in (None, {"A": .7, "C": .3}):
            _, _, daily = run_study(self.dev, weights)
            pd.testing.assert_frame_equal(an.forecast_frame(self.full, weights), daily)

    def test_concentration(self):
        result = an.concentration(pd.Series([.25] * 4, index=list("ABCD")))
        self.assertAlmostEqual(result["hhi"], .25)
        self.assertAlmostEqual(result["effective_holdings"], 4)

    def test_risk_contributions_hand_check(self):
        table, summary = an.risk_profile(self.full, {"A": .6, "B": .4}, end="2010-12-31", window=500)
        returns = self.dev.loc[:"2010-12-31", ["A", "B"]].tail(500).to_numpy()
        w = np.array([.6, .4])
        m = returns.T @ returns / 500
        expected = w * (m @ w) / (w @ m @ w)
        np.testing.assert_allclose(table.loc[["A", "B"], "risk_contribution"], expected)
        self.assertAlmostEqual(table["risk_contribution"].sum(), 1)
        self.assertAlmostEqual(summary["portfolio_vol"], np.sqrt(w @ m @ w))
        self.assertGreaterEqual(summary["diversification_ratio"], 1)

    def test_wealth_and_drawdown_include_first_day(self):
        index = pd.bdate_range("1999-01-04", periods=3)
        panel = pd.DataFrame({"A": [-.1, .2, -.5]}, index=index)
        path = an.wealth_path(panel, None, index[0], index[-1])
        np.testing.assert_allclose(path["wealth"], [.9, 1.08, .54])
        np.testing.assert_allclose(path["drawdown"], [-.1, 0, -.5])

    def test_replay_consistency(self):
        frame = an.forecast_frame(self.full, {"A": .5, "B": .5})
        result = an.replay(self.full, {"A": .5, "B": .5, "C": 0}, frame, "2008-09-01", "2008-12-31")
        window = frame.loc["2008-09-01":"2008-12-31"]
        scores = result["scores"].set_index("model")
        self.assertEqual(scores.loc["Gaussian", "breaches"], (window.loss > window.Gaussian).sum())
        self.assertEqual(result["worst_day"]["loss"], window.loss.max())
        div = result["diversification"].set_index("segment")
        dates = self.dev.index
        first_event = dates.get_loc(pd.Timestamp(div.loc["Event", "first_date"]))
        self.assertEqual(pd.Timestamp(div.loc["Preceding", "last_date"]), dates[first_event - 1])
        self.assertTrue(result["complete_preceding_window"])

    def test_rolling_dependence_point_check(self):
        rolling = an.rolling_dependence(self.full, None, window=63, step=21)
        date = rolling.index[10]
        block = self.dev.loc[:date].tail(63)
        corr = block.corr().to_numpy()[np.triu_indices(3, 1)].mean()
        self.assertAlmostEqual(rolling.loc[date, "mean_pair_correlation"], corr)
        expected_dr = block.std().mean() / block.mean(axis=1).std()
        self.assertAlmostEqual(rolling.loc[date, "diversification_ratio"], expected_dr)

    def test_single_holding_has_no_pairs(self):
        rolling = an.rolling_dependence(self.full, {"B": 1.0}, step=500)
        self.assertTrue(rolling["mean_pair_correlation"].isna().all())
        np.testing.assert_allclose(rolling["diversification_ratio"], 1.0)


if __name__ == "__main__":
    unittest.main()
