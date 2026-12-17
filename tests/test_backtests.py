"""Formal backtests checked against hand calculations and alternative formulations."""
import unittest
from math import comb, log

import numpy as np
import pandas as pd

from blackswan.backtests import (BASEL_RED, BASEL_YELLOW, backtest_table, basel_zone, binomial_cdf,
                                 binomial_sf, chi2_sf, christoffersen, kupiec, transition_counts,
                                 traffic_light, traffic_light_summary)


def markov_loglik(hits, probs):
    """Brute-force product of transition probabilities, P(hit today | yesterday's state)."""
    total = 0.0
    for prev, cur in zip(hits[:-1], hits[1:]):
        q = probs[prev]
        total += log(q) if cur else log(1 - q)
    return total


class ChiSquareAndBinomialTests(unittest.TestCase):
    def test_known_critical_values(self):
        self.assertAlmostEqual(chi2_sf(3.841458820694124, 1), 0.05, places=12)
        self.assertAlmostEqual(chi2_sf(5.991464547107979, 2), 0.05, places=12)
        self.assertEqual(chi2_sf(0.0, 1), 1.0)
        self.assertTrue(np.isnan(chi2_sf(float("nan"), 2)))

    def test_binomial_matches_exact_sum(self):
        n, p = 250, .01
        for k in range(15):
            exact = sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
            self.assertAlmostEqual(binomial_cdf(k, n, p), exact, places=12)
            self.assertAlmostEqual(binomial_sf(k + 1, n, p), 1 - exact, places=12)

    def test_basel_zone_cutoffs_follow_binomial_definition(self):
        # Basel (1996): green while P(X <= k) < 95%, red once P(X <= k) >= 99.99%.
        for k in range(25):
            cdf = binomial_cdf(k, 250, .01)
            expected = "red" if cdf >= .9999 else "yellow" if cdf >= .95 else "green"
            self.assertEqual(basel_zone(k), expected, k)
        self.assertEqual((BASEL_YELLOW, BASEL_RED), (5, 10))


class KupiecTests(unittest.TestCase):
    def test_exact_coverage_gives_zero_statistic(self):
        result = kupiec([True] + [False] * 99, .01)
        self.assertAlmostEqual(result["lr_uc"], 0.0, places=12)
        self.assertAlmostEqual(result["p_uc"], 1.0, places=12)

    def test_matches_g_statistic_form_on_baseline_counts(self):
        n, x, p = 8570, 205, .01
        hits = np.zeros(n, dtype=bool)
        hits[:x] = True
        g = 2 * (x * log(x / (n * p)) + (n - x) * log((n - x) / (n * (1 - p))))
        result = kupiec(hits, p)
        self.assertAlmostEqual(result["lr_uc"], g, places=9)
        self.assertAlmostEqual(result["lr_uc"], 120.7, places=1)
        self.assertGreater(result["binom_p_at_least"], 0)
        self.assertLess(result["binom_p_at_least"], 1e-15)

    def test_zero_and_all_exceptions(self):
        n, p = 400, .01
        none = kupiec(np.zeros(n, dtype=bool), p)
        self.assertAlmostEqual(none["lr_uc"], -2 * n * log(1 - p))
        self.assertIn("no exceptions", none["warnings"])
        every = kupiec(np.ones(n, dtype=bool), p)
        self.assertAlmostEqual(every["lr_uc"], -2 * n * log(p))
        self.assertIn("every observation", every["warnings"])

    def test_small_sample_flagged(self):
        self.assertIn("unreliable", kupiec([False] * 100, .01)["warnings"])

    def test_invalid_inputs(self):
        for hits, p in [([], .01), ([0, 2], .01), ([0, 1], 0), ([0, 1], 1)]:
            with self.subTest(hits=hits, p=p), self.assertRaises(ValueError):
                kupiec(hits, p)


