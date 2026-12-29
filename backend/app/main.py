"""FastAPI application factory.

Run locally from ``backend/``:
    uv run uvicorn app.main:create_app --factory --reload --no-access-log
(The access log is written by app.middleware.request_context, without query strings.)
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import Environment, Settings, get_settings
from app.db.session import create_engine, create_sessionmaker
from app.github import GitHubClient
from app.logging import configure_logging, limit_url_logging
from app.middleware.request_context import RequestContextMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routers import auth, catalog, health, me
from app.spa import SpaStaticFiles

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if settings.environment is not Environment.TEST:
        # Tests attach their own handlers; replacing the root handlers would hide them.
        configure_logging(settings.log_level)
    limit_url_logging()  # always, so tests exercise it too (SEC-11)

    engine = create_engine(str(settings.database_url), settings.database_role or None)
    github = GitHubClient(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        await github.aclose()
        await engine.dispose()

    # OpenAPI docs only outside production (FR-15).
    docs_enabled = not settings.is_production
    app = FastAPI(
        title="DevBox.ai API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = create_sessionmaker(engine)
    app.state.github = github

    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(catalog.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(me.router, prefix=API_PREFIX)
    if settings.frontend_dist is not None:
        # Mounted after the API routes, so it only sees paths they do not match.
        app.mount("/", SpaStaticFiles(settings.frontend_dist), name="spa")

    # Added last = outermost: every response, including errors, gets the request id and headers.
    app.add_middleware(SecurityHeadersMiddleware, send_hsts=settings.send_hsts)
    app.add_middleware(RequestContextMiddleware)
    return app
