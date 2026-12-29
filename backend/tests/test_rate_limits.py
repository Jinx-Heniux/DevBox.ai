"""Rate limits stored in Postgres (SEC-5, NFR-4).

Plan: docs/changes/001-m0-catalog-and-accounts/PLAN.md §4.1, "Rate limits". Reports
(5/hour per user) arrive with step 9.
"""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.auth.dependencies
from app.config import Settings
from app.db.models import RateLimitBucket, User
from app.services import rate_limits
from tests.auth_helpers import sign_in, write_headers
from tests.conftest import PORTAL_ORIGIN, make_test_app
from tests.fake_github import FakeGitHub, Profile

pytestmark = pytest.mark.anyio

NOW = datetime(2026, 12, 28, 12, 0, 30, tzinfo=UTC)
LOGIN = "/api/v1/auth/github/login"
CALLBACK = "/api/v1/auth/github/callback"


async def test_requests_within_the_limit_are_allowed(db_session: AsyncSession) -> None:
    results = [
        await rate_limits.hit(db_session, rate_limits.WRITES, "user:a", NOW) for _ in range(61)
    ]
    assert results == [True] * 60 + [False]


async def test_a_new_window_starts_counting_again(db_session: AsyncSession) -> None:
    for _ in range(60):
        await rate_limits.hit(db_session, rate_limits.WRITES, "user:a", NOW)
    assert not await rate_limits.hit(db_session, rate_limits.WRITES, "user:a", NOW)
    next_minute = NOW + timedelta(minutes=1)
    assert await rate_limits.hit(db_session, rate_limits.WRITES, "user:a", next_minute)


async def test_subjects_and_limits_are_counted_apart(db_session: AsyncSession) -> None:
    for _ in range(60):
        await rate_limits.hit(db_session, rate_limits.WRITES, "user:a", NOW)
    assert await rate_limits.hit(db_session, rate_limits.WRITES, "user:b", NOW)
    assert await rate_limits.hit(db_session, rate_limits.SIGN_IN_START, "user:a", NOW)


async def test_old_buckets_are_deleted(db_session: AsyncSession) -> None:
    await rate_limits.hit(db_session, rate_limits.WRITES, "user:a", NOW)
    await rate_limits.hit(db_session, rate_limits.WRITES, "user:b", NOW + timedelta(hours=3))
    keys = (await db_session.execute(select(RateLimitBucket.key))).scalars().all()
    assert keys == ["writes:user:b"]


async def test_ip_addresses_are_not_stored(client: AsyncClient, db_session: AsyncSession) -> None:
    await client.get(LOGIN)
    keys = (await db_session.execute(select(RateLimitBucket.key))).scalars().all()
    assert keys
    assert not any("127.0.0.1" in key for key in keys)


@pytest.fixture
def one_window(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every request counts in the same window, however close to a minute boundary."""
    now = datetime.now(UTC)
    monkeypatch.setattr(app.auth.dependencies, "utcnow", lambda: now)


@pytest.mark.usefixtures("one_window")
@pytest.mark.parametrize("path", [LOGIN, CALLBACK])
async def test_sign_in_is_limited_to_10_a_minute_per_ip(client: AsyncClient, path: str) -> None:
    statuses = [(await client.get(path)).status_code for _ in range(11)]
    assert statuses[:10] == [302] * 10
    assert statuses[10] == 429


@pytest.mark.usefixtures("one_window")
async def test_limit_holds_across_two_api_processes(
    settings: Settings, db_session: AsyncSession, github: FakeGitHub
) -> None:
    """Two app instances on one database share the count (SEC-5)."""
    apps = [make_test_app(settings, db_session, github) for _ in range(2)]
    clients = [AsyncClient(transport=ASGITransport(app=a), base_url=PORTAL_ORIGIN) for a in apps]
    try:
        statuses = [(await clients[i % 2].get(LOGIN)).status_code for i in range(11)]
    finally:
        for c in clients:
            await c.aclose()
    assert statuses[-1] == 429
    assert statuses[:-1] == [302] * 10


async def test_writes_are_limited_to_60_a_minute_per_user(
    client: AsyncClient, github: FakeGitHub, db_session: AsyncSession, one_window: None
) -> None:
    await sign_in(client, github, Profile(id=701, login="ada"))
    ada = (await db_session.execute(select(User).where(User.github_id == 701))).scalar_one()
    now = app.auth.dependencies.utcnow()
    for _ in range(60):
        await rate_limits.hit(db_session, rate_limits.WRITES, f"user:{ada.id}", now)
    response = await client.post("/api/v1/auth/logout", headers=await write_headers(client))
    assert response.status_code == 429
