"""Async database engine and the per-request session dependency."""

import re
from collections.abc import AsyncIterator
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Application role created by migration 0002 (SPEC.md §12.1). Lowercase identifier only, so it
# can be put into SET ROLE safely.
APP_ROLE = "devbox_app"
_ROLE_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


def create_engine(database_url: str, role: str | None = APP_ROLE) -> AsyncEngine:
    """Engine for the API. Every connection runs as ``role``.

    Risk R7 in docs/changes/001-m0-catalog-and-accounts/PLAN.md.

    Deployed environments log in as a role that is only a member of ``devbox_app``. Local
    development logs in as the database owner; because ``role`` is sent as a startup parameter,
    it becomes the session's default role, so the API and the tests still run with the
    application role's restricted grants (for example, no UPDATE or DELETE on
    ``audit_events``), and neither a rollback nor ``RESET ROLE`` undoes it.
    """
    connect_args: dict[str, Any] = {}
    if role is not None:
        if not _ROLE_NAME.fullmatch(role):
            raise ValueError(f"invalid database role name: {role!r}")
        connect_args["server_settings"] = {"role": role}
    return create_async_engine(database_url, pool_pre_ping=True, connect_args=connect_args)


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. Services commit explicitly; anything uncommitted rolls back."""
    sessionmaker: async_sessionmaker[AsyncSession] = request.app.state.sessionmaker
    async with sessionmaker() as session:
        yield session
