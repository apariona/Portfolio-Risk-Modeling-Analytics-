"""Stand-in response classes (see fastapi/__init__.py); the browser bridge serialises results itself."""


class JSONResponse:
    def __init__(self, status_code=200, content=None):
        self.status_code, self.content = status_code, content


class FileResponse:
    def __init__(self, path):
        self.path = path
