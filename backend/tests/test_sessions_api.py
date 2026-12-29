"""Sessions, sign-out, ``GET /me`` and CSRF (FR-7, SEC-2, SEC-3, SEC-10).

Plan: docs/changes/001-m0-catalog-and-accounts/PLAN.md §4.1, "Sessions" and "CSRF".
"""

from datetime import timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.audit
import app.auth.dependencies
from app.auth.cookies import SECURE_NAME
from app.auth.dependencies import utcnow
from app.auth.tokens import sha256_hex
from app.db.models import AppStatus, AuditEvent, Session, User
from tests.auth_helpers import SESSION_COOKIE, csrf_token, set_cookie, sign_in, write_headers
from tests.conftest import PORTAL_ORIGIN, make_settings, make_test_app
from tests.factories import make_app, make_user
from tests.fake_github import FakeGitHub, Profile

pytestmark = pytest.mark.anyio

ADA = Profile(id=601, login="ada", name="Ada Lovelace")
BOB = Profile(id=602, login="bob")


async def _signed_in(client: AsyncClient, github: FakeGitHub, profile: Profile = ADA) -> str:
    """Signs in and returns the session id from the cookie."""
    await sign_in(client, github, profile)
    session_id = client.cookies.get(SESSION_COOKIE)
    assert session_id
    return session_id


async def test_me_needs_a_session(client: AsyncClient) -> None:
    response = await client.get("/api/v1/me")
    assert response.status_code == 401


async def test_me_returns_the_user_and_csrf_token(client: AsyncClient, github: FakeGitHub) -> None:
    await _signed_in(client, github)
    body = (await client.get("/api/v1/me")).json()
    assert body.keys() == {"handle", "display_name", "is_admin", "csrf_token"}
    assert (body["handle"], body["display_name"], body["is_admin"]) == (
        "ada",
        "Ada Lovelace",
        False,
    )
    assert len(body["csrf_token"]) >= 43


async def test_session_id_is_stored_only_as_its_hash(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    session_id = await _signed_in(client, github)
    [stored] = (await db_session.execute(select(Session))).scalars().all()
    assert stored.id_hash == sha256_hex(session_id)
    assert session_id not in (stored.id_hash, stored.csrf_token)


async def test_localhost_cookie_attributes(client: AsyncClient, github: FakeGitHub) -> None:
    callback = github.approve(
        (await client.get("/api/v1/auth/github/login")).headers["location"], ADA
    )
    header = set_cookie(await client.get(callback), SESSION_COOKIE).lower()
    assert header.startswith(f"{SESSION_COOKIE}=")
    assert "httponly" in header
    assert "samesite=lax" in header
    assert "path=/" in header
    assert "secure" not in header


async def test_https_cookie_uses_host_prefix_and_secure(
    db_session: AsyncSession, github: FakeGitHub
) -> None:
    settings = make_settings(portal_origin="https://devbox.example")
    application = make_test_app(settings, db_session, github)
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="https://devbox.example") as c:
        login = await c.get("/api/v1/auth/github/login")
        callback = github.approve(login.headers["location"], ADA)
        header = set_cookie(await c.get(callback), SECURE_NAME)
    assert header.startswith(f"{SECURE_NAME}=")
    assert "Secure" in header
    assert "Domain" not in header


