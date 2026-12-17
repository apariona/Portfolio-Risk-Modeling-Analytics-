"""Black Swan — portfolio risk intelligence. Run: .venv\\Scripts\\python.exe -m streamlit run app/streamlit_app.py"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
for path in (ROOT, ROOT / "app"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Black Swan · Portfolio Risk Intelligence", page_icon="◆", layout="wide")

import state  # noqa: E402
import theme  # noqa: E402
from views import dependence, forecasts, intelligence, methodology, montecarlo, overview, replay  # noqa: E402

theme.apply()

ROLE_LABELS = {"benchmark": "Benchmark", "primary": "Primary case", "secondary": "Robustness case",
               "exploratory": "Exploratory preset", "custom": "Custom", "proposed": "Proposed"}

with st.sidebar:
    st.markdown('<div class="bs-eyebrow">Black Swan</div>'
                '<div style="font-size:1.25rem;font-weight:650;margin-bottom:0.8rem">Portfolio Risk Intelligence</div>',
                unsafe_allow_html=True)
    options = list(state.presets()) + [state.CUSTOM]
    names = {key: preset.display_name for key, preset in state.presets().items()} | {state.CUSTOM: "Custom portfolio"}
    st.selectbox("Portfolio", options, format_func=names.get, key="portfolio")
    name, role, _, _ = state.selection()
    st.caption(ROLE_LABELS.get(role, role))
    if role == "exploratory":
        st.caption("Exploratory: not part of any pre-registered evaluation.")

pages = st.navigation({
    "Analyze": [
        st.Page(overview.render, title="Portfolio", icon=":material/donut_large:", default=True),
        st.Page(montecarlo.render, title="Monte Carlo Scenarios", icon=":material/scatter_plot:", url_path="monte-carlo"),
        st.Page(forecasts.render, title="Risk Models", icon=":material/monitoring:", url_path="risk-models"),
        st.Page(replay.render, title="Crisis Replay", icon=":material/history:", url_path="crisis-replay"),
        st.Page(dependence.render, title="Dependence & Diversification", icon=":material/hub:", url_path="dependence"),
        st.Page(intelligence.render, title="Model Intelligence", icon=":material/psychology:", url_path="model-intelligence"),
    ],
    "Reference": [
        st.Page(methodology.render, title="Methodology", icon=":material/menu_book:", url_path="methodology"),
    ],
})

with st.sidebar:
    st.markdown('<div class="bs-lock">Data: Kenneth R. French Data Library, Dec 2024 archive · development period '
                'through 31 Dec 2020. 2021–2024 is reserved for locked out-of-sample evaluation.</div>',
                unsafe_allow_html=True)

pages.run()
