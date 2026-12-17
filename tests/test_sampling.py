"""Monte Carlo sampling-uncertainty intervals (blackswan.sampling, D-017)."""
import unittest

import numpy as np

from blackswan.montecarlo import var_es
from blackswan.sampling import _binomial_cdf, exceedance_band, quantile_interval, wilson_interval


class QuantileIntervalTests(unittest.TestCase):
    def test_binomial_cdf_matches_direct_sum(self):
        from math import comb
        n, p = 30, 0.2
        direct = np.cumsum([comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)])
        np.testing.assert_allclose(_binomial_cdf(n, p), direct, atol=1e-12)

    def test_point_is_the_engine_var_and_interval_brackets_it(self):
        losses = np.random.default_rng(1).standard_t(5, 10000)
        point, lo, hi, cov = quantile_interval(losses, 0.99)
        self.assertEqual(point, var_es(losses, 0.99)[0])
        self.assertLessEqual(lo, point)
        self.assertLessEqual(point, hi)
        self.assertGreaterEqual(cov, 0.95)

    def test_frequentist_coverage_on_known_quantile(self):
        # Uniform(0,1): the true 0.99 quantile is 0.99. Coverage over repetitions must be >= ~95%.
        rng = np.random.default_rng(20261216)
        hits = 0
        reps = 1500
        for _ in range(reps):
            _, lo, hi, _ = quantile_interval(rng.random(2000), 0.99)
            hits += lo <= 0.99 <= hi
        rate = hits / reps
        self.assertGreater(rate, 0.93)          # >= 0.95 in expectation; allow simulation error
        self.assertLess(rate, 0.985)            # not absurdly conservative

    def test_small_sample_returns_open_side(self):
        point, lo, hi, cov = quantile_interval(np.arange(20.0), 0.99)
        self.assertIsNone(hi)
        self.assertIsNotNone(lo)

    def test_rejects_bad_input(self):
        for bad in ([], [1.0, np.nan]):
            with self.assertRaises(ValueError):
                quantile_interval(bad, 0.99)
        with self.assertRaises(ValueError):
            quantile_interval([1.0, 2.0], 1.0)


class ExceedanceTests(unittest.TestCase):
    def test_wilson_known_values(self):
        lo, hi = wilson_interval(10, 100)
        self.assertAlmostEqual(lo, 0.0552, places=4)
        self.assertAlmostEqual(hi, 0.1744, places=4)
        lo0, hi0 = wilson_interval(0, 10000)
        self.assertEqual(lo0, 0.0)
        self.assertGreater(hi0, 0.0)

    def test_band_is_pointwise_and_counts_strict_exceedances(self):
        losses = np.array([0.1, 0.2, 0.2, 0.3, 0.5])
        p, lo, hi, counts = exceedance_band(losses, [0.0, 0.2, 0.5])
        np.testing.assert_array_equal(counts, [5, 2, 0])
        np.testing.assert_allclose(p, [1.0, 0.4, 0.0])
        self.assertTrue(np.all(lo <= p) and np.all(p <= hi))


if __name__ == "__main__":
    unittest.main()
