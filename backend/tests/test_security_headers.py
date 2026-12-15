"""SEC-6, NFR-5 — security headers on every response."""

import pytest
from httpx import ASGITransport, AsyncClient

import app.main
from app.config import Environment, Settings
from app.main import create_app
from tests.conftest import TEST_DATABASE_URL

pytestmark = pytest.mark.anyio

# Copied from SPEC.md §3 on purpose: a change to the policy must change both places.
EXPECTED_CSP = (
    "default-src 'self'; script-src 'self'; "
    "style-src 'self' 'sha256-Fd0QD0FqL+7/xbtxgLdOiaqgrzQ+aCPAt30l0g1PmgI=' "
    "'sha256-UmtTyyLNQnYAvy909krSz5Ex3J0XukTxr54qJ6RJ2PA=' "
    "'sha256-47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU='; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
    "form-action 'self' https://github.com; frame-ancestors 'none'; "
    "base-uri 'none'; object-src 'none'"
)

EXPECTED = {
    "content-security-policy": EXPECTED_CSP,
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "x-frame-options": "DENY",
    "permissions-policy": "camera=(), microphone=(), geolocation=()",
}


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", "/api/v1/health"), ("GET", "/api/v1/missing"), ("POST", "/api/v1/health")],
)
async def test_headers_on_success_and_error_responses(
    client: AsyncClient, method: str, path: str
) -> None:
    response = await client.request(method, path)
    for name, value in EXPECTED.items():
        assert response.headers.get_list(name) == [value], name


async def test_no_hsts_in_tests_or_development(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert "strict-transport-security" not in response.headers


async def test_hsts_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.main, "configure_logging", lambda level: None)
    settings = Settings(environment=Environment.PRODUCTION, database_url=TEST_DATABASE_URL)
    application = create_app(settings)
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://t") as c:
        response = await c.get("/api/v1/health")
    assert response.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
