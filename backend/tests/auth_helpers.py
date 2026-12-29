"""Sign a test client in through the real OAuth flow, against the fake GitHub (SEC-17)."""

from httpx import AsyncClient, Response

from tests.conftest import PORTAL_ORIGIN
from tests.fake_github import FakeGitHub, Profile

SESSION_COOKIE = "devbox_session"  # the plain-http localhost name (SEC-2)
BINDING_COOKIE = "devbox_oauth"  # the plain-http localhost name (D-20)


def set_cookie(response: Response, name: str) -> str:
    """The one ``Set-Cookie`` header for cookie ``name``."""
    [header] = [h for h in response.headers.get_list("set-cookie") if h.startswith(f"{name}=")]
    return header


async def start_sign_in(client: AsyncClient, next_path: str | None = None) -> str:
    """``GET /auth/github/login``; returns the GitHub authorize URL it redirects to."""
    params = {"next": next_path} if next_path is not None else {}
    response = await client.get("/api/v1/auth/github/login", params=params)
    assert response.status_code == 302, response.text
    return response.headers["location"]


async def sign_in(
    client: AsyncClient, github: FakeGitHub, profile: Profile, next_path: str | None = None
) -> str:
    """Complete a sign-in; returns where the callback redirected. Cookie ends up on ``client``."""
    authorize_url = await start_sign_in(client, next_path)
    response = await client.get(github.approve(authorize_url, profile))
    assert response.status_code == 302, response.text
    assert SESSION_COOKIE in response.cookies, "sign-in set no session cookie"
    return response.headers["location"]


async def csrf_token(client: AsyncClient) -> str:
    response = await client.get("/api/v1/me")
    assert response.status_code == 200, response.text
    token: str = response.json()["csrf_token"]
    return token


async def write_headers(client: AsyncClient) -> dict[str, str]:
    """Headers a same-origin portal write carries (SEC-3)."""
    return {"Origin": PORTAL_ORIGIN, "X-CSRF-Token": await csrf_token(client)}
