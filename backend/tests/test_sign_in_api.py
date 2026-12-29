"""GitHub sign-in through the API, against the fake GitHub (FR-6, SEC-1, SEC-4, SEC-15, PRIV-1).

Plan: docs/changes/001-m0-catalog-and-accounts/PLAN.md §4.1, "Sign-in".
"""

import io
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

import app.audit
import app.routers.auth
from app.auth.dependencies import utcnow
from app.db.models import AuditEvent, AuditEventContext, OAuthState, Session, User
from tests.auth_helpers import BINDING_COOKIE, SESSION_COOKIE, set_cookie, sign_in, start_sign_in
from tests.conftest import PORTAL_ORIGIN, make_settings, make_test_app
from tests.fake_github import FakeGitHub, Profile

pytestmark = pytest.mark.anyio

ADA = Profile(id=501, login="ada", name="Ada Lovelace")


def _query(url: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


async def test_login_redirects_to_github_without_scopes(client: AsyncClient) -> None:
    query = _query(await start_sign_in(client))
    assert "scope" not in query
    assert query["code_challenge_method"] == "S256"
    assert query["redirect_uri"] == "http://testserver/api/v1/auth/github/callback"
    assert len(query["state"]) >= 43  # 256 bits, base64url


async def test_state_is_stored_only_as_a_hash(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    state = _query(await start_sign_in(client))["state"]
    stored = (await db_session.execute(select(OAuthState))).scalars().all()
    assert len(stored) == 1
    assert stored[0].state_hash != state
    assert len(stored[0].state_hash) == 64


async def test_first_sign_in_creates_the_user(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await sign_in(client, github, ADA)
    user = (await db_session.execute(select(User).where(User.github_id == 501))).scalar_one()
    assert (user.handle, user.display_name, user.is_admin) == ("ada", "Ada Lovelace", False)
    assert user.avatar_url == ADA.avatar_url
    assert user.last_sign_in_at is not None


async def test_later_sign_in_refreshes_handle_and_name(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await sign_in(client, github, ADA)
    await sign_in(client, github, Profile(id=501, login="ada-l", name="Ada King"))
    users = (await db_session.execute(select(User).where(User.github_id == 501))).scalars().all()
    assert [(u.handle, u.display_name) for u in users] == [("ada-l", "Ada King")]


async def test_sign_in_returns_to_next(client: AsyncClient, github: FakeGitHub) -> None:
    assert (
        await sign_in(client, github, ADA, next_path="/provider/apps/new") == "/provider/apps/new"
    )


@pytest.mark.parametrize("next_path", ["https://evil.example/", "//evil.example", "/\\evil"])
async def test_sign_in_never_redirects_off_site(
    client: AsyncClient, github: FakeGitHub, next_path: str
) -> None:
    assert await sign_in(client, github, ADA, next_path=next_path) == "/"


async def test_pkce_verifier_is_sent_and_checked(client: AsyncClient, github: FakeGitHub) -> None:
    await sign_in(client, github, ADA)
    exchange = next(r for r in github.requests if r.url.path == "/login/oauth/access_token")
    form = _query("?" + exchange.content.decode())
    assert form["code_verifier"]
    assert "scope" not in form


async def test_state_works_only_once(client: AsyncClient, github: FakeGitHub) -> None:
    callback = github.approve(await start_sign_in(client), ADA)
    binding = client.cookies[BINDING_COOKIE]
    assert SESSION_COOKIE in (await client.get(callback)).cookies
    client.cookies.clear()
    client.cookies.set(BINDING_COOKIE, binding)  # same browser, same state, second use
    replay = await client.get(callback)
    assert replay.headers["location"] == "/?sign_in=failed"
    assert SESSION_COOKIE not in replay.cookies


async def test_state_expires_after_ten_minutes(
    client: AsyncClient, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    callback = github.approve(await start_sign_in(client, "/apps"), ADA)
    later = utcnow() + timedelta(minutes=10, seconds=1)
    monkeypatch.setattr(app.routers.auth, "utcnow", lambda: later)
    response = await client.get(callback)
    assert response.headers["location"] == "/apps?sign_in=failed"
    assert SESSION_COOKIE not in response.cookies


@pytest.mark.parametrize(
    "callback",
    [
        "/api/v1/auth/github/callback",
        "/api/v1/auth/github/callback?code=abc",
        "/api/v1/auth/github/callback?code=abc&state=unknown",
    ],
)
async def test_callback_without_a_known_state_fails(client: AsyncClient, callback: str) -> None:
    response = await client.get(callback)
    assert response.status_code == 302
    assert response.headers["location"] == "/?sign_in=failed"


async def test_cancelling_on_github_returns_with_the_failure_flag(
    client: AsyncClient, github: FakeGitHub
) -> None:
    authorize_url = await start_sign_in(client, "/apps?q=wiki")
    response = await client.get(github.cancel(authorize_url))
    assert response.headers["location"] == "/apps?q=wiki&sign_in=failed"


@pytest.mark.parametrize("failure", ["exchange_status", "profile_status"])
async def test_github_failure_fails_the_sign_in(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession, failure: str
) -> None:
    setattr(github, failure, 502)
    callback = github.approve(await start_sign_in(client), ADA)
    response = await client.get(callback)
    assert response.headers["location"] == "/?sign_in=failed"
    assert (await db_session.execute(select(User))).first() is None


async def test_wrong_code_fails_the_sign_in(client: AsyncClient, github: FakeGitHub) -> None:
    callback = github.approve(await start_sign_in(client), ADA)
    forged = callback.replace("code=", "code=x")
    assert (await client.get(forged)).headers["location"] == "/?sign_in=failed"


async def test_access_token_is_revoked_after_the_profile_call(
    client: AsyncClient, github: FakeGitHub
) -> None:
    await sign_in(client, github, ADA)
    assert github.issued_tokens
    assert set(github.issued_tokens) == github.revoked


async def test_failed_revocation_does_not_fail_the_sign_in(
    client: AsyncClient, github: FakeGitHub
) -> None:
    github.revoke_status = 500
    assert await sign_in(client, github, ADA) == "/"


async def test_access_token_is_never_stored_or_logged(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession, log_output: io.StringIO
) -> None:
    await sign_in(client, github, ADA)
    [token] = github.issued_tokens
    for table in ("users", "sessions", "oauth_states", "audit_events", "audit_event_context"):
        rows = (await db_session.execute(text(f"select t::text from {table} t"))).scalars().all()  # noqa: S608  # fixed table names
        assert not any(token in row for row in rows), table
    assert token not in log_output.getvalue()


async def test_email_from_github_is_not_stored(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await sign_in(client, github, ADA)
    rows = (await db_session.execute(text("select u::text from users u"))).scalars().all()
    assert not any("never-stored@example.org" in row for row in rows)


async def test_sign_in_is_audited_with_context_apart(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await sign_in(client, github, ADA)
    event = (
        await db_session.execute(select(AuditEvent).where(AuditEvent.action == "user.sign_in"))
    ).scalar_one()
    user = (await db_session.execute(select(User))).scalar_one()
    assert (event.actor_id, event.target_type, event.target_id) == (user.id, "user", str(user.id))
    context = await db_session.get(AuditEventContext, event.id)
    assert context is not None
    assert context.actor_handle == "ada"


async def test_login_is_unavailable_without_github_credentials(
    db_session: AsyncSession, github: FakeGitHub
) -> None:
    application = make_test_app(make_settings(github_client_id=""), db_session, github)
    async with AsyncClient(transport=ASGITransport(app=application), base_url=PORTAL_ORIGIN) as c:
        response = await c.get("/api/v1/auth/github/login")
    assert response.status_code == 503


# D-20: the state only works in the browser that started the sign-in (login CSRF).


async def test_callback_from_another_browser_is_refused(
    app: FastAPI, client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    """The attacker starts and approves a sign-in, then sends the callback link to a victim."""
    callback = github.approve(await start_sign_in(client), ADA)
    async with AsyncClient(transport=ASGITransport(app=app), base_url=PORTAL_ORIGIN) as victim:
        response = await victim.get(callback)
    assert response.headers["location"] == "/?sign_in=failed"
    assert SESSION_COOKIE not in response.cookies
    assert (await db_session.execute(select(User))).first() is None


async def test_callback_with_another_sign_ins_binding_is_refused(
    client: AsyncClient, github: FakeGitHub
) -> None:
    callback = github.approve(await start_sign_in(client), ADA)
    await start_sign_in(client)  # a second sign-in in this browser replaces the binding
    assert (await client.get(callback)).headers["location"] == "/?sign_in=failed"


async def test_binding_cookie_attributes_and_lifetime(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/github/login")
    header = set_cookie(response, BINDING_COOKIE).lower()
    state = _query(response.headers["location"])["state"]
    assert header.startswith(f"{BINDING_COOKIE}={state.lower()};")
    for attribute in ("httponly", "samesite=lax", "path=/", "max-age=600"):
        assert attribute in header


async def test_binding_cookie_is_cleared_after_the_callback(
    client: AsyncClient, github: FakeGitHub
) -> None:
    response = await client.get(github.approve(await start_sign_in(client), ADA))
    assert set_cookie(response, BINDING_COOKIE).startswith(f'{BINDING_COOKIE}="";')


async def test_binding_cookie_is_cleared_after_a_failed_callback(
    client: AsyncClient, github: FakeGitHub
) -> None:
    response = await client.get(github.cancel(await start_sign_in(client)))
    assert set_cookie(response, BINDING_COOKIE).startswith(f'{BINDING_COOKIE}="";')


# SEC-10: sign-in and its audit event commit together, or not at all (PLAN R6).


async def test_audit_failure_rolls_back_the_sign_in(
    client: AsyncClient,
    github: FakeGitHub,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def failing_record(*args: object, **kwargs: object) -> None:
        raise RuntimeError("audit insert failed")

    callback = github.approve(await start_sign_in(client), ADA)
    monkeypatch.setattr(app.audit, "record", failing_record)
    with pytest.raises(RuntimeError, match="audit insert failed"):
        await client.get(callback)
    await db_session.rollback()  # what the request's session does when the handler raises
    assert (await db_session.execute(select(User))).first() is None
    assert (await db_session.execute(select(Session))).first() is None
