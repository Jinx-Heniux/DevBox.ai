"""Audit events (SEC-10, FR-13, PRIV-3)."""

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import SYSTEM, Action, Actor, RequestContext, record, text_hash
from app.db.models import ActorKind, AuditEvent, AuditEventContext
from app.logging import request_id_var
from tests.factories import make_user

pytestmark = pytest.mark.anyio


async def test_event_and_context_are_split(db_session: AsyncSession) -> None:
    user = await make_user(db_session, handle="octo")
    token = request_id_var.set("req-123")
    try:
        event = await record(
            db_session,
            actor=Actor(kind=ActorKind.USER, id=user.id, handle="octo"),
            action=Action.APP_UPDATE,
            target_type="app",
            target_id="some-id",
            changes={"name": {"old": "A", "new": "B"}},
            context=RequestContext(ip="203.0.113.7", user_agent="pytest-agent"),
        )
    finally:
        request_id_var.reset(token)

    stored = await db_session.get(AuditEvent, event.id)
    assert stored is not None
    assert stored.actor_id == user.id
    assert stored.actor_kind == "user"
    assert stored.action == "app.update"
    assert stored.changes == {"name": {"old": "A", "new": "B"}}
    assert stored.request_id == "req-123"
    assert stored.occurred_at is not None
    # PRIV-3: nothing personal in audit_events itself.
    row = str({c.name: getattr(stored, c.name) for c in AuditEvent.__table__.columns})
    assert "203.0.113.7" not in row
    assert "pytest-agent" not in row
    assert "octo" not in row

    context = await db_session.get(AuditEventContext, event.id)
    assert context is not None
    assert str(context.ip) == "203.0.113.7"
    assert context.user_agent == "pytest-agent"
    assert context.actor_handle == "octo"


async def test_system_event_without_context(db_session: AsyncSession) -> None:
    event = await record(
        db_session, actor=SYSTEM, action=Action.ADMIN_GRANT, target_type="user", target_id="u1"
    )
    stored = await db_session.get(AuditEvent, event.id)
    assert stored is not None
    assert (stored.actor_id, stored.actor_kind, stored.changes) == (None, "system", {})
    assert await db_session.get(AuditEventContext, event.id) is None


async def test_event_rolls_back_with_the_callers_transaction(db_session: AsyncSession) -> None:
    async def count() -> int:
        return (await db_session.execute(select(func.count()).select_from(AuditEvent))).scalar_one()

    before = await count()
    savepoint = await db_session.begin_nested()
    await make_user(db_session, handle="rolled-back")
    await record(
        db_session, actor=SYSTEM, action=Action.ADMIN_GRANT, target_type="user", target_id="u"
    )
    assert await count() == before + 1
    await savepoint.rollback()
    assert await count() == before


def test_actor_kind_and_id_must_agree() -> None:
    with pytest.raises(ValueError, match="system actors"):
        Actor(kind=ActorKind.SYSTEM, id=uuid.uuid4())
    with pytest.raises(ValueError, match="system actors"):
        Actor(kind=ActorKind.USER)


def test_actions_match_fr13() -> None:
    assert {a.value for a in Action} == {
        "user.sign_in", "user.sign_out", "app.create", "app.update", "app.publish",
        "app.unpublish", "app.delete", "app.takedown", "app.restore", "report.create",
        "report.resolve", "admin.grant", "admin.revoke",
    }  # fmt: skip


def test_text_hash() -> None:
    assert text_hash("") == (
        "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    assert text_hash("a") != text_hash("b")
