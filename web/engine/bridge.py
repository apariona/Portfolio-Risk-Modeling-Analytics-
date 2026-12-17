"""Route a browser request to the same endpoint functions the server uses (api/main.py), in Pyodide.

Mirrors FastAPI's behaviour for the requests the interface makes: the JSON body is validated with the same
Pydantic model; service.Refusal becomes a 422 {"code": "refused", ...} exactly as main.refusal returns it;
validation errors become a 422 with a FastAPI-style "detail" list; output is JSON without NaN or infinity."""
import json
import os
import typing

os.environ.setdefault("BLACKSWAN_DATA", "synthetic")
if os.environ["BLACKSWAN_DATA"] != "synthetic":          # the browser build never serves real data
    raise RuntimeError("The browser engine runs on synthetic data only.")

from pydantic import BaseModel, ValidationError  # noqa: E402

from api import main, service  # noqa: E402
from fastapi import HTTPException  # noqa: E402


def _default(obj):
    if hasattr(obj, "item"):                              # NumPy scalars
        return obj.item()
    if hasattr(obj, "tolist"):                            # NumPy arrays
        return obj.tolist()
    raise TypeError(f"Not JSON serialisable: {type(obj).__name__}")


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=_default)


def handle(method, path, body):
    """Return (status, JSON text) for one request."""
    fn = main.app.routes.get((method.upper(), path.split("?", 1)[0]))
    if fn is None:
        return 404, _dump({"detail": "Not Found"})
    try:
        kwargs = {}
        for name, tp in typing.get_type_hints(fn).items():
            if name != "return" and isinstance(tp, type) and issubclass(tp, BaseModel):
                kwargs[name] = tp.model_validate(json.loads(body) if body else {})
        return 200, _dump(fn(**kwargs))
    except service.Refusal as exc:
        return 422, _dump({"code": "refused", "message": str(exc), "setting": exc.setting})
    except ValidationError as exc:
        return 422, _dump({"detail": [{"loc": ["body", *e["loc"]], "msg": e["msg"], "type": e["type"]}
                                      for e in exc.errors(include_url=False, include_context=False)]})
    except json.JSONDecodeError:
        return 422, _dump({"detail": [{"loc": ["body"], "msg": "Invalid JSON", "type": "json_invalid"}]})
    except HTTPException as exc:
        return exc.status_code, _dump({"detail": exc.detail})
