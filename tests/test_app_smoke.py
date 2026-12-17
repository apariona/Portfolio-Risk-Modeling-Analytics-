"""Render every app view for every preset without exceptions.

Requires the app environment (requirements-app.txt) and a cached pinned archive in data/;
skipped otherwise, so the core suite still runs under plain `py -3.12`."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
HAVE_DATA = any((ROOT / "data").glob("archive49-*.zip"))


def _script():
    import importlib
    import sys

    import streamlit as st
    for path in st.session_state["_paths"]:
        if path not in sys.path:
            sys.path.insert(0, path)
    import theme
    theme.apply()
    view = importlib.import_module("views." + st.session_state["_view"])
    getattr(view, st.session_state["_fn"])()


VIEWS = [("overview", "render"), ("forecasts", "render"), ("replay", "render"), ("dependence", "render"),
         ("montecarlo", "render"), ("intelligence", "render"), ("methodology", "render")]
PORTFOLIOS = [("equal_49", None), ("tech_comms", None), ("fin_re", None), ("metals_industrial", None),
              ("custom", {"Steel": 1.0}), ("custom", {"Softw": 0.6, "Banks": 0.4})]


@unittest.skipUnless(HAVE_STREAMLIT and HAVE_DATA, "app environment or cached archive not available")
class AppSmokeTests(unittest.TestCase):
    def test_every_view_renders_for_every_portfolio(self):
        from streamlit.testing.v1 import AppTest
        for portfolio, custom in PORTFOLIOS:
            for module, function in VIEWS:
                with self.subTest(portfolio=portfolio, custom=custom, view=f"{module}.{function}"):
                    app = AppTest.from_function(_script, default_timeout=180)
                    app.session_state["_paths"] = [str(ROOT), str(ROOT / "app")]
                    app.session_state["_view"], app.session_state["_fn"] = module, function
                    app.session_state["portfolio"] = portfolio
                    if custom:
                        app.session_state["custom_weights"] = custom
                    app.run()
                    self.assertEqual([str(e.value) for e in app.exception], [])
                    self.assertTrue(any("bs-title" in m.value for m in app.markdown), "view rendered no header")

    def test_monte_carlo_page_with_stress_and_validation(self):
        from streamlit.testing.v1 import AppTest
        cases = [{"mc_generator": "student_t", "mc_vol": 1.5, "mc_corr": 50, "mc_rebal": "buy_and_hold",
                  "mc_horizon": 63, "mc_mu": 7.0},
                 {"mc_generator": "bootstrap", "mc_vol": 2.0, "mc_corr": 100, "mc_validate": True,
                  "mc_regime": "Financial crisis, Sep 2008 – Mar 2009"},
                 {"mc_generator": "gaussian", "mc_regime": "1987 crash, Aug 1987 – Jan 1988", "mc_horizon": 1}]
        for portfolio in ("tech_comms", "equal_49"):
            for case in cases:
                if portfolio == "equal_49" and case.get("mc_validate"):
                    continue          # same code path; skipped only to keep the suite fast
                with self.subTest(portfolio=portfolio, case=case):
                    app = AppTest.from_function(_script, default_timeout=180)
                    app.session_state["_paths"] = [str(ROOT), str(ROOT / "app")]
                    app.session_state["_view"], app.session_state["_fn"] = "montecarlo", "render"
                    app.session_state["portfolio"] = portfolio
                    for key, value in case.items():
                        app.session_state[key] = value
                    app.run()
                    self.assertEqual([str(e.value) for e in app.exception], [])
                    text = " ".join(m.value for m in app.markdown)
                    self.assertIn("worst 2.5%", text)
                    if case.get("mc_vol", 1) != 1:
                        self.assertIn("same random draws", text)
                    if case.get("mc_validate"):
                        self.assertIn("not out-of-sample evidence", text)


if __name__ == "__main__":
    unittest.main()
