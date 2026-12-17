import unittest
from statistics import NormalDist

import numpy as np
import pandas as pd

from blackswan import intelligence as mi
from blackswan.analytics import development_panel, forecast_frame
from blackswan.risk import portfolio_loss
from tests.test_integration import synthetic_panel

W = {"A": 0.5, "B": 0.3, "C": 0.2}


class ModelSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        full = synthetic_panel(end="2024-12-31")
        cls.panel = full.loc[:"2020-12-31"]
        cls.panel.columns = list("ABC")
        cls.weights = {"A": 0.5, "B": 0.3, "C": 0.2}
        cls.ms = mi.model_set(cls.panel, cls.weights)
        cls.full = full.copy()
        cls.full.columns = list("ABC")

    def test_identity_anchors(self):
        base = forecast_frame(self.panel, self.weights)
        for model in ("Gaussian", "EWMA Gaussian", "Historical"):
            np.testing.assert_allclose(self.ms.var99[model], base[model], rtol=0, atol=1e-12)
        eq = mi.model_set(self.panel, None)
        base = forecast_frame(self.panel, None)
        np.testing.assert_allclose(eq.var99["Gaussian"], base["Gaussian"], rtol=0, atol=1e-12)
        np.testing.assert_allclose(eq.var99["EWMA Gaussian"], base["EWMA Gaussian"], rtol=0, atol=1e-12)

    def test_single_holding_mixed_cells_collapse(self):
        one = mi.model_set(self.panel, {"A": 1.0}).var99
        np.testing.assert_allclose(one["V1C0"], one["EWMA Gaussian"], rtol=1e-12)
        np.testing.assert_allclose(one["V0C1"], one["Gaussian"], rtol=1e-12)

    def test_mixed_cells_match_direct_construction(self):
        research = development_panel(self.panel)
        r = research[list("ABC")].to_numpy()
        w = np.array([0.5, 0.3, 0.2])
        date = self.ms.var99.index[1234]
        t = research.index.get_loc(date)
        block = r[t - 500:t]
        m = block.T @ block / 500
        lam = 0.94 ** np.arange(499, -1, -1)
        e = (block * (lam / lam.sum())[:, None]).T @ block
        sm, se = np.sqrt(np.diag(m)), np.sqrt(np.diag(e))
        rm, re = m / np.outer(sm, sm), e / np.outer(se, se)
        z = NormalDist().inv_cdf(0.99)
        for col, s, rho in (("V1C0", se, rm), ("V0C1", sm, re)):
            cov = np.outer(s, s) * rho
            self.assertAlmostEqual(self.ms.var99.loc[date, col], z * np.sqrt(w @ cov @ w), places=13)

    def test_fhs_matches_direct_recursion_and_has_no_lookahead(self):
        loss = portfolio_loss(development_panel(self.panel), self.weights).to_numpy()
        dates = development_panel(self.panel).index
        s2 = np.mean(loss[:250] ** 2)
        sig = np.empty(len(loss))
        for s in range(250, len(loss)):
            sig[s] = np.sqrt(s2)
            s2 = 0.94 * s2 + 0.06 * loss[s] ** 2
        date = self.ms.var99.index[2000]
        t = dates.get_loc(date)
        resid = loss[t - 500:t] / sig[t - 500:t]
        self.assertAlmostEqual(self.ms.var99.loc[date, "FHS"], sig[t] * np.sort(resid)[495], places=13)
        expected_es = sig[t] * (np.sort(resid)[::-1][:12].sum() + 0.5 * np.sort(resid)[::-1][12]) / 12.5
        self.assertAlmostEqual(self.ms.es.loc[date, "FHS ES"], expected_es, places=13)
        self.assertAlmostEqual(self.ms.es.loc[date, "FHS VaR"], sig[t] * np.sort(resid)[487], places=13)  # D-016
        shocked = self.panel.copy()
        shocked.loc[date] = -0.4
        again = mi.model_set(shocked, self.weights)
        for frame, other in ((self.ms.var99, again.var99), (self.ms.es, again.es)):
            np.testing.assert_array_equal(frame.drop(columns="loss").loc[:date], other.drop(columns="loss").loc[:date])
        pd.testing.assert_frame_equal(self.ms.states.loc[:date], again.states.loc[:date])

    def test_reserved_period_never_used(self):
        shocked = self.full.copy()
        shocked.loc["2021-01-01":] = 0.5
        other = mi.model_set(shocked, self.weights)
        self.assertLessEqual(other.var99.index.max(), pd.Timestamp("2020-12-31"))
        pd.testing.assert_frame_equal(other.var99, self.ms.var99)
        pd.testing.assert_frame_equal(other.es, self.ms.es)

    def test_es_conventions(self):
        es = self.ms.es
        ratio = es["Gaussian ES"] / es["Gaussian sigma"]
        z = NormalDist().inv_cdf(0.975)
        np.testing.assert_allclose(ratio, NormalDist().pdf(z) / 0.025)
        for m in mi.ES_MODELS:
            self.assertTrue((es[f"{m} ES"] >= es[f"{m} VaR"]).all(), m)

    def test_975_rank_is_coherent_with_fractional_es(self):
        # D-016: rank ceil(500 x 0.975) = 488. The review's counterexample (488 zeros, then 12 ones) gave
        # VaR 1 > ES 0.96 under the old rank 489; now VaR = 0 <= ES = 0.96.
        self.assertEqual(mi._es_var_rank(), 488)
        self.assertEqual(mi._rank(0.99), 496)                     # 99% baseline rank unchanged
        x = np.r_[np.zeros(488), np.ones(12)]
        var = np.sort(x)[mi._es_var_rank() - 1]
        self.assertEqual(var, 0.0)
        self.assertAlmostEqual(mi.tail_mean(x[None, :])[0], 0.96)
        history = self.ms.var99["loss"]
        date = self.ms.es.index[1500]
        prior = development_panel(self.panel)
        loss = portfolio_loss(prior, self.weights).loc[:date].iloc[-501:-1].to_numpy()
        self.assertAlmostEqual(self.ms.es.loc[date, "Historical VaR"], np.sort(loss)[487], places=15)

    def test_nondefault_window_reaches_fhs_and_ranks(self):
        ms = mi.model_set(self.panel, self.weights, window=300)
        date = ms.var99.index[1000]
        loss = portfolio_loss(development_panel(self.panel), self.weights).loc[:date].iloc[-301:-1].to_numpy()
        self.assertAlmostEqual(ms.var99.loc[date, "Historical"], np.sort(loss)[mi._rank(0.99, 300) - 1], places=15)
        self.assertAlmostEqual(ms.es.loc[date, "Historical VaR"], np.sort(loss)[mi._es_var_rank(0.975, 300) - 1],
                               places=15)
        self.assertFalse(ms.var99["FHS"].equals(self.ms.var99["FHS"]))   # FHS uses the 300-day window too

    def test_scorers_refuse_reserved_dates_and_incomplete_inputs(self):
        from blackswan.holdout import HoldoutLocked
        var99, es, states = self.ms.var99, self.ms.es, self.ms.states
        reserved = lambda f: f.set_axis(f.index[:-1].append(pd.DatetimeIndex(["2021-01-04"])))  # noqa: E731
        calls = {"var_scorecard": lambda v, e, s: mi.var_scorecard(v),
                 "es_scorecard": lambda v, e, s: mi.es_scorecard(e, repetitions=50),
                 "reliability": lambda v, e, s: mi.reliability(v, s),
                 "breach_anatomy": lambda v, e, s: mi.breach_anatomy(v),
                 "contrasts": lambda v, e, s: mi.contrasts({"a": v}, repetitions=50)}
        for name, call in calls.items():
            with self.assertRaises(HoldoutLocked, msg=name):
                call(reserved(var99), reserved(es), reserved(states))
            missing_v, missing_e = var99.copy(), es.copy()
            missing_v.iloc[100, 1] = np.nan                  # a missing forecast must not count as a non-breach
            missing_e.iloc[100, 1] = np.nan
            with self.assertRaises(ValueError, msg=name):
                call(missing_v, missing_e, states)
            dup_v, dup_e = var99.copy(), es.copy()
            dup_v.index = dup_v.index[:1].append(dup_v.index[:-1])
            dup_e.index = dup_v.index
            with self.assertRaises(ValueError, msg=name):
                call(dup_v, dup_e, states.set_axis(dup_v.index))

    def test_model_set_requires_every_development_date(self):
        short = self.panel.loc["1985-06-01":]                    # warm-up too short for 1987-01-02
        with self.assertRaises(ValueError):
            mi.model_set(short, self.weights)

    def test_states_are_ex_ante_and_complete(self):
        s = self.ms.states
        self.assertTrue(set(s["vol_state"]).issubset(mi.VOL_STATES))
        self.assertTrue(set(s["corr_state"]).issubset(mi.CORR_STATES))
        loss = self.ms.var99["loss"]
        date = s.index[3000]
        prior = loss.loc[:date].iloc[-22:-1]
        sigma = self.ms.var99.loc[date, "Gaussian"] / NormalDist().inv_cdf(0.99)
        self.assertAlmostEqual(s.loc[date, "vol_ratio"], np.sqrt(np.mean(prior ** 2)) / sigma, places=12)

    def test_breach_anatomy_partitions_base_breaches(self):
        a = mi.breach_anatomy(self.ms.var99)
        self.assertEqual(a["removed_by_volatility"] + a["removed_only_by_correlation"] + a["not_removed"],
                         a["base_breaches"])
        self.assertLessEqual(a["not_removed_but_fhs_holds"], a["not_removed"])

    def test_reliability_partitions_days(self):
        table = mi.reliability(self.ms.var99, self.ms.states)
        per_state = table[table["condition"] != "All conditions"].groupby("model")["breaches"].sum()
        overall = table[table["condition"] == "All conditions"].set_index("model")["breaches"]
        pd.testing.assert_series_equal(per_state.sort_index(), overall.sort_index(), check_names=False)
        self.assertTrue((table["ratio_lower"] <= table["ratio"]).all() and (table["ratio"] <= table["ratio_upper"]).all())


