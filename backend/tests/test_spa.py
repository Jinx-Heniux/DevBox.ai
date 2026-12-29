"""SPEC.md §2.1, SEC-6, UX-2 — the backend serves the built SPA under its security headers."""

import json
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

import app.main
from app.config import Environment, Settings
from app.main import create_app
from tests.conftest import BACKEND, TEST_DATABASE_URL, make_settings, production_settings
from tests.test_security_headers import EXPECTED

pytestmark = pytest.mark.anyio

INDEX = "<!doctype html><title>DevBox.ai</title><div id=app></div>"


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    (tmp_path / "index.html").write_text(INDEX)
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)")
    (tmp_path / "fonts").mkdir()
    (tmp_path / "fonts" / "a.woff2").write_bytes(b"wOF2")
    (tmp_path.parent / "secret.txt").write_text("outside dist")
    return tmp_path


async def _client(
    dist: Path, environment: Environment = Environment.TEST
) -> AsyncIterator[AsyncClient]:
    if environment is Environment.PRODUCTION:
        settings = production_settings(frontend_dist=dist)
    else:
        settings = make_settings(environment=environment, frontend_dist=dist)
    application = create_app(settings)
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://t") as c:
        yield c


@pytest.fixture
async def spa(dist: Path) -> AsyncIterator[AsyncClient]:
    async for c in _client(dist):
        yield c


async def test_index_served_at_root_with_security_headers(spa: AsyncClient) -> None:
    response = await spa.get("/")
    assert response.status_code == 200
    assert response.text == INDEX
    assert response.headers["content-type"].startswith("text/html")
    for name, value in EXPECTED.items():
        assert response.headers[name] == value
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", ["/apps", "/apps/some-app", "/categories/dev-tools", "/x/y/z"])
async def test_client_routes_fall_back_to_index(spa: AsyncClient, path: str) -> None:
    response = await spa.get(path)
    assert response.status_code == 200
    assert response.text == INDEX
    assert response.headers["content-security-policy"] == EXPECTED["content-security-policy"]


async def test_fingerprinted_assets_are_cached_for_a_year(spa: AsyncClient) -> None:
    response = await spa.get("/assets/index-abc123.js")
    assert response.status_code == 200
    assert response.text == "console.log(1)"
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert response.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("path", ["/assets/index-old999.js", "/assets/x/y.css"])
async def test_missing_assets_are_404_not_index(spa: AsyncClient, path: str) -> None:
    # Review #035 R-3: a stale tab asking for an old chunk must not get index.html as a script.
    response = await spa.get(path)
    assert response.status_code == 404
    assert response.text != INDEX
    assert response.headers["content-security-policy"] == EXPECTED["content-security-policy"]


async def test_other_static_files_are_revalidated(spa: AsyncClient) -> None:
    response = await spa.get("/fonts/a.woff2")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", ["/api/v1/missing", "/api/v2/apps", "/api"])
async def test_unknown_api_paths_stay_json_404(spa: AsyncClient, path: str) -> None:
    response = await spa.get(path)
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"


async def test_api_routes_still_win(spa: AsyncClient) -> None:
    response = await spa.get("/api/v1/health")
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    "path", ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"]
)
async def test_no_path_traversal_out_of_dist(spa: AsyncClient, path: str) -> None:
    response = await spa.get(path)
    assert "outside dist" not in response.text


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
async def test_docs_not_replaced_by_spa_in_production(
    dist: Path, path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app.main, "configure_logging", lambda level: None)
    async for c in _client(dist, Environment.PRODUCTION):
        assert (await c.get(path)).status_code == 404


def test_dist_without_index_refused(tmp_path: Path) -> None:
    settings = Settings(
        environment=Environment.TEST, database_url=TEST_DATABASE_URL, frontend_dist=tmp_path
    )
    with pytest.raises(RuntimeError, match=r"no index\.html"):
        create_app(settings)


async def test_no_spa_without_frontend_dist(client: AsyncClient) -> None:
    assert (await client.get("/apps")).status_code == 404


def test_export_openapi_script_prints_the_schema() -> None:
    result = subprocess.run(  # noqa: S603  # fixed arguments, no user input
        [sys.executable, str(BACKEND / "scripts" / "export_openapi.py")],
        capture_output=True,
        text=True,
        check=True,
        cwd=BACKEND,
    )
    schema = json.loads(result.stdout)
    assert "/api/v1/apps" in schema["paths"]
    assert "AppSummary" in schema["components"]["schemas"]
