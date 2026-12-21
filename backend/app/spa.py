"""Serve the built portal SPA from the API process (SPEC.md §2.1: same origin everywhere).

Outside local development the backend serves ``frontend/dist``, so the SPA's HTML, scripts,
styles and fonts carry the same security headers and CSP as the API (SEC-6). In development
Vite serves the SPA instead and proxies ``/api`` here.

Any path that is not a file in ``dist`` gets ``index.html`` so client-side routes survive a
reload (UX-2), except under ``/api/``, where an unknown path stays a JSON 404, and under
``/assets/``, where a missing build file stays a 404.
"""

from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

# Paths the SPA fallback must never answer: the API, the backend's own docs, and build assets.
# A missing asset (an old chunk name asked for by a tab opened before a deploy) is a 404, not
# index.html served as if it were a script (review #035 R-3).
_NOT_SPA = ("api/", "docs", "openapi.json", "assets/")


class SpaStaticFiles(StaticFiles):
    def __init__(self, directory: Path) -> None:
        index = directory / "index.html"
        if not index.is_file():
            raise RuntimeError(f"FRONTEND_DIST has no index.html: {directory}")
        super().__init__(directory=directory, html=False, check_dir=True)

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or path.startswith(_NOT_SPA) or path == "api":
                raise
            response = await super().get_response("index.html", scope)
            response.headers["cache-control"] = "no-cache"
            return response
        # Vite fingerprints everything under assets/, so it can be cached for a year; anything
        # else (index.html, fonts, favicon) is revalidated.
        if path.startswith("assets/"):
            response.headers["cache-control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["cache-control"] = "no-cache"
        return response
