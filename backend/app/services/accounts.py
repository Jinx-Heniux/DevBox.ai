"""Users and their sessions: sign-in, session lookup, sign-out (FR-6, FR-7, SEC-2, SEC-10).

``sessions`` is owned by its user and only queried here (SEC-8). The session id is a 256-bit
secret that lives only in the browser's cookie; the table keeps its SHA-256 hash. Sign-in and
sign-out write their audit event in the same transaction as the session change. Callers commit.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app import audit
from app.audit import Action, Actor, RequestContext
from app.auth.tokens import new_secret, sha256_hex
from app.db.models import ActorKind, Session, User
from app.github import GitHubProfile

IDLE_TIMEOUT = timedelta(hours=24)
ABSOLUTE_LIFETIME = timedelta(days=14)
# last_seen_at is refreshed at most this often, so reads do not each write a row.
TOUCH_INTERVAL = timedelta(minutes=5)


@dataclass(frozen=True)
class SignedIn:
    """The user behind a valid session (the ``viewer`` services take)."""

    id: UUID
    handle: str
    display_name: str | None
    is_admin: bool
    csrf_token: str
    session_hash: str

    @property
    def actor(self) -> Actor:
        return Actor(kind=ActorKind.USER, id=self.id, handle=self.handle)


@dataclass(frozen=True)
class NewSession:
    """The secret for the cookie. Exists only in this response; never stored."""

    session_id: str
    user_id: UUID


async def sign_in(
    session: AsyncSession,
    profile: GitHubProfile,
    context: RequestContext,
    now: datetime,
    replaced_session_id: str | None = None,
) -> NewSession:
    """Create or refresh the user from ``profile`` and start a fresh session.

    Any session the browser already had is ended, so a session id is never reused across a
    sign-in (rotation, SEC-2).
    """
    user = await _upsert_user(session, profile, now)
    if replaced_session_id:
        await session.execute(
            delete(Session).where(Session.id_hash == sha256_hex(replaced_session_id))
        )
    session_id = new_secret()
    session.add(
        Session(
            id_hash=sha256_hex(session_id),
            user_id=user.id,
            csrf_token=new_secret(),
            created_at=now,
            last_seen_at=now,
            expires_at=now + ABSOLUTE_LIFETIME,
            ip=context.ip,
            user_agent=context.user_agent,
        )
    )
    await audit.record(
        session,
        actor=Actor(kind=ActorKind.USER, id=user.id, handle=user.handle),
        action=Action.USER_SIGN_IN,
        target_type="user",
        target_id=str(user.id),
        context=context,
    )
    return NewSession(session_id=session_id, user_id=user.id)


async def _upsert_user(session: AsyncSession, profile: GitHubProfile, now: datetime) -> User:
    """FR-6: first sign-in creates the user; later ones refresh handle and display name.

    One atomic upsert, so two first sign-ins racing in two tabs both succeed.
    """
    fields = {
        "handle": profile.login,
        "display_name": profile.name,
        "avatar_url": profile.avatar_url,
        "last_sign_in_at": now,
    }
    statement = (
        insert(User)
        .values(github_id=profile.id, **fields)
        .on_conflict_do_update(index_elements=[User.github_id], set_=fields)
        .returning(User)
    )
    user: User = (
        await session.execute(statement, execution_options={"populate_existing": True})
    ).scalar_one()
    return user


async def find_signed_in(session: AsyncSession, session_id: str, now: datetime) -> SignedIn | None:
    """The user behind ``session_id``, or ``None`` if it is unknown or expired.

    An expired session is deleted on the spot (idle 24 h, absolute 14 days, SEC-2).
    """
    id_hash = sha256_hex(session_id)
    row = (
        await session.execute(
            select(Session, User)
            .join(User, User.id == Session.user_id)
            .where(Session.id_hash == id_hash)
        )
    ).one_or_none()
    if row is None:
        return None
    stored, user = row
    if stored.expires_at <= now or stored.last_seen_at <= now - IDLE_TIMEOUT:
        await session.execute(delete(Session).where(Session.id_hash == id_hash))
        return None
    if stored.last_seen_at <= now - TOUCH_INTERVAL:
        await session.execute(
            update(Session).where(Session.id_hash == id_hash).values(last_seen_at=now)
        )
    return SignedIn(
        id=user.id,
        handle=user.handle,
        display_name=user.display_name,
        is_admin=user.is_admin,
        csrf_token=stored.csrf_token,
        session_hash=id_hash,
    )


async def sign_out(session: AsyncSession, viewer: SignedIn, context: RequestContext) -> None:
    """FR-7: end the viewer's own session, and only that one."""
    await session.execute(
        delete(Session).where(Session.id_hash == viewer.session_hash, Session.user_id == viewer.id)
    )
    await audit.record(
        session,
        actor=viewer.actor,
        action=Action.USER_SIGN_OUT,
        target_type="user",
        target_id=str(viewer.id),
        context=context,
    )
