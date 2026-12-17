import unittest

import numpy as np
import pandas as pd

from blackswan import montecarlo as mc
from tests.test_integration import synthetic_panel


def direct_calibration(rows, weights, center=0.0):
    rows = np.atleast_2d(np.asarray(rows, dtype=float))
    rows = rows - rows.mean(axis=0)
    cov = np.atleast_2d(np.cov(rows, rowvar=False, ddof=0))
    labels = tuple(f"I{i}" for i in range(rows.shape[1]))
    return mc.Calibration(labels, np.asarray(weights, float), center, cov, rows, "", "", len(rows), False)


class EstimatorTests(unittest.TestCase):
    def test_var_es_integer_tail(self):
        losses = np.arange(1, 101, dtype=float)          # 1..100
        var, es = mc.var_es(losses, 0.95)
        self.assertEqual(var, 95.0)                        # 95th smallest
        self.assertAlmostEqual(es, np.mean([96, 97, 98, 99, 100]))

    def test_var_es_fractional_tail_and_ties(self):
        var, es = mc.var_es(np.arange(1, 11, dtype=float), 0.75)   # tail mass 2.5 observations
        self.assertEqual(var, 8.0)
        self.assertAlmostEqual(es, (9 + 10 + 0.5 * 8) / 2.5)
        tied = np.array([0, 0, 0, 0, 0, 0, 0, 5, 5, 5], dtype=float)
        var, es = mc.var_es(tied, 0.8)                     # VaR sits inside a block of ties
        self.assertEqual(var, 5.0)
        self.assertAlmostEqual(es, 5.0)
        constant = np.full(50, 3.0)
        self.assertEqual(mc.var_es(constant, 0.99), (3.0, 3.0))

    def test_es_never_below_var(self):
        rng = np.random.default_rng(1)
        for _ in range(20):
            sample = rng.standard_t(3, size=rng.integers(50, 500))
            for alpha in (0.9, 0.95, 0.975, 0.99):
                var, es = mc.var_es(sample, alpha)
                self.assertGreaterEqual(es, var - 1e-12)


class StressTests(unittest.TestCase):
    def setUp(self):
        a = np.array([[1.0, 0.3, 0.1], [0.3, 2.0, -0.4], [0.1, -0.4, 1.5]])
        self.cov = a @ a.T * 1e-4

    def test_identities(self):
        np.testing.assert_allclose(mc.stressed_covariance(self.cov, 1.0, 0.0), self.cov)
        np.testing.assert_array_equal(mc.stress_map(self.cov), np.eye(3))
        full = mc.stressed_covariance(self.cov, 1.0, 1.0)
        sd = np.sqrt(np.diag(self.cov))
        np.testing.assert_allclose(full, np.outer(sd, sd))     # every correlation = 1
        np.testing.assert_allclose(mc.stressed_covariance(self.cov, 2.0, 0.0), 4 * self.cov)

    def test_stressed_matrix_psd_and_map_hits_target(self):
        for k, lam in [(1.5, 0.0), (1.0, 0.5), (2.0, 0.8), (0.7, 0.3)]:
            target = mc.stressed_covariance(self.cov, k, lam)
            self.assertGreaterEqual(np.linalg.eigvalsh(target).min(), -1e-15)
            t = mc.stress_map(self.cov, k, lam)
            np.testing.assert_allclose(t @ self.cov @ t.T, target, rtol=1e-9, atol=1e-15)
            np.testing.assert_allclose(t, t.T, atol=1e-12)

    def test_stress_map_is_order_invariant_and_scales_for_volatility(self):
        np.testing.assert_allclose(mc.stress_map(self.cov, 1.7, 0.0), 1.7 * np.eye(3))
        perm = [2, 0, 1]
        t = mc.stress_map(self.cov, 1.3, 0.6)
        tp = mc.stress_map(self.cov[np.ix_(perm, perm)], 1.3, 0.6)
        np.testing.assert_allclose(tp, t[np.ix_(perm, perm)], atol=1e-12)
        near_singular = np.array([[1.0, 1.0], [1.0, 1.0 + 1e-14]]) * 1e-4
        try:                                       # either exact or refused, never silently approximate
            t = mc.stress_map(near_singular, 1.0, 0.5)
            target = mc.stressed_covariance(near_singular, 1.0, 0.5)
            self.assertLess(np.linalg.norm(t @ near_singular @ t.T - target) / np.linalg.norm(target), 1e-8)
        except ValueError:
            pass

    def test_full_correlation_removes_diversification(self):
        cal = direct_calibration(np.random.default_rng(0).standard_normal((400, 3)) * 0.01, [0.2, 0.3, 0.5])
        s = mc.stressed_covariance(cal.cov, 1.0, 1.0)
        sd = np.sqrt(np.diag(s))
        self.assertAlmostEqual(cal.weights @ sd / np.sqrt(cal.weights @ s @ cal.weights), 1.0, places=6)

    def test_bootstrap_unstressed_pool_is_untouched(self):
        cal = direct_calibration(np.random.default_rng(2).standard_normal((300, 3)) * 0.01, [1 / 3] * 3)
        transform = mc.stress_map(cal.cov, 1.0, 0.0)
        np.testing.assert_array_equal(cal.rows @ transform.T, cal.rows)


