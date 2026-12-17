"""Black Swan API (M6, DECISIONS D-017): a thin FastAPI layer over the unchanged `blackswan` engine.

Run:  .\\.venv\\Scripts\\python.exe -m uvicorn api.main:app --port 8600
The built front end (web/dist) is served from the same origin when present.

Safeguards: no endpoint accepts a date; the engine's holdout lock and input guards apply underneath;
every payload carries `kind` ("observed" or "hypothetical") so the interface cannot mislabel it."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import findings, service

app = FastAPI(title="Black Swan API", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
DIST = Path(__file__).resolve().parent.parent / "web" / "dist"


class ScenarioRequest(BaseModel):
    portfolio: str = service.DEFAULT_PORTFOLIO
    weights: dict[str, float] | None = None
    value: float = Field(1_000_000, gt=0, le=1e12)
    generator: Literal["gaussian", "student_t", "bootstrap"] = "student_t"
    vol_multiplier: float = Field(1.5, ge=0.25, le=5)
    corr_stress: float = Field(0.5, ge=0, le=1)
    horizon: int = Field(21, ge=1, le=63)          # the engine refuses longer horizons
    regime: str = service.DEFAULT_REGIME


SAVED = {   # saved scenarios offered by the interface; values only, never dates
    "severe": {"label": "Severe", "generator": "student_t", "vol_multiplier": 1.5, "corr_stress": 0.5},
    "lockstep": {"label": "Lockstep", "generator": "student_t", "vol_multiplier": 1.0, "corr_stress": 1.0},
    "calm": {"label": "Calm reset", "generator": "student_t", "vol_multiplier": 1.0, "corr_stress": 0.0},
}


@app.exception_handler(service.Refusal)
async def refusal(_: Request, exc: service.Refusal):
    return JSONResponse(status_code=422, content={"code": "refused", "message": str(exc), "setting": exc.setting})


@app.get("/api/meta")
def meta():
    return {**service.meta(), "saved_scenarios": SAVED}


class PortfolioRequest(BaseModel):
    """A preset, or `custom` with weights (validated and normalised by service.resolve, as for scenarios)."""
    portfolio: str = service.DEFAULT_PORTFOLIO
    weights: dict[str, float] | None = None
    value: float = Field(1_000_000, gt=0, le=1e12)


def _evidence(portfolio, raw_weights=None):
    _, name, weights = service.resolve(portfolio, raw_weights)
    return name, weights, service.evidence(weights)


@app.get("/api/overview")
def overview(portfolio: str = service.DEFAULT_PORTFOLIO, value: float = Query(1_000_000, gt=0, le=1e12)):
    return _overview(portfolio, None, value)


@app.post("/api/overview")
def overview_custom(req: PortfolioRequest):
    return _overview(req.portfolio, req.weights, req.value)


def _overview(portfolio, raw_weights, value):
    name, weights, ev = _evidence(portfolio, raw_weights)
    severe = ScenarioRequest(portfolio=portfolio, weights=raw_weights, value=value,
                             **{k: v for k, v in SAVED["severe"].items() if k != "label"})
    sc = service.scenario(severe.model_dump())
    rows = [r for r in ev["reliability"]["vol_state"] if r["model"] in ("Gaussian", "EWMA Gaussian", "Historical", "FHS")]
    return {"data_mode": service.MODE, "portfolio": {"key": portfolio, "name": name},
            "allocation": service.allocation(weights),
            "observed": {"kind": "observed", "period": ev["period"], "days": ev["days"],
                         "findings": findings.overview(ev, service.SYNTHETIC), "by_condition": rows,
                         "totals": {r["model"]: {"breaches": r["breaches"], "expected": r["expected"]} for r in ev["var99"]},
                         "anatomy": ev["anatomy"]},
            "saved_scenario": {"kind": "hypothetical", "label": "Severe", "settings": sc["settings"],
                               "calibrated": sc["cases"]["calibrated"]["var99"], "stressed": sc["cases"]["stressed"]["var99"],
                               "tail": {"loss": sc["tail"]["loss"][::8], "calibrated": sc["tail"]["calibrated"]["p"][::8],
                                        "stressed": sc["tail"]["stressed"]["p"][::8]}}}


@app.get("/api/reliability")
def reliability(portfolio: str = service.DEFAULT_PORTFOLIO):
    return _reliability(portfolio, None)


@app.post("/api/reliability")
def reliability_custom(req: PortfolioRequest):
    return _reliability(req.portfolio, req.weights)


def _reliability(portfolio, raw_weights):
    name, _, ev = _evidence(portfolio, raw_weights)
    return {"data_mode": service.MODE, "portfolio": {"key": portfolio, "name": name}, **ev,
            "findings": findings.overview(ev, service.SYNTHETIC),
            "hypotheses": service.hypotheses()}


@app.get("/api/diversification")
def diversification(portfolio: str = service.DEFAULT_PORTFOLIO):
    return _diversification(portfolio, None)


@app.post("/api/diversification")
def diversification_custom(req: PortfolioRequest):
    return _diversification(req.portfolio, req.weights)


def _diversification(portfolio, raw_weights):
    _, name, weights = service.resolve(portfolio, raw_weights)
    return {"data_mode": service.MODE, "portfolio": {"key": portfolio, "name": name},
            **service.diversification(service._key(weights))}


@app.post("/api/scenario")
def scenario(req: ScenarioRequest):
    return {"data_mode": service.MODE, **service.scenario(req.model_dump())}


@app.post("/api/scenario/generators")
def generators(req: ScenarioRequest):
    return {"data_mode": service.MODE, **service.generator_strip(req.model_dump())}


@app.get("/api/health")
def health():
    return {"ok": True, "data_end": service.DATA_END, "data_mode": service.MODE}


def static_target(root: Path, path: str) -> Path:
    """The file to serve for a front-end path: a file strictly inside `root`, otherwise root/index.html.

    The resolved path must stay inside the resolved root, so '..', encoded separators, absolute paths and links
    pointing outside cannot reach other files (directory traversal fixed after ChatGPT's M6 review)."""
    base = root.resolve()
    index = base / "index.html"
    if not path:
        return index
    try:
        target = (base / path).resolve()
    except (OSError, ValueError):
        return index
    if target != base and base in target.parents and target.is_file():
        return target
    return index


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/") or path == "api":
            raise HTTPException(404)
        return FileResponse(static_target(DIST, path))
