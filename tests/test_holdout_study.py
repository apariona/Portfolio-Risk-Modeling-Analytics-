"""Holdout scoring script (D-019 Stage 1): locked before authorization, scored once, never confirmatory, complete
on a stand-in window. Every test uses a random synthetic panel or temporary files; no real data and no 2021-2024
values are read, and the tests hold whether the real protocol is draft or frozen."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

import holdout_study as hs
from blackswan import intelligence as mi
from blackswan.holdout import HoldoutLocked
from blackswan.industries import NAMES
from blackswan.protocol import canonical_hash, load_protocol


def synthetic_panel(end="2020-12-31", seed=7):
    dates = pd.bdate_range("1984-01-02", end)
    rng = np.random.default_rng(seed)
    market = rng.standard_t(5, len(dates)) * 0.008
    data = market[:, None] * rng.uniform(0.7, 1.3, len(NAMES)) + rng.standard_t(5, (len(dates), len(NAMES))) * 0.01
    return pd.DataFrame(data, index=dates, columns=list(NAMES))


def no_data(*args, **kwargs):
    raise AssertionError("data was read")


class LockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.out = self.dir / "holdout"
        draft = {**load_protocol(hs.PROTOCOL), "status": "draft"}
        self.draft = self.dir / "protocol.json"
        self.draft.write_text(json.dumps(draft), encoding="utf-8")
        self.patches = [mock.patch.object(hs, "HOLDOUT_OUTPUT", self.out),
                        mock.patch.object(hs, "load_source_bytes", side_effect=no_data),
                        mock.patch.object(hs, "ingest", side_effect=no_data)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_unauthorized_run_refuses_before_reading_data_or_marking(self):
        with mock.patch.object(hs, "PROTOCOL", self.draft):
            with self.assertRaises(HoldoutLocked):
                hs.main(["--confirm", canonical_hash(load_protocol(self.draft))])
        hs.load_source_bytes.assert_not_called()
        self.assertFalse((self.out / hs.MARKER).exists())

    def test_output_is_refused_for_the_authorized_run(self):
        with mock.patch.object(hs, "authorize", side_effect=AssertionError("authorize reached")), \
                mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            hs.main(["--confirm", "0" * 64, "--output", str(self.dir / "elsewhere")])
        self.assertFalse((self.dir / "elsewhere").exists())

    def test_marker_exists_before_data_is_read(self):
        seen = {}

        def load(*args, **kwargs):
            seen["marker"] = json.loads((self.out / hs.MARKER).read_text(encoding="utf-8"))
            raise RuntimeError("stop after the check")

        with mock.patch.object(hs, "authorize", return_value=object()), \
                mock.patch.object(hs, "load_source_bytes", side_effect=load):
            with self.assertRaisesRegex(RuntimeError, "stop after the check"):
                hs.main(["--confirm", "a" * 64])
        self.assertEqual(seen["marker"]["protocol_sha256"], "a" * 64)

    def test_second_authorized_run_is_refused_before_reading_data(self):
        with mock.patch.object(hs, "authorize", return_value=object()):
            with self.assertRaises(AssertionError):             # first attempt: marker, then the (mocked) load
                hs.main(["--confirm", "a" * 64])
            hs.load_source_bytes.reset_mock()
            with self.assertRaisesRegex(FileExistsError, "scored once"):
                hs.main(["--confirm", "a" * 64])
        hs.load_source_bytes.assert_not_called()

    def test_marker_creation_is_exclusive(self):
        self.out.mkdir()
        (self.out / "var99_scorecard.csv").write_text("x")
        with self.assertRaisesRegex(FileExistsError, "not empty"):
            hs.start_authorized_run(self.out, "a" * 64)
        empty = self.dir / "empty"
        hs.start_authorized_run(empty, "a" * 64)
        with self.assertRaisesRegex(FileExistsError, "scored once"):
            hs.start_authorized_run(empty, "a" * 64)

    def test_dry_run_never_writes_inside_evidence(self):
        for target in (hs.EVIDENCE, hs.EVIDENCE / "holdout_2021_2024", hs.EVIDENCE / "x" / "y",
                       hs.ROOT / "runs" / ".." / "evidence" / "holdout_2021_2024"):
            with self.subTest(target), self.assertRaisesRegex(ValueError, "never writes inside evidence"):
                hs.dry_run_output(target)

    def test_model_set_needs_authorization_for_reserved_targets(self):
        with self.assertRaises(HoldoutLocked):
            mi.model_set(synthetic_panel(end="2021-06-30"), None, start="2021-01-01", end="2021-06-30")

    def test_scorecards_refuse_reserved_dates_without_authorization(self):
        frame = pd.DataFrame(0.01, index=pd.bdate_range("2021-01-04", periods=30), columns=["loss"] + mi.VAR_MODELS)
        for scorer in (mi.var_scorecard, mi.breach_anatomy):
            with self.subTest(scorer.__name__), self.assertRaises(HoldoutLocked):
                scorer(frame)


class ReportingTests(unittest.TestCase):
    def test_direction_and_replication(self):
        cases = [("H1", "supported", "interval entirely above 0", "not contradicted (the holdout cannot confirm)"),
                 ("H1", "inconclusive", "interval includes 0", "not contradicted (the holdout cannot confirm)"),
                 ("H1", "contradicted", "interval entirely below 0", "contradicted"),
                 ("H2", "not evaluable (a T interval includes 0)", "not evaluable (a T interval includes 0)",
                  "not evaluable"),
                 ("H2", "not evaluable (3 undefined ratio draws)", "not evaluable (3 undefined ratio draws)",
                  "not evaluable"),
                 ("H3", "reported: V - C above 0", "interval entirely above 0", "reported (no direction predicted)"),
                 ("H3", "reported: V - C below 0", "interval entirely below 0", "reported (no direction predicted)")]
        for h, outcome, direction, replication in cases:
            with self.subTest(h=h, outcome=outcome):
                self.assertEqual(hs.direction(outcome), direction)
                self.assertEqual(hs.replication(h, direction), replication)
        with self.assertRaises(ValueError):
            hs.direction("confirmed")


def h2_inputs(t_equal, t_tech, c_equal=0.1, c_tech=0.05):
    """Contrast table, draws and point estimates with both T intervals excluding 0, so H2 is evaluated."""
    rows = []
    for p in ("equal_49", "tech_comms", "fin_re"):
        for c in ("V-C", "T", "C"):
            rows.append({"portfolio": p, "contrast": c, "estimate": 1.0, "lower_97_5": 0.5, "upper_97_5": 1.5,
                         "lower_95": 0.6, "upper_95": 1.4})
    n = len(t_equal)
    draws = pd.DataFrame({("equal_49", "C"): np.full(n, c_equal), ("equal_49", "T"): t_equal,
                          ("tech_comms", "C"): np.full(n, c_tech), ("tech_comms", "T"): t_tech})
    point = {("equal_49", "C"): c_equal, ("equal_49", "T"): 1.0, ("tech_comms", "C"): c_tech,
             ("tech_comms", "T"): 1.0}
    return pd.DataFrame(rows), draws, point


class NonfiniteDrawTests(unittest.TestCase):
    def test_finite_draws_use_numpy_exactly(self):
        v = np.random.default_rng(1).normal(size=4000)
        self.assertTrue(np.array_equal(mi._percentiles_all_draws(v, mi.H12_PERCENTILES),
                                       np.quantile(v, mi.H12_PERCENTILES)))

    def test_infinite_draws_are_kept_and_ordered(self):
        rng = np.random.default_rng(2)
        t = rng.uniform(0.5, 1.5, 4000)
        t[:100] = 0.0                                   # 2.5% of draws: C/T = +inf for equal_49
        table, draws, point = h2_inputs(t, rng.uniform(0.5, 1.5, 4000))
        diag = mi.h2_ratio_diagnostics(draws)
        self.assertEqual((diag["draws"], diag["plus_infinite"], diag["undefined"]), (4000, 100, 0))
        h2 = mi.hypotheses(table, draws, point).loc["H2"]
        self.assertEqual(h2["upper"], np.inf)
        self.assertTrue(np.isfinite(h2["lower"]))
        self.assertIn(h2["outcome"], ("supported", "inconclusive", "contradicted"))

    def test_undefined_draws_make_h2_not_evaluable(self):
        rng = np.random.default_rng(3)
        t = rng.uniform(0.5, 1.5, 4000)
        t[:3] = 0.0
        table, draws, point = h2_inputs(t, rng.uniform(0.5, 1.5, 4000), c_equal=0.0)    # 0/0 on three draws
        self.assertEqual(mi.h2_ratio_diagnostics(draws)["undefined"], 3)
        h2 = mi.hypotheses(table, draws, point).loc["H2"]
        self.assertEqual(h2["outcome"], "not evaluable (3 undefined ratio draws)")
        self.assertTrue(np.isnan(h2["lower"]) and np.isnan(h2["upper"]))


class DryRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.manifest = hs.evaluate(synthetic_panel(), *hs.DRY_RUN, cls.out, None, label="test")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_analysis_is_written(self):
        names = {p.name for p in self.out.iterdir()}
        for name in ("var99_scorecard", "var99_backtests", "es975_scorecard", "es975_coherence",
                     "reliability_by_condition", "breach_anatomy", "contrasts_block20",
                     "contrasts_block60_sensitivity", "h2_denominator_diagnostics", "h2_ratio_draws", "hypotheses",
                     "hypotheses_block60_sensitivity"):
            self.assertIn(f"{name}.csv", names)
        self.assertIn("run_manifest.json", names)

    def test_window_and_portfolios(self):
        m = json.loads((self.out / "run_manifest.json").read_text())
        self.assertGreaterEqual(m["first_date"], "2017-01-01")
        self.assertLessEqual(m["last_date"], "2020-12-31")
        self.assertEqual(m["portfolios"], ["equal_49", "tech_comms", "fin_re"])
        var = pd.read_csv(self.out / "var99_scorecard.csv")
        self.assertEqual(len(var), 3 * len(mi.VAR_MODELS))
        self.assertTrue((var["days"] == m["days"]).all())

    def test_backtests_cover_the_protocol_scoring_section(self):
        bt = pd.read_csv(self.out / "var99_backtests.csv")
        for column in ("exceptions", "rate", "n11", "lr_uc", "binom_p_at_most", "binom_p_at_least", "p_ind",
                       "p_cc", "tl_windows", "tl_max_exceptions", "tl_share_red"):
            self.assertIn(column, bt.columns)
        var = pd.read_csv(self.out / "var99_scorecard.csv")
        self.assertEqual(list(bt["exceptions"]), list(var["breaches"]))      # the two tables agree

    def test_outputs_are_aggregate(self):
        for path in self.out.glob("*.csv"):
            self.assertLess(len(pd.read_csv(path)), 200, path.name)      # no daily series

    def test_hypotheses_are_never_confirmatory(self):
        for name in ("hypotheses.csv", "hypotheses_block60_sensitivity.csv"):
            hyp = pd.read_csv(self.out / name, index_col=0)
            self.assertNotIn("outcome", hyp.columns)
            self.assertEqual(list(hyp.columns[-2:]), ["interval_direction", "replication"])
            self.assertEqual(hyp.loc["H3", "replication"], "reported (no direction predicted)")
            self.assertNotIn("supported", (self.out / name).read_text())


if __name__ == "__main__":
    unittest.main()
