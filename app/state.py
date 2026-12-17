"""Data loading, portfolio selection and cached analytics shared by every page.

Only development-period data (to 31 Dec 2020) is held by the app; the reserved
2021-2024 period is dropped at load time (D-007, D-013)."""
import streamlit as st

from blackswan import analytics as an
from blackswan import intelligence as mi
from blackswan import montecarlo as mc
from blackswan.cache import load_source_bytes
from blackswan.data import SOURCES, ingest
from blackswan.presets import load_presets

CUSTOM = "custom"


@st.cache_resource(show_spinner="Loading the pinned French industry archive...")
def panel():
    payload = load_source_bytes("archive49")
    full, audit = ingest(SOURCES["archive49"], payload)
    return an.development_panel(full), audit


@st.cache_data(show_spinner=False)
def presets():
    return load_presets()


def _weights(key):
    return None if key is None else dict(key)


def weights_key(weights):
    return None if weights is None else tuple(sorted((k, float(v)) for k, v in weights.items() if v > 0))


@st.cache_data(show_spinner="Running walk-forward forecasts...")
def forecast_frame(key):
    return an.forecast_frame(panel()[0], _weights(key))


@st.cache_data(show_spinner=False)
def evaluation(key, start, end):
    return an.evaluate(forecast_frame(key).loc[start:end])


@st.cache_data(show_spinner=False)
def risk_profile(key):
    return an.risk_profile(panel()[0], _weights(key))


@st.cache_data(show_spinner="Measuring rolling dependence...")
def rolling_dependence(key, window):
    return an.rolling_dependence(panel()[0], _weights(key), window=window, step=5)


@st.cache_data(show_spinner=False)
def replay(key, start, end):
    return an.replay(panel()[0], _weights(key), forecast_frame(key), start, end)


@st.cache_data(show_spinner=False)
def correlation(columns, start, end):
    return an.correlation_matrix(panel()[0], columns, start, end)


def _window(regime):
    window = mc.REGIMES[regime]
    return (None, "2020-12-31") if window is None else window


@st.cache_data(show_spinner=False, max_entries=32)
def mc_calibration(key, regime, annual_return):
    start, end = _window(regime)
    return mc.calibrate(panel()[0], _weights(key), start=start, end=end, annual_return=annual_return)


@st.cache_data(show_spinner="Simulating portfolio outcomes...", max_entries=16)
def mc_simulation(key, regime, annual_return, settings, initial):
    """settings: tuple of montecarlo.Settings fields (a hashable cache key)."""
    return mc.simulate(mc_calibration(key, regime, annual_return), mc.Settings(*settings), initial)


@st.cache_data(show_spinner="Comparing stress scenarios...", max_entries=16)
def mc_stress(key, regime, annual_return, settings, initial):
    return mc.stress_comparison(mc_calibration(key, regime, annual_return), mc.Settings(*settings), initial)


@st.cache_data(show_spinner="Running the 1987–2020 walk-forward check...", max_entries=16)
def mc_validation(key, generator):
    return mc.walk_forward_validation(panel()[0], _weights(key), generator)


@st.cache_data(show_spinner="Running six risk models over 1987–2020...", max_entries=16)
def model_set(key):
    return mi.model_set(panel()[0], _weights(key))


@st.cache_data(show_spinner="Scoring models...", max_entries=16)
def intelligence(key):
    ms = model_set(key)
    table, _, _ = mi.contrasts({"portfolio": ms.var99})
    return {"var": mi.var_scorecard(ms.var99), "es": mi.es_scorecard(ms.es),
            "vol": mi.reliability(ms.var99, ms.states, by="vol_state"),
            "corr": mi.reliability(ms.var99, ms.states, by="corr_state"),
            "anatomy": mi.breach_anatomy(ms.var99), "contrasts": table.set_index("contrast")}


@st.cache_data(show_spinner="Evaluating the pre-registered hypotheses...", max_entries=2)
def preregistered():
    sets = {key: model_set(weights_key(presets()[key].weights)).var99 for key in ("equal_49", "tech_comms", "fin_re")}
    out = {}
    for block in (20, 60):
        table, draws, point = mi.contrasts(sets, block=block)
        out[block] = mi.hypotheses(table, draws, point)
    return out


def selection():
    """Current portfolio: (display name, role, weights dict or None, cache key)."""
    choice = st.session_state.get("portfolio", "equal_49")
    if choice == CUSTOM:
        weights = st.session_state.get("custom_weights") or {"Softw": .5, "Banks": .5}
        return "Custom portfolio", "custom", weights, weights_key(weights)
    preset = presets()[choice]
    return preset.display_name, preset.role, preset.weights, weights_key(preset.weights)