class GeneratorTests(unittest.TestCase):
    def test_every_generator_reproduces_the_covariance(self):
        # Engine-level check of Student-t scaling W = (nu - 2)/chi2: with tiny volatilities the portfolio
        # log return is w'x to second order, so its variance must equal w'Sigma w for each weight vector
        # (single holdings recover variances; the 50/50 mix recovers the covariance).
        rng = np.random.default_rng(3)
        rows = rng.standard_normal((2000, 2)) @ np.array([[2.0, 0.0], [1.0, 1.5]]).T * 1e-4
        for weights in ([1.0, 0.0], [0.0, 1.0], [0.5, 0.5]):
            cal = direct_calibration(rows, weights)
            target = cal.weights @ cal.cov @ cal.weights
            for generator, nu in (("gaussian", None), ("student_t", 5.0), ("bootstrap", None)):
                sim = mc.simulate(cal, mc.Settings(generator, 1, 400000, 11, nu=nu))
                ratio = np.var(np.log1p(sim.horizon_return)) / target
                self.assertAlmostEqual(ratio, 1.0, delta=0.04, msg=f"{generator} {weights}")

    def test_nu_estimation_recovers_known_value_and_flags_boundary(self):
        rng = np.random.default_rng(5)
        n, nu = 6000, 5.0
        z = rng.standard_normal((n, 3)) * np.sqrt((nu - 2) / rng.chisquare(nu, n))[:, None] * 0.01
        cal = direct_calibration(z, [1 / 3] * 3)
        estimate, boundary = mc.estimate_nu(cal.rows, cal.cov)
        self.assertIsNone(boundary)
        self.assertLess(abs(estimate - nu), 1.0)
        gaussian = direct_calibration(rng.standard_normal((6000, 3)) * 0.01, [1 / 3] * 3)
        estimate, boundary = mc.estimate_nu(gaussian.rows, gaussian.cov)
        self.assertGreater(estimate, 20)
        if estimate == mc.NU_GRID[-1]:
            self.assertEqual(boundary, "upper")

    def test_no_return_below_minus_100_percent_under_extreme_stress(self):
        cal = direct_calibration(np.random.default_rng(6).standard_t(3, (500, 3)) * 0.05, [1 / 3] * 3)
        for generator in mc.GENERATORS:
            sim = mc.simulate(cal, mc.Settings(generator, 63, 2000, 1, vol_multiplier=3.0, corr_stress=1.0))
            self.assertGreater(sim.min_simple_return, -1.0)
            self.assertTrue((sim.values > 0).all())

    def test_bootstrap_blocks_are_contiguous_and_wrap(self):
        n = 37
        rows = (np.arange(n) - (n - 1) / 2)[:, None] * 1e-4
        cal = direct_calibration(rows, [1.0])
        sim = mc.simulate(cal, mc.Settings("bootstrap", 25, 500, 9))
        daily = np.log(sim.values[:, 1:] / sim.values[:, :-1])
        index = np.rint(daily / 1e-4 + (n - 1) / 2).astype(int)
        self.assertTrue(((index >= 0) & (index < n)).all())
        for day in range(1, 25):
            if day % mc.BLOCK:
                np.testing.assert_array_equal(index[:, day], (index[:, day - 1] + 1) % n)

    def test_seed_reproducibility(self):
        cal = direct_calibration(np.random.default_rng(7).standard_normal((300, 2)) * 0.01, [0.5, 0.5])
        for generator in mc.GENERATORS:
            a = mc.simulate(cal, mc.Settings(generator, 10, 500, 42))
            b = mc.simulate(cal, mc.Settings(generator, 10, 500, 42))
            np.testing.assert_array_equal(a.values, b.values)


