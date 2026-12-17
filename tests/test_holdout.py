"""Holdout lock, protocol hashing and consistency of the protocol (draft or frozen) with the code."""
import inspect
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from blackswan import risk
from blackswan.backtests import backtest_table, kupiec
from blackswan.data import SOURCES
from blackswan.holdout import HOLDOUT_START, HoldoutAuthorization, HoldoutLocked, authorize, check_dates
from blackswan.protocol import canonical_hash, load_protocol
from blackswan.uncertainty import score_intervals

PROTOCOL = Path(__file__).resolve().parent.parent / "protocol" / "protocol.json"


def holdout_frame():
    index = pd.bdate_range("2020-12-28", periods=10)
    return pd.DataFrame({"loss": np.linspace(-.01, .03, 10), "Gaussian": .02, "Historical": .025}, index=index)


class HoldoutGuardTests(unittest.TestCase):
    def test_reserved_dates_refused_by_every_scoring_entry_point(self):
        frame = holdout_frame()
        calls = {
            "score": lambda: risk.score(frame),
            "score_intervals": lambda: score_intervals(frame, (2,), repetitions=10),
            "kupiec": lambda: kupiec(frame.loss > frame.Gaussian),
            "backtest_table": lambda: backtest_table(frame),
            "check_dates": lambda: check_dates(frame.index),
        }
        for name, call in calls.items():
            with self.subTest(name), self.assertRaises(HoldoutLocked):
                call()

    def test_development_dates_pass(self):
        check_dates(pd.bdate_range("2020-12-01", "2020-12-31"))
        self.assertEqual(HOLDOUT_START, pd.Timestamp("2021-01-01"))

    def test_forged_authorization_object_is_not_accepted_by_type_only(self):
        with self.assertRaises(HoldoutLocked):
            check_dates(holdout_frame().index, authorization="yes")

    def test_draft_protocol_cannot_authorize(self):
        """Runs on a draft copy, so it holds before and after the real protocol is frozen."""
        with tempfile.TemporaryDirectory() as tmp:
            draft = {**load_protocol(PROTOCOL), "status": "draft"}
            path, record = Path(tmp) / "protocol.json", Path(tmp) / "FROZEN_SHA256"
            path.write_text(json.dumps(draft), encoding="utf-8")
            record.write_text(canonical_hash(draft) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(HoldoutLocked, "not frozen"):
                authorize(path, canonical_hash(draft), record)

    def test_protocol_freeze_state_is_consistent(self):
        """Draft: no frozen record may exist. Frozen: the committed record matches the protocol's canonical hash."""
        from blackswan.holdout import FROZEN_RECORD
        protocol = load_protocol(PROTOCOL)
        if protocol["status"] == "draft":
            self.assertFalse(FROZEN_RECORD.exists(), "a frozen record exists beside a draft protocol")
        else:
            self.assertEqual(FROZEN_RECORD.read_text(encoding="utf-8").strip(), canonical_hash(protocol))

    def test_frozen_protocol_authorization_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            protocol = load_protocol(PROTOCOL)
            protocol["status"] = "frozen"
            path, record = Path(tmp) / "protocol.json", Path(tmp) / "FROZEN_SHA256"
            path.write_text(json.dumps(protocol), encoding="utf-8")
            digest = canonical_hash(protocol)
            with self.assertRaisesRegex(HoldoutLocked, "No frozen-protocol record"):
                authorize(path, digest, record)
            record.write_text(digest + "\n", encoding="utf-8")
            with self.assertRaisesRegex(HoldoutLocked, "Confirmation"):
                authorize(path, "0" * 64, record)
            grant = authorize(path, digest, record)
            self.assertIsInstance(grant, HoldoutAuthorization)
            self.assertEqual(len(risk.score(holdout_frame(), authorization=grant)), 2)
            protocol["forecast"]["window"] = 250
            path.write_text(json.dumps(protocol), encoding="utf-8")
            with self.assertRaisesRegex(HoldoutLocked, "differs"):
                authorize(path, digest, record)


class ProtocolTests(unittest.TestCase):
    def test_hash_ignores_formatting_but_not_content(self):
        protocol = load_protocol(PROTOCOL)
        reordered = json.loads(json.dumps(protocol, indent=7, sort_keys=False))
        self.assertEqual(canonical_hash(protocol), canonical_hash(reordered))
        reordered["forecast"]["confidence"] = 0.975
        self.assertNotEqual(canonical_hash(protocol), canonical_hash(reordered))

    def test_invalid_protocol_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.json"
            protocol = load_protocol(PROTOCOL)
            for broken in [{"status": "final"}, {"portfolios": {"x": {"weights": {"Steel": .5}}}}]:
                path.write_text(json.dumps({**protocol, **broken}), encoding="utf-8")
                with self.subTest(broken), self.assertRaises(ValueError):
                    load_protocol(path)

    def test_draft_protocol_matches_the_code_that_produced_the_evidence(self):
        p = load_protocol(PROTOCOL)
        self.assertEqual(p["data"]["url"], SOURCES["archive49"].url)
        self.assertEqual(p["data"]["sha256"], SOURCES["archive49"].expected_sha256)
        self.assertEqual(p["forecast"]["confidence"], risk.CONFIDENCE)
        self.assertEqual(p["forecast"]["window"], risk.WINDOW)
        self.assertEqual(p["models"]["EWMA Gaussian"]["decay"], risk.DECAY)
        self.assertEqual(tuple(p["periods"]["development"]), (risk.START, risk.END))
        self.assertEqual(pd.Timestamp(p["periods"]["holdout"][0]), HOLDOUT_START)
        episodes = {k: tuple(v) for k, v in risk.PERIODS.items() if k != "All research dates"}
        self.assertEqual({k: tuple(v) for k, v in p["periods"]["replay_episodes"].items()}, episodes)
        defaults = inspect.signature(score_intervals).parameters
        u = p["uncertainty"]
        self.assertEqual(tuple(u["block_lengths"]), defaults["block_lengths"].default)
        self.assertEqual(u["repetitions"], defaults["repetitions"].default)
        self.assertEqual(u["seed"], defaults["seed"].default)
        self.assertEqual(u["baseline_model"], defaults["baseline"].default)

    def test_draft_protocol_matches_the_phase1b_code(self):
        """Binds the settings that determine H1-H3, the 97.5% layer and the conditions (review 2026-12-16)."""
        from blackswan import intelligence as mi
        p = load_protocol(PROTOCOL)
        inf = p["hypotheses"]["inference"]
        self.assertEqual((inf["binding_block_days"], inf["sensitivity_block_days"]),
                         (mi.BINDING_BLOCK, mi.SENSITIVITY_BLOCK))
        self.assertEqual((inf["repetitions"], inf["seed"]), (mi.REPETITIONS, mi.SEED))
        self.assertEqual(tuple(inf["h1_h2_interval_percentiles"]), mi.H12_PERCENTILES)
        self.assertEqual(tuple(inf["h3_interval_percentiles"]), mi.H3_PERCENTILES)
        defaults = inspect.signature(mi.contrasts).parameters
        self.assertEqual((defaults["block"].default, defaults["repetitions"].default, defaults["seed"].default),
                         (mi.BINDING_BLOCK, mi.REPETITIONS, mi.SEED))
        self.assertEqual(p["models"]["FHS"]["initialization_days"], mi.FHS_INIT)
        self.assertEqual(p["models"]["ES_97.5"]["level"], mi.ES_LEVEL)
        self.assertEqual(mi._es_var_rank(mi.ES_LEVEL, p["forecast"]["window"]), 488)
        self.assertEqual(mi._rank(p["forecast"]["confidence"], p["forecast"]["window"]), 496)
        c = p["conditions"]
        self.assertEqual((c["volatility_window_days"], c["correlation_window_days"]), (mi.STATE_WINDOW, mi.CORR_WINDOW))
        self.assertEqual((c["calm_below"], c["turbulent_from"], c["correlation_shift"]),
                         (mi.CALM, mi.TURBULENT, mi.CORR_SHIFT))
        self.assertEqual(c["minimum_expected_breaches"], mi.MIN_EXPECTED)


if __name__ == "__main__":
    unittest.main()
