"""FR-15 — OpenAPI docs only outside production."""

import pytest
from httpx import ASGITransport, AsyncClient

import app.main
from app.config import Environment, Settings
from app.main import create_app
from tests.conftest import make_settings, production_settings

pytestmark = pytest.mark.anyio


def _settings(environment: Environment) -> Settings:
    if environment is Environment.PRODUCTION:
        return production_settings()
    return make_settings(environment=environment)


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


# SEC-17: production refuses to start with any GitHub but the real one.


def test_production_accepts_the_real_github() -> None:
    settings = production_settings()
    assert settings.github_oauth_url == "https://github.com"
    assert settings.github_api_url == "https://api.github.com"


@pytest.mark.parametrize(
    "override",
    [
        {"github_oauth_url": "http://github.test"},
        {"github_api_url": "http://api.github.test"},
        {"github_oauth_url": "http://127.0.0.1:9000", "github_api_url": "http://127.0.0.1:9000"},
    ],
)
def test_production_refuses_a_fake_github(override: dict[str, str]) -> None:
    with pytest.raises(ValueError, match="SEC-17"):
        production_settings(**override)


def test_production_refuses_a_plain_http_portal() -> None:
    with pytest.raises(ValueError, match="https PORTAL_ORIGIN"):
        production_settings(portal_origin="http://devbox.example")


@pytest.mark.parametrize("field", ["github_client_id", "github_client_secret"])
def test_production_needs_github_credentials(field: str) -> None:
    with pytest.raises(ValueError, match="GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET"):
        production_settings(**{field: ""})


def test_tests_may_use_a_fake_github() -> None:
    assert make_settings().github_oauth_url == "http://github.test"


@pytest.mark.parametrize(
    "origin",
    ["devbox.example", "https://devbox.example/", "https://devbox.example/path", "ftp://x"],
)
def test_origins_must_be_scheme_and_host_only(origin: str) -> None:
    with pytest.raises(ValueError, match="origin"):
        make_settings(portal_origin=origin)


def test_secure_cookies_follow_the_portal_scheme() -> None:
    assert make_settings(portal_origin="https://devbox.example").secure_cookies
    assert not make_settings(portal_origin="http://localhost:5173").secure_cookies