class ScoringTests(unittest.TestCase):
    def test_baseline_score_refuses_missing_forecasts(self):
        from blackswan.risk import score
        idx = pd.bdate_range("1990-01-01", periods=2)
        with self.assertRaises(ValueError):
            score(pd.DataFrame({"loss": [0.01, 0.02], "A": [0.015, np.nan]}, index=idx))

    def test_mcneil_frey_p_value_is_never_zero(self):
        loss = np.r_[np.zeros(200), np.full(20, 5.0)]
        result = mi.mcneil_frey(loss, np.full_like(loss, 1.0), np.full_like(loss, 2.0), np.ones_like(loss),
                                repetitions=999)
        self.assertGreaterEqual(result["p_value"], 1 / 1000)
        with self.assertRaises(ValueError):
            mi.mcneil_frey(loss, np.full_like(loss, 1.0), np.full_like(loss, 2.0), np.zeros_like(loss))

    def test_tail_mean_fractional(self):
        x = np.arange(1, 501, dtype=float)[None, :]
        self.assertAlmostEqual(mi.tail_mean(x)[0], (sum(range(489, 501)) + 0.5 * 488) / 12.5)

    def test_fz0_hand_value_and_sign_convention(self):
        # Breach: L = 3 > VaR = 2, ES = 2.5, a = 0.025: y = -3, v = -2, e = -2.5
        expected = -(1 / (0.025 * -2.5)) * 1 * (-2 + 3) + (-2 / -2.5) + np.log(2.5) - 1
        self.assertAlmostEqual(mi.fz0([3.0], [2.0], [2.5])[0], expected)
        # Strict consistency: the true (VaR, ES) of the loss distribution scores best on average
        losses = np.random.default_rng(0).standard_normal(400000)
        z = NormalDist().inv_cdf(0.975)
        true_var, true_es = z, NormalDist().pdf(z) / 0.025
        best = mi.fz0(losses, np.full_like(losses, true_var), np.full_like(losses, true_es)).mean()
        # Perturbations stay inside FZ0's valid domain ES >= VaR (true ES / VaR = 1.19).
        for scale_v, scale_e in [(0.8, 1), (1.15, 1), (1, 0.98), (1, 1.2), (0.8, 0.8), (1.25, 1.25)]:
            other = mi.fz0(losses, np.full_like(losses, true_var * scale_v),
                           np.full_like(losses, true_es * scale_e)).mean()
            self.assertLess(best, other, (scale_v, scale_e))
        with self.assertRaises(ValueError):
            mi.fz0([1.0], [1.0], [0.0])
        with self.assertRaises(ValueError):                  # incoherent pair: refused, never altered
            mi.fz0([1.0], [2.0], [1.5])
        with self.assertRaises(ValueError):
            mi.fz0([1.0], [np.nan], [1.5])

    def test_mcneil_frey_detects_understated_es(self):
        rng = np.random.default_rng(1)
        loss = rng.standard_t(4, 20000) / np.sqrt(2)          # unit variance
        z = 2.0
        tail = loss[loss > z]
        good = mi.mcneil_frey(loss, np.full_like(loss, z), np.full_like(loss, tail.mean()), np.ones_like(loss))
        bad = mi.mcneil_frey(loss, np.full_like(loss, z), np.full_like(loss, 0.8 * tail.mean()), np.ones_like(loss))
        self.assertGreater(good["p_value"], 0.2)
        self.assertLess(bad["p_value"], 0.01)
        self.assertGreater(bad["severity_ratio"], 1.0)

    def test_clopper_pearson(self):
        lo, hi = mi.clopper_pearson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 1 - 0.025 ** (1 / 10), places=8)
        lo, hi = mi.clopper_pearson(5, 100)
        self.assertLess(lo, 0.05)
        self.assertGreater(hi, 0.05)
        from blackswan.backtests import binomial_cdf, binomial_sf
        for x, n, p in [(0, 50, 0.01), (7, 1633, 0.01), (205, 8570, 0.01), (30, 300, 0.2)]:
            self.assertAlmostEqual(mi._binomial_tail(x, n, p, upper=False), binomial_cdf(x, n, p), places=9)
            self.assertAlmostEqual(mi._binomial_tail(x, n, p, upper=True), binomial_sf(x, n, p), places=9)
        lo, hi = mi.clopper_pearson(205, 8570)
        self.assertAlmostEqual(binomial_sf(205, 8570, lo), 0.025, places=6)
        self.assertAlmostEqual(binomial_cdf(205, 8570, hi), 0.025, places=6)

    def test_block_bootstrap_matches_existing_resampler(self):
        from blackswan.uncertainty import score_intervals
        rng = np.random.default_rng(3)
        idx = pd.bdate_range("1990-01-01", periods=1500)
        frame = pd.DataFrame({"loss": rng.standard_normal(1500) * 0.01, "Gaussian": 0.023, "Alt": 0.02}, index=idx)
        ref = score_intervals(frame, block_lengths=(20,), repetitions=500, seed=9)
        from blackswan.risk import quantile_loss
        gap = 10000 * (quantile_loss(frame.loss, frame.Alt) - quantile_loss(frame.loss, frame.Gaussian))
        boot = mi.block_bootstrap_means(gap, 20, 500, 9)
        self.assertAlmostEqual(np.quantile(boot, 0.025), ref.loc[0, "lower_bp"], places=12)
        self.assertAlmostEqual(np.quantile(boot, 0.975), ref.loc[0, "upper_bp"], places=12)


