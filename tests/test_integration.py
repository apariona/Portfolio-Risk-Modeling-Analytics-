"""End-to-end run_study on a synthetic panel, plus nondefault confidence and baseline handling."""
import unittest

import numpy as np
import pandas as pd

from blackswan.backtests import backtest_table
from blackswan.risk import PERIODS, quantile_loss, run_study, score
from blackswan.uncertainty import score_intervals


def synthetic_panel(end="2020-12-31", seed=1):
    """Three fabricated industries driven by one common factor, business days from 1983."""
    index = pd.bdate_range("1983-06-01", end)
    rng = np.random.default_rng(seed)
    common = rng.standard_t(4, len(index)) * .008
    data = {name: common * beta + rng.normal(0, .006, len(index))
            for name, beta in [("A", .8), ("B", 1.0), ("C", 1.3)]}
    return pd.DataFrame(data, index=index)


class RunStudyIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = synthetic_panel(end="2024-12-31").loc[:"2020-12-31"]
        cls.scores, cls.comparisons, cls.daily = run_study(cls.panel)

    def test_evaluation_dates_and_shapes(self):
        expected = self.panel.loc["1987-01-01":"2020-12-31"].index
        self.assertTrue(self.daily.index.equals(expected))
        self.assertEqual(len(self.scores), 3 * len(PERIODS))
        self.assertEqual(len(self.comparisons), 2 * (len(PERIODS) - 1))
        self.assertEqual(list(self.daily.columns), ["loss", "Gaussian", "Historical", "EWMA Gaussian"])

    def test_scores_agree_with_direct_counts(self):
        full = self.scores[self.scores.period == "All research dates"].set_index("model")
        for model in ["Gaussian", "Historical", "EWMA Gaussian"]:
            self.assertEqual(full.loc[model, "breaches"], (self.daily.loss > self.daily[model]).sum())
            self.assertAlmostEqual(full.loc[model, "mean_quantile_loss_bp"],
                                   1e4 * quantile_loss(self.daily.loss, self.daily[model]).mean())

    def test_matched_windows_are_adjacent_and_equal_length(self):
        dates = self.panel.index
        for period, group in self.comparisons.groupby("period"):
            before, during = group.set_index("segment").loc["preceding"], group.set_index("segment").loc["event"]
            self.assertEqual(before.days, during.days)
            position = dates.get_loc(pd.Timestamp(during.first_date))
            self.assertEqual(pd.Timestamp(before.last_date), dates[position - 1], period)

    def test_reserved_period_cannot_influence_results(self):
        extended = synthetic_panel(end="2024-12-31")
        extended.loc["2021-01-01":] = -0.9          # absurd reserved-period values
        scores, comparisons, daily = run_study(extended)
        self.assertLessEqual(daily.index.max(), pd.Timestamp("2020-12-31"))
        pd.testing.assert_frame_equal(scores, self.scores)
        pd.testing.assert_frame_equal(comparisons, self.comparisons)
        pd.testing.assert_frame_equal(daily, self.daily)

    def test_weighted_run_and_downstream_diagnostics(self):
        scores, _, daily = run_study(self.panel, {"A": .5, "C": .5})
        self.assertTrue(daily.index.equals(self.daily.index))
        self.assertFalse(daily.loss.equals(self.daily.loss))
        self.assertEqual(len(backtest_table(daily)), 3)
        self.assertEqual(len(score_intervals(daily, (20,), repetitions=50)), 2)


class NondefaultSettingsTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(4)
        self.frame = pd.DataFrame({"loss": rng.normal(0, .01, 400),
                                   "Gaussian": .016, "Historical": .019, "EWMA Gaussian": .022})

    def explicit_gap(self, model, baseline, confidence):
        def daily(q):
            err = self.frame.loss.to_numpy() - q
            return 1e4 * np.maximum(confidence * err, (confidence - 1) * err)
        return (daily(self.frame[model].to_numpy()) - daily(self.frame[baseline].to_numpy())).mean()

    def test_confidence_is_respected_in_bootstrap(self):
        at95 = score_intervals(self.frame, (10,), repetitions=200, confidence=.95).set_index("model_minus_Gaussian")
        at99 = score_intervals(self.frame, (10,), repetitions=200).set_index("model_minus_Gaussian")
        for model in ["Historical", "EWMA Gaussian"]:
            self.assertAlmostEqual(at95.loc[model, "gap_bp"], self.explicit_gap(model, "Gaussian", .95))
            self.assertAlmostEqual(at99.loc[model, "gap_bp"], self.explicit_gap(model, "Gaussian", .99))
            self.assertNotAlmostEqual(at95.loc[model, "gap_bp"], at99.loc[model, "gap_bp"])

    def test_confidence_is_respected_in_score(self):
        row = score(self.frame[["loss", "Historical"]], confidence=.95)[0]
        expected = 1e4 * np.maximum(.95 * (self.frame.loss - .019), -.05 * (self.frame.loss - .019)).mean()
        self.assertAlmostEqual(row["mean_quantile_loss_bp"], expected)
        self.assertAlmostEqual(row["target_pct"], 5.0)

    def test_baseline_name_is_respected(self):
        result = score_intervals(self.frame, (10,), repetitions=200, confidence=.975, baseline="Historical")
        self.assertIn("model_minus_Historical", result.columns)
        self.assertEqual(set(result["model_minus_Historical"]), {"Gaussian", "EWMA Gaussian"})
        gaps = result.set_index("model_minus_Historical")["gap_bp"]
        self.assertAlmostEqual(gaps["Gaussian"], self.explicit_gap("Gaussian", "Historical", .975))

    def test_invalid_baseline_or_confidence(self):
        with self.assertRaises(ValueError):
            score_intervals(self.frame, (10,), baseline="Missing")
        with self.assertRaises(ValueError):
            score_intervals(self.frame[["loss", "Gaussian"]], (10,))
        with self.assertRaises(ValueError):
            score_intervals(self.frame, (10,), confidence=1.0)


if __name__ == "__main__":
    unittest.main()
