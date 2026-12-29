"""Test harness (NFR-9).

Tests run against a real PostgreSQL. The test database is the configured database name with a
``_test`` suffix (or ``TEST_DATABASE_URL``). It is dropped, recreated and migrated to head once
per test session; each test then runs inside a transaction that is rolled back afterwards.
"""

import asyncio
import io
import logging
import os
from collections.abc import AsyncIterator, Iterator

import asyncpg
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.auth.dependencies import get_github
from app.config import REPO_ROOT, Environment, Settings
from app.db.session import create_engine, get_session
from app.github import GitHubClient
from app.logging import JsonFormatter
from app.main import create_app
from tests import fake_github
from tests.fake_github import FakeGitHub

BACKEND = REPO_ROOT / "backend"


def _test_database_url() -> str:
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return explicit
    try:
        # Same source as the app: the environment, then the repo-root .env file.
        base = str(Settings(environment=Environment.TEST).database_url)
    except ValueError:
        pytest.exit("Set DATABASE_URL (or TEST_DATABASE_URL) to run the tests.", returncode=2)
    url = make_url(base)
    return url.set(database=f"{url.database}_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()


async def _recreate_database(url: str) -> None:
    parsed = make_url(url)
    name = parsed.database
    if not name or not name.endswith("_test"):
        raise RuntimeError(f"refusing to drop {name!r}: test databases must end in _test")
    admin = await asyncpg.connect(
        user=parsed.username,
        password=parsed.password,
        host=parsed.host,
        port=parsed.port,
        database="postgres",
    )
    try:
        await admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        await admin.execute(f'CREATE DATABASE "{name}"')
    finally:
        await admin.close()


def alembic_config(url: str = TEST_DATABASE_URL) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.attributes["database_url"] = url
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture(scope="session", autouse=True)
def _database() -> None:
    asyncio.run(_recreate_database(TEST_DATABASE_URL))
    command.upgrade(alembic_config(), "head")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


PORTAL_ORIGIN = "http://testserver"


def make_settings(**overrides: object) -> Settings:
    """Settings for tests: the test database and the fake GitHub, never values from .env."""
    values: dict[str, object] = {
        "environment": Environment.TEST,
        "database_url": TEST_DATABASE_URL,
        "portal_origin": PORTAL_ORIGIN,
        "github_client_id": fake_github.CLIENT_ID,
        "github_client_secret": fake_github.CLIENT_SECRET,
        "github_oauth_url": fake_github.OAUTH_URL,
        "github_api_url": fake_github.API_URL,
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]  # pydantic-settings validates the dict


def production_settings(**overrides: object) -> Settings:
    """Valid production settings: real GitHub URLs and an https portal (SEC-2, SEC-17)."""
    values: dict[str, object] = {
        "environment": Environment.PRODUCTION,
        "portal_origin": "https://devbox.example",
        "github_oauth_url": "https://github.com",
        "github_api_url": "https://api.github.com",
    }
    values.update(overrides)
    return make_settings(**values)


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def github() -> FakeGitHub:
    return FakeGitHub()


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """A session inside an outer transaction that is always rolled back.

    It connects exactly as the API does, as the application role ``devbox_app`` (risk R7 in
    docs/changes/001-m0-catalog-and-accounts/PLAN.md), so a test passes only if the
    application role's grants allow what it does.
    """
    engine = create_engine(TEST_DATABASE_URL)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()
    await engine.dispose()


def make_test_app(settings: Settings, db_session: AsyncSession, github: FakeGitHub) -> FastAPI:
    """The real app, on the test transaction and the fake GitHub (SEC-17)."""
    application = create_app(settings)
    client = GitHubClient(settings, transport=github.transport)

    async def _session() -> AsyncIterator[AsyncSession]:
        yield db_session

    application.dependency_overrides[get_session] = _session
    application.dependency_overrides[get_github] = lambda: client
    return application


@pytest.fixture
def app(settings: Settings, db_session: AsyncSession, github: FakeGitHub) -> FastAPI:
    return make_test_app(settings, db_session, github)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
        yield c


@pytest.fixture
def log_output() -> Iterator[io.StringIO]:
    """Captures every log line as the production JSON formatter writes it."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    previous_level = root.level
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    try:
        yield stream
    finally:
        root.removeHandler(handler)
        root.setLevel(previous_level)


@pytest.fixture
async def owner_session() -> AsyncIterator[AsyncSession]:
    """Like ``db_session`` but as the database owner (the migration role). Only for tests that
    compare the two roles; never for exercising application code."""
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(bind=connection, expire_on_commit=False)
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()
    await engine.dispose()
