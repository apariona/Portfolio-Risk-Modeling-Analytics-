"""API layer (M6, D-017): payload labelling, holdout safety, refusals, generated findings."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    from fastapi.testclient import TestClient
    from api.main import app
    from api import service
    from api.main import DIST
    HAVE_API = True
except Exception:          # core environment without FastAPI
    HAVE_API = False
# Real-data regression tests run only when asked for (BLACKSWAN_DATA=real) and the pinned archive is already cached
# in data/: never in synthetic CI, and never by downloading. Synthetic mode is covered by tests/test_synthetic.py.
AVAILABLE = HAVE_API and service.MODE == "real" and any((ROOT / "data").glob("archive49-*.zip"))

RESERVED = re.compile(r"202[1-4]-\d\d-\d\d")


@unittest.skipUnless(AVAILABLE, "real-data regression: needs BLACKSWAN_DATA=real and the cached archive")
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def get(self, url):
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_no_reserved_dates_in_any_payload(self):
        payloads = [self.get("/api/meta"), self.get("/api/overview"), self.get("/api/reliability"),
                    self.get("/api/diversification"), self.client.post("/api/scenario", json={}).json()]
        for p in payloads:
            self.assertIsNone(RESERVED.search(json.dumps(p)))
        self.assertLessEqual(str(service.panel().index.max().date()), "2020-12-31")

    def test_no_endpoint_accepts_a_date(self):
        spec = self.get("/api/openapi.json")
        names = {p["name"] for path in spec["paths"].values() for op in path.values()
                 for p in op.get("parameters", [])}
        body = spec["components"]["schemas"]["ScenarioRequest"]["properties"]
        for name in names | set(body):
            self.assertNotRegex(name.lower(), "date|start|end|period|holdout|authori")

    def test_payloads_carry_their_kind(self):
        o = self.get("/api/overview")
        self.assertEqual(o["observed"]["kind"], "observed")
        self.assertEqual(o["saved_scenario"]["kind"], "hypothetical")
        self.assertEqual(self.client.post("/api/scenario", json={}).json()["kind"], "hypothetical")
        self.assertEqual(self.get("/api/reliability")["kind"], "observed")

    def test_scenario_reproduces_committed_m4_figures(self):
        s = self.client.post("/api/scenario", json={}).json()   # Severe defaults: Fat tails, x1.5, 50%, 21 days
        self.assertAlmostEqual(s["cases"]["calibrated"]["var99"]["value"], 171290, delta=1)
        self.assertAlmostEqual(s["cases"]["stressed"]["var99"]["value"], 272822, delta=1)
        v = s["cases"]["stressed"]["var99"]
        self.assertLessEqual(v["lower"], v["value"])
        self.assertLessEqual(v["value"], v["upper"])
        self.assertEqual(sum(s["histogram"]["calibrated"])
                         + sum(s["histogram"]["beyond"]["calibrated"].values()), 10000)
        self.assertIn("sampling", s["uncertainty"])

    def test_settings_key_is_deterministic(self):
        a = self.client.post("/api/scenario", json={"vol_multiplier": 2}).json()
        b = self.client.post("/api/scenario", json={"vol_multiplier": 2}).json()
        c = self.client.post("/api/scenario", json={"vol_multiplier": 2.5}).json()
        self.assertEqual(a["settings_key"], b["settings_key"])
        self.assertNotEqual(a["settings_key"], c["settings_key"])
        self.assertEqual(a["cases"], b["cases"])

    def test_refusals_are_structured(self):
        r = self.client.post("/api/scenario", json={"portfolio": "nope"})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["code"], "refused")
        r = self.client.post("/api/scenario", json={"portfolio": "custom", "weights": {"Banks": -1}})
        self.assertEqual(r.json()["setting"], "weights")
        r = self.client.post("/api/scenario", json={"corr_stress": 1.5})
        self.assertEqual(r.status_code, 422)          # validated range

    def test_generator_strip_matches_scenario(self):
        g = self.client.post("/api/scenario/generators", json={}).json()
        s = self.client.post("/api/scenario", json={}).json()
        row = next(r for r in g["rows"] if r["generator"] == "student_t")
        self.assertAlmostEqual(row["stressed"], s["cases"]["stressed"]["var99"]["value"], places=6)

    def test_findings_follow_each_portfolios_evidence(self):
        eq = self.get("/api/overview?portfolio=equal_49")["observed"]["findings"]
        self.assertIn("205 times", eq["headline"])
        self.assertIn("about 86", eq["headline"])
        self.assertIn("6.6×", eq["standfirst"])
        self.assertIn("in every market condition", eq["standfirst"])
        for key in ("tech_comms", "fin_re"):
            f = self.get(f"/api/overview?portfolio={key}")["observed"]["findings"]
            self.assertNotIn("every market condition", f["standfirst"])
            self.assertIn("more often than designed in calm markets", f["standfirst"])
        for word in ("reliable", "validated", "caused", "proves"):
            self.assertNotIn(word, eq["standfirst"].lower())

    # ---- ChatGPT M6 review corrections (2026-12-16)
    def test_tail_thresholds_are_predetermined(self):
        a = self.client.post("/api/scenario", json={"vol_multiplier": 1.2}).json()
        b = self.client.post("/api/scenario", json={"vol_multiplier": 2.6, "generator": "bootstrap"}).json()
        self.assertEqual(a["tail"]["loss"], b["tail"]["loss"])          # same horizon and value: same thresholds
        expected = (service.tail_thresholds(21) * 1_000_000).tolist()
        self.assertEqual(a["tail"]["loss"], expected)
        c = self.client.post("/api/scenario", json={"horizon": 5}).json()
        self.assertNotEqual(a["tail"]["loss"], c["tail"]["loss"])

    def test_headline_reference_is_empirical_without_interval(self):
        ref = self.client.post("/api/scenario", json={}).json()["reference"]
        for case in ("calibrated", "stressed"):
            self.assertNotIn("lower", ref[case])
            self.assertAlmostEqual(ref[case]["probability"], ref[case]["count"] / ref[case]["paths"])
        self.assertEqual(ref["stressed"]["count"], 872)
        self.assertEqual(ref["calibrated"]["count"], 100)            # actual share, reported rather than assumed

    def test_generator_strip_refuses_unknown_window(self):
        r = self.client.post("/api/scenario/generators", json={"regime": "not a window"})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["code"], "refused")
        self.assertEqual(r.json()["setting"], "regime")

    def test_strip_and_scenario_share_settings_key(self):
        body = {"vol_multiplier": 2.1, "corr_stress": 0.3, "horizon": 5}
        a = self.client.post("/api/scenario", json=body).json()
        b = self.client.post("/api/scenario/generators", json=body).json()
        self.assertEqual(a["settings_key"], b["settings_key"])

    def test_spa_fallback_cannot_leave_dist(self):
        if not DIST.exists():
            self.skipTest("front end not built")
        index = (DIST / "index.html").read_bytes()
        for url in ("/..%2Fapi%2Fmain.py", "/%2e%2e/README.md", "/%2e%2e%2fREADME.md", "/..%5cREADME.md",
                    "/assets%2f..%2f..%2fREADME.md", "/C:%5cWindows%5cwin.ini"):
            r = self.client.get(url)
            self.assertIn(r.status_code, (200, 404), url)
            if r.status_code == 200:
                self.assertEqual(r.content, index, url)


class StaticTargetTests(unittest.TestCase):
    """Directory-traversal regression on an isolated tree (no dependence on web/dist)."""
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.dist = root / "dist"
        (self.dist / "assets").mkdir(parents=True)
        (self.dist / "index.html").write_text("index")
        (self.dist / "assets" / "app.js").write_text("js")
        self.secret = root / "secret.txt"
        self.secret.write_text("secret")
        (root / "dist-evil").mkdir()
        (root / "dist-evil" / "x.txt").write_text("sibling")

    def tearDown(self):
        self.tmp.cleanup()

    def test_contained(self):
        if not HAVE_API:
            self.skipTest("needs the app environment")
        from api.main import static_target
        index = (self.dist / "index.html").resolve()
        self.assertEqual(static_target(self.dist, "assets/app.js"), (self.dist / "assets" / "app.js").resolve())
        for bad in ("../secret.txt", "..\\secret.txt", "assets/../../secret.txt", str(self.secret),
                    "../dist-evil/x.txt", "assets", "", "nope.html", "a\x00b"):
            self.assertEqual(static_target(self.dist, bad), index, bad)


@unittest.skipUnless(HAVE_API, "needs the app environment")
class FindingRuleTests(unittest.TestCase):
    """Synthetic evidence: unjudged cells never support a claim."""
    @staticmethod
    def row(cond, model, ratio, lo, hi, judged=True):
        return {"condition": cond, "model": model, "days": 100, "breaches": 1, "expected": 1.0, "ratio": ratio,
                "ratio_lower": lo, "ratio_upper": hi, "judged": judged, "quantile_loss_bp": 1.0}

    def evidence(self, calm_fhs_judged, turbulent_judged=True):
        r = self.row
        vol = [r("All conditions", "Gaussian", 2, 1.5, 2.5), r("All conditions", "FHS", 1, 0.8, 1.2),
               r("Calm", "FHS", 2, 1.4, 2.8, calm_fhs_judged), r("Turbulent", "Gaussian", 6, 4, 8, turbulent_judged),
               r("Turbulent", "FHS", 1, 0.5, 1.5)]
        return {"var99": [{"model": "Gaussian", "breaches": 205, "expected": 85.7}],
                "reliability": {"vol_state": vol, "corr_state": []}}

    def test_unjudged_cell_is_not_claimed(self):
        from api import findings
        judged = findings.overview(self.evidence(True))["standfirst"]
        self.assertIn("more often than designed in calm markets", judged)
        unjudged = findings.overview(self.evidence(False))["standfirst"]
        self.assertNotIn("calm", unjudged)
        self.assertIn("every market condition with enough expected breaks to judge", unjudged)
        self.assertIn("assume independent breaches", unjudged)

    def test_unjudged_turbulent_gaussian(self):
        from api import findings
        s = findings.overview(self.evidence(True, turbulent_judged=False))["standfirst"]
        self.assertIn("too few expected breaks to judge", s)
        self.assertNotIn("6.0×", s)


if __name__ == "__main__":
    unittest.main()