async def test_sign_in_rotates_the_session(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    first = await _signed_in(client, github)
    second = await _signed_in(client, github)
    assert first != second
    hashes = {s.id_hash for s in (await db_session.execute(select(Session))).scalars()}
    assert hashes == {sha256_hex(second)}


async def test_session_expires_after_24_idle_hours(
    client: AsyncClient, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _signed_in(client, github)
    later = utcnow() + timedelta(hours=24, seconds=1)
    monkeypatch.setattr(app.auth.dependencies, "utcnow", lambda: later)
    response = await client.get("/api/v1/me")
    assert response.status_code == 401
    assert f'{SESSION_COOKIE}=""' in response.headers["set-cookie"]


async def test_activity_keeps_the_session_alive(
    client: AsyncClient, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _signed_in(client, github)
    start = utcnow()
    for hours in (20, 40, 60):  # each visit is within 24 h of the previous one
        monkeypatch.setattr(
            app.auth.dependencies, "utcnow", lambda h=hours: start + timedelta(hours=h)
        )
        assert (await client.get("/api/v1/me")).status_code == 200


async def test_session_ends_after_14_days_however_active(
    client: AsyncClient,
    github: FakeGitHub,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await _signed_in(client, github)
    later = utcnow() + timedelta(days=14, seconds=1)
    # Recently active, so only the absolute limit applies.
    stored = (await db_session.execute(select(Session))).scalar_one()
    stored.last_seen_at = later - timedelta(minutes=1)
    await db_session.flush()
    monkeypatch.setattr(app.auth.dependencies, "utcnow", lambda: later)
    assert (await client.get("/api/v1/me")).status_code == 401
    assert (await db_session.execute(select(Session))).first() is None


async def test_unknown_session_cookie_is_cleared(client: AsyncClient) -> None:
    client.cookies.set(SESSION_COOKIE, "made-up")
    response = await client.get("/api/v1/me")
    assert response.status_code == 401
    assert f'{SESSION_COOKIE}=""' in response.headers["set-cookie"]


async def test_sign_out_ends_the_session_and_clears_the_cookie(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await _signed_in(client, github)
    response = await client.post("/api/v1/auth/logout", headers=await write_headers(client))
    assert response.status_code == 204
    assert f'{SESSION_COOKIE}=""' in response.headers["set-cookie"]
    assert (await db_session.execute(select(Session))).first() is None
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_sign_out_is_audited(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await _signed_in(client, github)
    await client.post("/api/v1/auth/logout", headers=await write_headers(client))
    actions = (await db_session.execute(select(AuditEvent.action))).scalars().all()
    assert actions == ["user.sign_in", "user.sign_out"]


async def test_sign_out_ends_only_this_browsers_session(
    app: FastAPI, client: AsyncClient, github: FakeGitHub
) -> None:
    await _signed_in(client, github)
    async with AsyncClient(transport=ASGITransport(app=app), base_url=PORTAL_ORIGIN) as other:
        await _signed_in(other, github)
        await other.post("/api/v1/auth/logout", headers=await write_headers(other))
    assert (await client.get("/api/v1/me")).status_code == 200


async def test_sign_out_needs_a_session(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/logout", headers={"Origin": PORTAL_ORIGIN})
    assert response.status_code == 401


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": PORTAL_ORIGIN},
        {"Origin": PORTAL_ORIGIN, "X-CSRF-Token": "wrong"},
        {"Origin": "https://evil.example", "X-CSRF-Token": "<valid>"},
        {"X-CSRF-Token": "<valid>"},
        {"Origin": "null", "X-CSRF-Token": "<valid>"},
    ],
    ids=["nothing", "no-token", "wrong-token", "foreign-origin", "no-origin", "null-origin"],
)
async def test_writes_without_token_and_origin_are_refused(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession, headers: dict[str, str]
) -> None:
    await _signed_in(client, github)
    token = await csrf_token(client)
    sent = {k: (token if v == "<valid>" else v) for k, v in headers.items()}
    response = await client.post("/api/v1/auth/logout", headers=sent)
    assert response.status_code == 403
    assert (await db_session.execute(select(Session))).first() is not None


async def test_another_users_csrf_token_is_refused(
    app: FastAPI, client: AsyncClient, github: FakeGitHub
) -> None:
    await _signed_in(client, github)
    async with AsyncClient(transport=ASGITransport(app=app), base_url=PORTAL_ORIGIN) as other:
        await _signed_in(other, github, BOB)
        bobs_token = await csrf_token(other)
    headers = {"Origin": PORTAL_ORIGIN, "X-CSRF-Token": bobs_token}
    assert (await client.post("/api/v1/auth/logout", headers=headers)).status_code == 403


async def test_signed_in_viewer_sees_their_own_draft(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    """FR-5 now that sign-in exists: the provider sees a draft; nobody else does."""
    await _signed_in(client, github)
    ada = (await db_session.execute(select(User).where(User.github_id == ADA.id))).scalar_one()
    draft = await make_app(db_session, ada, status=AppStatus.DRAFT)
    assert (await client.get(f"/api/v1/apps/{draft.slug}")).status_code == 200
    client.cookies.clear()
    assert (await client.get(f"/api/v1/apps/{draft.slug}")).status_code == 404


async def test_another_signed_in_user_gets_404_for_a_draft(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    """SEC-9: the draft's existence does not leak to another user."""
    owner = await make_user(db_session)
    draft = await make_app(db_session, owner, status=AppStatus.DRAFT)
    await _signed_in(client, github, BOB)
    assert (await client.get(f"/api/v1/apps/{draft.slug}")).status_code == 404


async def test_admin_sees_any_draft(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession
) -> None:
    await make_user(db_session, github_id=BOB.id, handle="bob", is_admin=True)
    draft = await make_app(db_session, await make_user(db_session), status=AppStatus.DRAFT)
    await _signed_in(client, github, BOB)
    assert (await client.get(f"/api/v1/apps/{draft.slug}")).status_code == 200


async def test_audit_failure_rolls_back_the_sign_out(
    client: AsyncClient,
    github: FakeGitHub,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SEC-10: the session survives when its sign-out event cannot be written (PLAN R6)."""

    async def failing_record(*args: object, **kwargs: object) -> None:
        raise RuntimeError("audit insert failed")

    await _signed_in(client, github)
    headers = await write_headers(client)
    monkeypatch.setattr(app.audit, "record", failing_record)
    with pytest.raises(RuntimeError, match="audit insert failed"):
        await client.post("/api/v1/auth/logout", headers=headers)
    await db_session.rollback()  # what the request's session does when the handler raises
    assert (await db_session.execute(select(Session))).first() is not None
