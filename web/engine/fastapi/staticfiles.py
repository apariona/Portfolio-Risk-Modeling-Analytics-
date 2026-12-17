"""Stand-in (see fastapi/__init__.py): the browser build has no static files to serve."""


class StaticFiles:
    def __init__(self, *_args, **_kwargs):
        pass
