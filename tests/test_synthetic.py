"""Synthetic demonstration mode (D-019 Stage 2): deterministic, neutral, and independent of real data and evidence."""
import ast
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

from blackswan import synthetic

ROOT = Path(__file__).resolve().parent.parent

try:
    import fastapi  # noqa: F401
    HAVE_API = True
except ImportError:
    HAVE_API = False


class GeneratorTests(unittest.TestCase):
    def test_deterministic_and_within_development_calendar(self):
        p = synthetic.panel()
        synthetic.panel.cache_clear()
        q = synthetic.panel()
        self.assertTrue(p.equals(q))
        self.assertEqual(p.shape[1], 49)
        self.assertLessEqual(str(p.index.max().date()), "2020-12-31")
        self.assertTrue(np.isfinite(p.to_numpy()).all())
        self.assertGreater(p.min().min(), -1.0)

    def test_plausible_scale(self):
        p = synthetic.panel()
        self.assertTrue(0.005 < p.std().mean() < 0.04)          # daily volatility of a few percent at most

    def test_labels_are_neutral(self):
        from blackswan.industries import NAMES as REAL
        self.assertFalse(set(synthetic.NAMES) & set(REAL))
        self.assertFalse(set(synthetic.NAMES.values()) & set(REAL.values()))

    def test_module_imports_no_data_code(self):
        tree = ast.parse((ROOT / "blackswan" / "synthetic.py").read_text(encoding="utf-8"))
        modules = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
                  {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        self.assertEqual(modules - {"functools", "numpy", "pandas", "presets"}, set())


PROBE = r'''
import builtins, io, json, pathlib, re, sys
ROOT = pathlib.Path(sys.argv[1]).resolve()
FORBIDDEN = [ROOT / "data", ROOT / "evidence"]
real_open = io.open
def guarded(file, *args, **kwargs):
    try:
        path = pathlib.Path(file).resolve()
    except TypeError:
        return real_open(file, *args, **kwargs)
    if any(path == f or f in path.parents for f in FORBIDDEN):
        raise AssertionError(f"synthetic mode read {path}")
    return real_open(file, *args, **kwargs)
builtins.open = guarded
io.open = guarded
import blackswan.cache, blackswan.data
def refuse(*args, **kwargs):
    raise AssertionError("synthetic mode called a real-data loader")
blackswan.cache.load_source_bytes = refuse
blackswan.data.ingest = refuse
blackswan.data.download = refuse
import blackswan.presets
blackswan.presets.load_presets = refuse          # the protocol's real-industry portfolio weights
from fastapi.testclient import TestClient
from api.main import app
c = TestClient(app)
meta = c.get("/api/meta").json()
key = meta["default_portfolio"]
payloads = {"meta": meta}
for name, url in (("overview", f"/api/overview?portfolio={key}"), ("reliability", f"/api/reliability?portfolio={key}"),
                  ("diversification", f"/api/diversification?portfolio={key}")):
    r = c.get(url); assert r.status_code == 200, (url, r.text); payloads[name] = r.json()
for name, url in (("scenario", "/api/scenario"), ("generators", "/api/scenario/generators")):
    r = c.post(url, json={"portfolio": key, "regime": meta["regimes"][0]}); assert r.status_code == 200, r.text
    payloads[name] = r.json()
refused = c.post("/api/scenario", json={"portfolio": key, "regime": "Financial crisis, Sep 2008 – Mar 2009"})
preset = {h["label"]: h["weight"] * 7 for h in next(p for p in meta["portfolios"] if p["key"] == key)["allocation"]}
mix = {meta["industries"][0]["label"]: 3, meta["industries"][1]["label"]: 1, meta["industries"][2]["label"]: 0}
custom = {}
for name in ("overview", "reliability", "diversification"):
    for tag, w in (("same", preset), ("mix", mix)):
        r = c.post(f"/api/{name}", json={"portfolio": "custom", "weights": w}); assert r.status_code == 200, r.text
        custom[f"{name}_{tag}"] = r.json()
huge = {meta["industries"][0]["label"]: 1e308, meta["industries"][1]["label"]: 1e308}
custom["huge"] = [c.post(f"/api/{e}", json={"portfolio": "custom", "weights": huge}).status_code
                  for e in ("overview", "reliability", "diversification", "scenario")]
custom["huge_alloc"] = c.post("/api/overview", json={"portfolio": "custom", "weights": huge}).json()["allocation"]
lopsided = {meta["industries"][0]["label"]: 1e308, meta["industries"][1]["label"]: 1e-300}
custom["lopsided"] = [c.post(f"/api/{e}", json={"portfolio": "custom", "weights": lopsided}).json().get("setting")
                      for e in ("overview", "reliability", "diversification", "scenario")]
custom["refusals"] = [c.post("/api/overview", json={"portfolio": "custom", "weights": w}).json().get("setting")
                      for w in ({"Banks": 1}, {mix_key: -1 for mix_key in mix}, {})]
print(json.dumps({"payloads": payloads, "custom": custom, "crisis_window_status": refused.status_code,
                  "loaded": sorted(m for m in sys.modules if m.startswith("blackswan"))}))
'''


@unittest.skipUnless(HAVE_API, "needs the app environment")
class IndependenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {**os.environ, "BLACKSWAN_DATA": "synthetic", "PYTHONIOENCODING": "utf-8"}
        run = subprocess.run([sys.executable, "-c", PROBE, str(ROOT)], cwd=ROOT, env=env, capture_output=True,
                             text=True, encoding="utf-8", timeout=600)
        if run.returncode != 0:
            raise AssertionError(run.stderr[-3000:])
        cls.result = json.loads(run.stdout.strip().splitlines()[-1])
        cls.payloads = cls.result["payloads"]
        cls.text = json.dumps(cls.payloads, ensure_ascii=False)

    def test_every_endpoint_answers_without_real_data_or_evidence(self):
        self.assertEqual(set(self.payloads), {"meta", "overview", "reliability", "diversification", "scenario",
                                              "generators"})

    def test_every_payload_is_labelled_synthetic(self):
        for name, payload in self.payloads.items():
            self.assertEqual(payload.get("data_mode"), "synthetic", name)
        self.assertIn("not market history", self.payloads["meta"]["data_notice"])

    def test_industry_names_are_labels_in_seven_groups(self):
        inds = self.payloads["meta"]["industries"]
        self.assertEqual(len(inds), 49)
        groups = [i["group"] for i in inds]
        self.assertEqual(len(set(groups)), 7)
        self.assertTrue(all(groups[k] == groups[k - k % 7] for k in range(49)))   # seven consecutive sectors per group
        self.assertEqual(len({i["name"] for i in inds}), 49)

    def test_no_real_names_episodes_or_reserved_dates(self):
        from blackswan.industries import NAMES as REAL
        for name in REAL.values():
            if len(name) > 6:
                self.assertNotIn(name, self.text)
        for word in ("crash", "crisis", "Pandemic", "Dot-com", "Technology & Communications", "Financials"):
            self.assertNotIn(word, self.text)
        self.assertIsNone(__import__("re").search(r"202[1-4]-\d\d-\d\d", self.text))
        self.assertEqual(self.result["crisis_window_status"], 422)

    def test_synthetic_wording_and_no_real_hypotheses(self):
        self.assertTrue(self.payloads["overview"]["observed"]["findings"]["headline"].startswith("Over this synthetic history"))
        self.assertFalse(self.payloads["reliability"]["hypotheses"]["available"])

    def test_custom_portfolios_reuse_the_engine(self):
        cu = self.result["custom"]
        for k, v in cu.items():
            if k not in ("refusals", "huge", "huge_alloc", "lopsided"):
                self.assertEqual(v["data_mode"], "synthetic", k)
                self.assertEqual(v["portfolio"]["key"], "custom", k)
        # Weights that equal a preset (here scaled by 7) give exactly the preset's evidence and exposure.
        self.assertEqual(cu["reliability_same"]["var99"], self.payloads["reliability"]["var99"])
        self.assertEqual(cu["diversification_same"]["summary"], self.payloads["diversification"]["summary"])
        # Weights are normalised, zero weights are dropped, and invalid portfolios are refused as for scenarios.
        alloc = cu["overview_mix"]["allocation"]
        self.assertEqual([round(h["weight"], 10) for h in alloc], [0.75, 0.25])
        self.assertEqual(cu["refusals"], ["weights", "weights", "weights"])
        # Very large finite weights (ChatGPT finding 3): normalised safely, never a server error.
        self.assertEqual(cu["huge"], [200, 200, 200, 200])
        self.assertEqual([h["weight"] for h in cu["huge_alloc"]], [0.5, 0.5])
        self.assertEqual(cu["lopsided"], ["weights"] * 4)       # unnormalisable: a structured refusal

    def test_synthetic_mode_is_the_default(self):
        env = {k: v for k, v in os.environ.items() if k != "BLACKSWAN_DATA"}
        run = subprocess.run([sys.executable, "-c", "from api import service; print(service.MODE, service.SYNTHETIC)"],
                             cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(run.stdout.split()[-2:], ["synthetic", "True"], run.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