class CompoundingAndAttributionTests(unittest.TestCase):
    def _fixed_path_cal(self, returns):
        # One-row pool and zero covariance is not simulable; use a bootstrap pool of identical rows instead.
        logs = np.log1p(np.asarray(returns, float))
        cal = mc.Calibration(("A", "B"), np.array([0.6, 0.4]), 0.0, np.eye(2) * 1e-20, np.tile(logs, (40, 1)),
                             "", "", 40, False)
        return cal

    def test_daily_rebalancing_compounds_exactly(self):
        cal = self._fixed_path_cal([0.02, -0.05])
        sim = mc.simulate(cal, mc.Settings("bootstrap", 5, 100, 1, rebalancing="daily"), initial=1000.0)
        expected = 1000 * (1 + 0.6 * 0.02 + 0.4 * -0.05) ** 5
        np.testing.assert_allclose(sim.values[:, -1], expected)

    def test_buy_and_hold_compounds_exactly(self):
        cal = self._fixed_path_cal([0.02, -0.05])
        sim = mc.simulate(cal, mc.Settings("bootstrap", 5, 100, 1, rebalancing="buy_and_hold"), initial=1000.0)
        expected = 1000 * (0.6 * 1.02 ** 5 + 0.4 * 0.95 ** 5)
        np.testing.assert_allclose(sim.values[:, -1], expected)
        np.testing.assert_allclose(sim.contributions[0], [600 * (1.02 ** 5 - 1), 400 * (0.95 ** 5 - 1)])

    def test_attribution_reconciles_for_every_generator_and_convention(self):
        cal = direct_calibration(np.random.default_rng(8).standard_t(4, (500, 4)) * 0.02, [0.4, 0.3, 0.2, 0.1])
        for generator in mc.GENERATORS:
            for rebalancing in ("daily", "buy_and_hold"):
                sim = mc.simulate(cal, mc.Settings(generator, 21, 1000, 3, rebalancing=rebalancing,
                                                   vol_multiplier=1.5, corr_stress=0.5), initial=250000.0)
                np.testing.assert_allclose(sim.contributions.sum(axis=1), sim.values[:, -1] - 250000.0,
                                           rtol=1e-10, atol=1e-6)

    def test_one_day_gaussian_matches_exact_moments(self):
        cal = direct_calibration(np.random.default_rng(9).standard_normal((800, 3)) * 0.015, [0.5, 0.25, 0.25],
                                 center=mc.daily_log_center(0.08))
        sim = mc.simulate(cal, mc.Settings("gaussian", 1, 400000, 2, vol_multiplier=1.3, corr_stress=0.4))
        mean, sd = mc.lognormal_one_day_moments(cal, 1.3, 0.4)
        r = sim.horizon_return
        self.assertLess(abs(r.mean() - mean), 4 * sd / np.sqrt(len(r)))
        self.assertAlmostEqual(r.std() / sd, 1.0, delta=0.01)

    def test_expected_return_is_assumed_return_under_stress(self):
        # Gaussian, one day: E[1 + r_portfolio] = (1 + R)^(1/252) exactly, whatever the stress
        cal = direct_calibration(np.random.default_rng(10).standard_normal((800, 3)) * 0.02, [0.5, 0.3, 0.2],
                                 center=mc.daily_log_center(0.0))
        for k, lam in [(1.0, 0.0), (2.5, 0.0), (1.0, 1.0)]:
            mean, sd = mc.lognormal_one_day_moments(cal, k, lam)
            self.assertAlmostEqual(mean, 0.0, places=15)
            sim = mc.simulate(cal, mc.Settings("gaussian", 1, 400000, 4, vol_multiplier=k, corr_stress=lam))
            self.assertLess(abs(sim.horizon_return.mean()), 4 * sd / np.sqrt(400000))

    def test_every_generator_has_the_same_log_mean(self):
        # The binding centering rule: E[x_i] = ln(1 + R)/252 - S'_ii/2 for every generator. Exact over the pool
        # for the bootstrap; within Monte Carlo error for the parametric generators (one holding, one day).
        rows = np.random.default_rng(11).standard_t(4, (600, 1)) * 0.02
        cal = direct_calibration(rows, [1.0], center=mc.daily_log_center(0.08))
        for k in (1.0, 2.0):
            target = mc.drift(cal, mc.stressed_covariance(cal.cov, k, 0.0))[0]
            sd = np.sqrt(cal.cov[0, 0]) * k
            for generator, nu in (("gaussian", None), ("student_t", 5.0), ("bootstrap", None)):
                sim = mc.simulate(cal, mc.Settings(generator, 1, 200000, 12, vol_multiplier=k, nu=nu))
                x = np.log1p(sim.horizon_return)
                self.assertLess(abs(x.mean() - target), 5 * sd / np.sqrt(len(x)), msg=f"{generator} k={k}")
            pool = cal.rows @ mc.stress_map(cal.cov, k, 0.0).T + mc.drift(cal, mc.stressed_covariance(cal.cov, k, 0.0))
            self.assertAlmostEqual(pool.mean(), target, places=15)

    def test_tail_attribution_reconciles_to_tail_loss(self):
        cal = direct_calibration(np.random.default_rng(13).standard_t(3, (500, 3)) * 0.02, [0.5, 0.3, 0.2])
        for rebalancing in ("daily", "buy_and_hold"):
            sim = mc.simulate(cal, mc.Settings("student_t", 21, 5000, 2, rebalancing=rebalancing, nu=4.0,
                                               vol_multiplier=1.5, corr_stress=0.4), initial=1e6)
            worst = np.argsort(sim.values[:, -1])[:50]
            tail_loss = (1e6 - sim.values[worst, -1]).mean() / 1e6
            self.assertAlmostEqual(-mc.tail_attribution(sim, 0.01).sum(), tail_loss, places=10)

    def test_annual_return_conversion(self):
        self.assertAlmostEqual(np.exp(252 * mc.daily_log_center(0.07)), 1.07)
        self.assertEqual(mc.daily_log_center(0.0), 0.0)
        with self.assertRaises(ValueError):
            mc.daily_log_center(-1.0)


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = synthetic_panel(end="2024-12-31")
        cls.panel.loc["2021-01-01":] = 0.5          # extreme reserved-period values must never be used

    def test_calibration_never_uses_reserved_period(self):
        w = {c: 1 / 3 for c in self.panel.columns}
        cal = mc.calibrate(self.panel, w, end="2024-12-31")
        self.assertLessEqual(pd.Timestamp(cal.end), pd.Timestamp("2020-12-31"))
        self.assertLess(np.abs(cal.rows).max(), np.log1p(0.5) - 0.1)

    def test_centering_applies_to_every_generator(self):
        w = {c: 1 / 3 for c in self.panel.columns}
        cal = mc.calibrate(self.panel, w, annual_return=0.10)
        self.assertAlmostEqual(cal.center, mc.daily_log_center(0.10))
        np.testing.assert_allclose(cal.rows.mean(axis=0), 0.0, atol=1e-15)
        stressed = mc.stressed_covariance(cal.cov, 2.0, 0.5)
        np.testing.assert_allclose(mc.drift(cal, stressed), cal.center - np.diag(stressed) / 2)

    def test_short_window_rejected_and_flagged(self):
        w = {c: 1 / 3 for c in self.panel.columns}
        with self.assertRaises(ValueError):
            mc.calibrate(self.panel, w, start="2020-10-01", end="2020-11-15")
        cal = mc.calibrate(self.panel, w, start="2020-03-01", end="2020-08-31")
        self.assertTrue(any("Short" in note for note in cal.notes))

    def test_singular_covariance_is_regularized(self):
        panel = self.panel.copy()
        panel["Dup"] = panel.iloc[:, 0]
        cal = mc.calibrate(panel, {c: 0.25 for c in panel.columns})
        self.assertTrue(cal.regularized)
        sim = mc.simulate(cal, mc.Settings("gaussian", 5, 500, 1))
        self.assertTrue(np.isfinite(sim.values).all())

    def test_common_random_numbers_in_stress_comparison(self):
        w = {c: 1 / 3 for c in self.panel.columns}
        cal = mc.calibrate(self.panel, w)
        settings = mc.Settings("gaussian", 10, 2000, 5, vol_multiplier=1.5, corr_stress=0.6)
        table = mc.stress_comparison(cal, settings).set_index("case")
        base = mc.simulate(cal, mc.Settings("gaussian", 10, 2000, 5))
        self.assertAlmostEqual(table.loc["Baseline", "es"], mc.var_es(-base.horizon_return, 0.975)[1])
        self.assertGreater(table.loc["Volatility shock", "es"], table.loc["Baseline", "es"])
        self.assertGreater(table.loc["Both", "es"], table.loc["Volatility shock", "es"])

    def test_walk_forward_is_chronological_and_capped(self):
        w = {c: 1 / 3 for c in self.panel.columns}
        frame, summary = mc.walk_forward_validation(self.panel, w, "gaussian", horizon=21, paths=300)
        self.assertGreaterEqual(frame.index.min(), pd.Timestamp("1987-01-01"))
        self.assertLessEqual(frame["end"].max(), pd.Timestamp("2020-12-31"))
        self.assertTrue(frame.index.is_monotonic_increasing)
        self.assertTrue((frame.index[1:] > frame["end"].iloc[:-1].to_numpy()).all())   # non-overlapping
        self.assertEqual(list(summary["level"]), [0.95, 0.99])
        self.assertIn("p_ind", summary.columns)