class ContrastTests(unittest.TestCase):
    def _frame(self, seed, corr_matters=True):
        rng = np.random.default_rng(seed)
        idx = pd.bdate_range("1990-01-01", periods=3000)
        loss = rng.standard_t(4, 3000) * 0.01
        g = np.full(3000, 0.025)
        v1 = 0.025 + 0.01 * np.abs(loss)
        return pd.DataFrame({"loss": loss, "Gaussian": g, "V1C0": v1,
                             "V0C1": g * (1.05 if corr_matters else 1.0),
                             "EWMA Gaussian": v1 * (1.05 if corr_matters else 1.0),
                             "Historical": g, "FHS": g}, index=idx)

    def test_identities_and_null_correlation_effect(self):
        frames = {"equal_49": self._frame(1), "tech_comms": self._frame(2, corr_matters=False),
                  "fin_re": self._frame(3)}
        table, draws, point = mi.contrasts(frames, repetitions=300)
        t = table.set_index(["portfolio", "contrast"])["estimate"]
        for key in frames:
            self.assertAlmostEqual(t[(key, "V")] + t[(key, "C")], t[(key, "T")], places=10)
            self.assertAlmostEqual(t[(key, "V-C")], t[(key, "V")] - t[(key, "C")], places=10)
        self.assertAlmostEqual(t[("tech_comms", "C")], 0.0, places=12)
        self.assertAlmostEqual(t[("tech_comms", "I")], 0.0, places=12)
        result = mi.hypotheses(table, draws, point)
        self.assertEqual(list(result.index), ["H1", "H2", "H3"])
        self.assertIn(result.loc["H1", "outcome"], {"supported", "contradicted", "inconclusive"})

    def test_h2_not_evaluable_reports_no_ratio(self):
        rows = []
        for key, contrast, est, lo, hi in (("tech_comms", "V-C", 1.0, 0.5, 1.5), ("equal_49", "T", 0.0, -0.2, 0.2),
                                           ("tech_comms", "T", 1.0, 0.4, 1.6), ("fin_re", "V-C", 1.0, 0.5, 1.5)):
            rows.append({"portfolio": key, "contrast": contrast, "estimate": est, "lower_95": lo, "upper_95": hi,
                         "lower_97_5": lo, "upper_97_5": hi})
        point = pd.Series({("equal_49", "C"): 0.1, ("equal_49", "T"): 0.0, ("tech_comms", "C"): 0.1,
                           ("tech_comms", "T"): 1.0})
        result = mi.hypotheses(pd.DataFrame(rows), pd.DataFrame(), point)
        self.assertTrue(np.isnan(result.loc["H2", "estimate"]))
        self.assertTrue(result.loc["H2", "outcome"].startswith("not evaluable"))

    def test_denominator_diagnostics(self):
        draws = pd.DataFrame({("equal_49", "T"): [0.5, 0.05, -0.1], ("tech_comms", "T"): [1.0, 2.0, 3.0]})
        d = mi.denominator_diagnostics(draws)
        self.assertEqual(d.loc["equal_49", "nonpositive"], 1)
        self.assertEqual(d.loc["equal_49", "below_0.1bp"], 2)
        self.assertEqual(d.loc["tech_comms", "nonpositive"], 0)

    def test_verdicts(self):
        self.assertEqual(mi._verdict(0.1, 0.5), "supported")
        self.assertEqual(mi._verdict(-0.5, -0.1), "contradicted")
        self.assertEqual(mi._verdict(-0.1, 0.1), "inconclusive")


if __name__ == "__main__":
    unittest.main()
