"""Test data builders. They write through the session they are given (the application role)."""

import itertools
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import App, AppStatus, User

_seq = itertools.count(1)
BASE_TIME = datetime(2026, 12, 1, tzinfo=UTC)


async def make_user(session: AsyncSession, *, is_admin: bool = False, **fields: Any) -> User:
    n = next(_seq)
    user = User(
        github_id=fields.pop("github_id", 10_000 + n),
        handle=fields.pop("handle", f"user-{n}"),
        is_admin=is_admin,
        **fields,
    )
    session.add(user)
    await session.flush()
    return user


async def make_app(
    session: AsyncSession,
    provider: User | None,
    *,
    status: AppStatus = AppStatus.PUBLISHED,
    published_days_ago: int | None = None,
    **fields: Any,
) -> App:
    n = next(_seq)
    published_at = None
    if status is not AppStatus.DRAFT:
        days = published_days_ago if published_days_ago is not None else n
        published_at = BASE_TIME - timedelta(days=days)
    app = App(
        slug=fields.pop("slug", f"app-{n}"),
        provider_id=provider.id if provider else None,
        name=fields.pop("name", f"App {n}"),
        summary=fields.pop("summary", "A self-hosted app."),
        description=fields.pop("description", ""),
        category_id=fields.pop("category_id", "dev-tools"),
        tags=fields.pop("tags", []),
        license=fields.pop("license", "MIT"),
        repo_url=fields.pop("repo_url", f"https://example.org/repo-{n}"),
        status=status,
        published_at=published_at,
        takedown_reason="Reason for this test." if status is AppStatus.TAKEN_DOWN else None,
        **fields,
    )
    session.add(app)
    await session.flush()
    return app