class NumericalSafeguardTests(unittest.TestCase):
    """Review 2026-12-16, section 4: exact or refused, never silently approximated."""

    def test_unreachable_stress_is_refused(self):
        rank_one = np.array([[1.0, -1.0], [-1.0, 1.0]])           # target at lam = 0.5 is the identity
        with self.assertRaises(ValueError):
            mc.stress_map(rank_one, 1.0, 0.5)
        with self.assertRaises(ValueError):
            mc.stress_map(np.array([[1.0, -1.0 + 1e-14], [-1.0 + 1e-14, 1.0]]), 1.0, 0.5)

    def test_full_breakdown_is_exact_for_every_generator(self):
        cal = direct_calibration(np.random.default_rng(4).standard_normal((500, 4)) * 0.01, [0.25] * 4)
        target = mc.stressed_covariance(cal.cov, 1.5, 1.0)
        self.assertLess(np.linalg.matrix_rank(target, tol=1e-12 * np.abs(target).max()), 2)
        factor = mc.covariance_factor(target)
        np.testing.assert_allclose(factor @ factor.T, target, rtol=1e-8, atol=1e-14)
        t = mc.stress_map(cal.cov, 1.5, 1.0)
        np.testing.assert_allclose(np.cov(cal.rows @ t.T, rowvar=False, ddof=0), target, rtol=1e-8, atol=1e-14)

    def test_bootstrap_pool_has_exactly_the_target_covariance(self):
        cal = direct_calibration(np.random.default_rng(5).standard_normal((60, 3)) * 0.01, [1 / 3] * 3)
        np.testing.assert_allclose(np.cov(cal.rows, rowvar=False, ddof=0), cal.cov, rtol=1e-12)
        for k, lam in ((1.0, 0.0), (1.4, 0.0), (1.0, 0.5), (2.0, 0.8)):
            t = mc.stress_map(cal.cov, k, lam)
            np.testing.assert_allclose(np.cov(cal.rows @ t.T, rowvar=False, ddof=0),
                                       mc.stressed_covariance(cal.cov, k, lam), rtol=1e-9, atol=1e-16)

    def test_zero_variance_holding_is_rejected(self):
        panel = synthetic_panel(end="2020-12-31")
        panel["Flat"] = 0.0
        with self.assertRaises(ValueError):
            mc.calibrate(panel, {c: 0.25 for c in panel.columns})

    def test_invalid_settings_are_rejected(self):
        for kwargs in ({"nu": 2.0}, {"nu": float("inf")}, {"vol_multiplier": 0.0}, {"vol_multiplier": float("nan")},
                       {"corr_stress": 1.2}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                mc.Settings("student_t", **kwargs)
        cal = direct_calibration(np.random.default_rng(6).standard_normal((200, 2)) * 0.01, [0.5, 0.5])
        for initial in (0.0, -1.0, float("nan")):
            with self.assertRaises(ValueError):
                mc.simulate(cal, mc.Settings("gaussian", 1, 100, 1), initial)

    def test_overflow_stops_the_run_instead_of_clipping(self):
        cal = direct_calibration(np.random.default_rng(7).standard_normal((200, 2)) * 0.01, [0.5, 0.5], center=800.0)
        with self.assertRaises(ValueError):
            mc.simulate(cal, mc.Settings("gaussian", 5, 1000, 1))

    def test_walk_forward_refuses_insufficient_warm_up(self):
        panel = synthetic_panel(end="2020-12-31")
        with self.assertRaises(ValueError):
            mc.walk_forward_validation(panel, {c: 1 / 3 for c in panel.columns}, "gaussian", window=5000, paths=200)


if __name__ == "__main__":
    unittest.main()
