"""A minimal stand-in for FastAPI, used only when Black Swan runs inside the browser (Pyodide).

It lets the unchanged `api/main.py` import and register its routes, so the browser runs exactly the same
endpoint code as the server. Nothing here computes anything: routing and error handling live in bridge.py."""


class HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        super().__init__(detail)
        self.status_code, self.detail = status_code, detail


class Request:
    pass


def Query(default=None, **_constraints):
    return default


class FastAPI:
    def __init__(self, **_options):
        self.routes = {}

    def _register(self, method, path):
        def decorator(fn):
            self.routes[(method, path)] = fn
            return fn
        return decorator

    def get(self, path, **_options):
        return self._register("GET", path)

    def post(self, path, **_options):
        return self._register("POST", path)

    def exception_handler(self, _exc):
        return lambda fn: fn

    def mount(self, *_args, **_kwargs):
        pass
