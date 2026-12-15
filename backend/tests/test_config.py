"""FR-15 — OpenAPI docs only outside production."""

import pytest
from httpx import ASGITransport, AsyncClient

import app.main
from app.config import Environment, Settings
from app.main import create_app
from tests.conftest import TEST_DATABASE_URL

pytestmark = pytest.mark.anyio


def _settings(environment: Environment) -> Settings:
    return Settings(environment=environment, database_url=TEST_DATABASE_URL)


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
async def test_docs_disabled_in_production(path: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.main, "configure_logging", lambda level: None)
    application = create_app(_settings(Environment.PRODUCTION))
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://t") as c:
        assert (await c.get(path)).status_code == 404


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
async def test_docs_enabled_in_development(path: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.main, "configure_logging", lambda level: None)
    application = create_app(_settings(Environment.DEVELOPMENT))
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://t") as c:
        assert (await c.get(path)).status_code == 200


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="database_url"):
        Settings(_env_file=None)