class ChristoffersenTests(unittest.TestCase):
    hits = [0, 0, 0, 1, 1, 1, 0, 0, 0, 0]

    def test_counts_and_brute_force_likelihoods(self):
        result = christoffersen(self.hits, .1)
        self.assertEqual(transition_counts(self.hits), {"n00": 5, "n01": 1, "n10": 1, "n11": 2})
        self.assertAlmostEqual(result["pi01"], 1 / 6)
        self.assertAlmostEqual(result["pi11"], 2 / 3)
        markov = markov_loglik(self.hits, {0: 1 / 6, 1: 2 / 3})
        iid = markov_loglik(self.hits, {0: 1 / 3, 1: 1 / 3})
        nominal = markov_loglik(self.hits, {0: .1, 1: .1})
        self.assertAlmostEqual(result["lr_ind"], 2 * (markov - iid), places=12)
        self.assertAlmostEqual(result["lr_cc"], 2 * (markov - nominal), places=12)

    def test_conditional_coverage_decomposes_exactly(self):
        hits = np.random.default_rng(3).random(2000) < .03
        result = christoffersen(hits, .01)
        self.assertAlmostEqual(result["lr_cc"], kupiec(hits[1:], .01)["lr_uc"] + result["lr_ind"], places=9)
        self.assertAlmostEqual(result["lr_uc_transitions"], kupiec(hits[1:], .01)["lr_uc"], places=9)

    def test_independent_sequence_has_small_statistic(self):
        alternating_free = np.zeros(1000, dtype=bool)
        alternating_free[::100] = True   # isolated exceptions, never consecutive
        result = christoffersen(alternating_free, .01)
        self.assertEqual(result["n11"], 0)
        self.assertLess(result["lr_ind"], 1)

    def test_untestable_edge_cases_are_explicit(self):
        cases = {"zero": [0] * 50, "all": [1] * 50, "only final": [0] * 49 + [1]}
        for label, hits in cases.items():
            with self.subTest(label):
                result = christoffersen(hits, .01)
                self.assertTrue(np.isnan(result["lr_ind"]))
                self.assertTrue(np.isnan(result["p_cc"]))
                self.assertIn("not testable", result["warnings"])

    def test_sparse_transitions_flagged(self):
        hits = [0] * 300
        hits[100] = True
        self.assertIn("weak", christoffersen(hits, .01)["warnings"])

    def test_needs_two_observations(self):
        with self.assertRaises(ValueError):
            christoffersen([1], .01)


class TrafficLightTests(unittest.TestCase):
    def test_rolling_counts_match_naive_loop(self):
        hits = pd.Series(np.random.default_rng(5).random(700) < .02,
                         index=pd.bdate_range("2001-01-01", periods=700))
        rolling = traffic_light(hits)
        naive = [int(hits.iloc[i - 249:i + 1].sum()) for i in range(249, 700)]
        self.assertEqual(rolling["exceptions"].tolist(), naive)
        self.assertEqual(rolling.index[0], hits.index[249])

    def test_zones_and_summary(self):
        hits = np.zeros(300, dtype=bool)
        hits[:10] = True
        rolling = traffic_light(hits)
        self.assertEqual(rolling["zone"].iloc[0], "red")
        self.assertEqual(rolling["zone"].iloc[-1], "green")
        summary = traffic_light_summary(rolling)
        self.assertEqual(summary["windows"], 51)
        self.assertEqual(summary["max_exceptions"], 10)
        self.assertAlmostEqual(summary["share_green"] + summary["share_yellow"] + summary["share_red"], 1)

    def test_only_defined_for_99_percent_and_250_days(self):
        with self.assertRaises(ValueError):
            traffic_light(np.zeros(300, dtype=bool), confidence=.975)
        with self.assertRaises(ValueError):
            traffic_light(np.zeros(300, dtype=bool), window=100)
        with self.assertRaises(ValueError):
            traffic_light(np.zeros(100, dtype=bool))


class BacktestTableTests(unittest.TestCase):
    def test_one_row_per_model_consistent_with_components(self):
        rng = np.random.default_rng(11)
        index = pd.bdate_range("2005-01-03", periods=600)
        loss = pd.Series(rng.normal(0, .01, 600), index=index)
        frame = pd.DataFrame({"loss": loss, "A": .02, "B": .025}, index=index)
        table = backtest_table(frame)
        self.assertEqual(table["model"].tolist(), ["A", "B"])
        hits = frame.loss > frame.A
        self.assertEqual(table.loc[0, "exceptions"], hits.sum())
        self.assertAlmostEqual(table.loc[0, "lr_ind"], christoffersen(hits)["lr_ind"])
        self.assertIn("tl_share_red", table.columns)


if __name__ == "__main__":
    unittest.main()
