"""Audit events (SEC-10, FR-13, PRIV-3).

``record()`` adds the event to the caller's session and flushes it, but never commits: the
event commits or rolls back together with the write it describes. Personal data (IP, user
agent, handle at the time) goes to ``audit_event_context``, never to ``audit_events``.
"""

import hashlib
from dataclasses import dataclass
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ActorKind, AuditEvent, AuditEventContext
from app.logging import request_id_var


class Action(StrEnum):
    """Every audited action in M0 (FR-13)."""

    USER_SIGN_IN = "user.sign_in"
    USER_SIGN_OUT = "user.sign_out"
    APP_CREATE = "app.create"
    APP_UPDATE = "app.update"
    APP_PUBLISH = "app.publish"
    APP_UNPUBLISH = "app.unpublish"
    APP_DELETE = "app.delete"
    APP_TAKEDOWN = "app.takedown"
    APP_RESTORE = "app.restore"
    REPORT_CREATE = "report.create"
    REPORT_RESOLVE = "report.resolve"
    ADMIN_GRANT = "admin.grant"
    ADMIN_REVOKE = "admin.revoke"


@dataclass(frozen=True)
class Actor:
    """Who did it. ``id`` is ``None`` only for ``system`` (operator commands, FR-19)."""

    kind: ActorKind
    id: UUID | None = None
    handle: str | None = None

    def __post_init__(self) -> None:
        if (self.kind is ActorKind.SYSTEM) != (self.id is None):
            raise ValueError("system actors have no id; user and admin actors need one")


SYSTEM = Actor(kind=ActorKind.SYSTEM)


@dataclass(frozen=True)
class RequestContext:
    ip: str | None = None
    user_agent: str | None = None


def text_hash(value: str) -> str:
    """Stand-in for long free text such as descriptions (FR-13): ``sha256:<hex>``."""
    return "sha256:" + hashlib.sha256(value.encode()).hexdigest()


async def record(
    session: AsyncSession,
    *,
    actor: Actor,
    action: Action,
    target_type: str,
    target_id: str,
    changes: dict[str, Any] | None = None,
    context: RequestContext | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor.id,
        actor_kind=actor.kind,
        action=action.value,
        target_type=target_type,
        target_id=target_id,
        changes=changes or {},
        request_id=request_id_var.get(),
    )
    session.add(event)
    await session.flush()
    if context is not None or actor.handle is not None:
        context = context or RequestContext()
        session.add(
            AuditEventContext(
                event_id=event.id,
                ip=context.ip,
                user_agent=context.user_agent,
                actor_handle=actor.handle,
            )
        )
        await session.flush()
    return event
