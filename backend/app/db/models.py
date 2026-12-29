"""ORM models for the M0 tables (SPEC.md §12.1). Alembic reads Base.metadata from here.

Owned tables (``apps`` now; more in later steps) are only queried through ``app.services``,
never from route handlers (SEC-8, enforced by tests/test_scoping_rule.py).
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET, JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AppStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    UNPUBLISHED = "unpublished"
    TAKEN_DOWN = "taken_down"


class ListingKind(StrEnum):
    COMMUNITY = "community"
    MAINTAINER_VERIFIED = "maintainer_verified"


class OAuthPurpose(StrEnum):
    SIGN_IN = "sign_in"
    VERIFY = "verify"  # maintainer verification, M1 (FR-42)


class ActorKind(StrEnum):
    USER = "user"
    ADMIN = "admin"
    SYSTEM = "system"


def _in(column: str, values: type[StrEnum]) -> str:
    return f"{column} IN ({', '.join(repr(v.value) for v in values)})"


# Weighted full-text document for FR-3: name (A), tags and summary (B), description (C). Each
# field is stored twice: stemmed ('english', so "teams" finds "team") and unstemmed ('simple',
# so a partial word such as "analyti" still prefixes "analytics"; migration 0003).
# devbox_tags_text() is an IMMUTABLE wrapper (array_to_string is only STABLE); see migration 0002.
_SEARCH_FIELDS = (
    ("name", "A"),
    ("devbox_tags_text(tags)", "B"),
    ("summary", "B"),
    ("description", "C"),
)
SEARCH_VECTOR_SQL = " || ".join(
    f"setweight(to_tsvector('{config}'::regconfig, {field}), '{weight}')"
    for field, weight in _SEARCH_FIELDS
    for config in ("english", "simple")
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    # Null after account deletion (M1, FR-41).
    github_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    handle: Mapped[str] = mapped_column(Text)
    display_name: Mapped[str | None] = mapped_column(Text)
    # Stored, never rendered: avatars display as initials (FR-6, PRIV-4).
    avatar_url: Mapped[str | None] = mapped_column(Text)
    is_admin: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_sign_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Session(Base):
    """A signed-in browser (SEC-2). Owned by ``user_id``; only ``app.services`` queries it.

    The session id itself is never stored: only its SHA-256 hash, so a leaked table cannot be
    replayed as cookies.
    """

    __tablename__ = "sessions"
    __table_args__ = (
        Index("ix_sessions_user_id", "user_id"),
        Index("ix_sessions_expires_at", "expires_at"),
    )

    id_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    csrf_token: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ip: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)


class OAuthState(Base):
    """A sign-in in progress (SEC-4): single-use, expires after 10 minutes."""

    __tablename__ = "oauth_states"
    __table_args__ = (
        CheckConstraint(_in("purpose", OAuthPurpose), name="purpose"),
        Index("ix_oauth_states_expires_at", "expires_at"),
    )

    state_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    purpose: Mapped[OAuthPurpose] = mapped_column(Text)
    pkce_verifier: Mapped[str] = mapped_column(Text)
    redirect_to: Mapped[str] = mapped_column(Text)
    # The app being verified (M1, FR-42); null for sign-in.
    app_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("apps.id", ondelete="CASCADE")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    blurb: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer)


class App(Base):
    __tablename__ = "apps"
    __table_args__ = (
        CheckConstraint(_in("status", AppStatus), name="status"),
        CheckConstraint(_in("listing_kind", ListingKind), name="listing_kind"),
        # FR-9 shape; the reserved-word list lives in application code (step 8).
        CheckConstraint("slug ~ '^[a-z0-9](?:[a-z0-9]|-(?!-)){1,38}[a-z0-9]$'", name="slug_format"),
        CheckConstraint("status <> 'published' OR published_at IS NOT NULL", name="published_at"),
        CheckConstraint(
            "status <> 'taken_down' OR takedown_reason IS NOT NULL", name="takedown_reason"
        ),
        Index("ix_apps_search_vector", "search_vector", postgresql_using="gin"),
        Index("ix_apps_tags", "tags", postgresql_using="gin"),
        # Serves the default marketplace order (FR-4) and NFR-11.
        Index(
            "ix_apps_published_order",
            text("published_at DESC"),
            "id",
            postgresql_where=text("status = 'published'"),
        ),
        Index("ix_apps_provider_id", "provider_id"),
        Index("ix_apps_category_id", "category_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    slug: Mapped[str] = mapped_column(Text, unique=True)
    # Null = unowned listing (after account deletion, M1).
    provider_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT")
    )
    name: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, server_default=text("''"))
    category_id: Mapped[str] = mapped_column(Text, ForeignKey("categories.id"))
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    license: Mapped[str] = mapped_column(Text)
    repo_url: Mapped[str] = mapped_column(Text)
    homepage_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[AppStatus] = mapped_column(Text, server_default=text("'draft'"))
    takedown_reason: Mapped[str | None] = mapped_column(Text)
    # [AD] FR-8 / Q38: new listings are community listings.
    listing_kind: Mapped[ListingKind] = mapped_column(Text, server_default=text("'community'"))
    # Reserved for maintainer verification (M1, FR-42 to FR-46).
    repo_host: Mapped[str | None] = mapped_column(Text)
    repo_external_id: Mapped[str | None] = mapped_column(Text)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    search_vector: Mapped[Any] = mapped_column(
        TSVECTOR, Computed(SEARCH_VECTOR_SQL, persisted=True), deferred=True
    )


class AuditEvent(Base):
    """Append-only (SEC-10, PRIV-3): the application role may only INSERT and SELECT."""

    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint(_in("actor_kind", ActorKind), name="actor_kind"),
        CheckConstraint("actor_kind = 'system' OR actor_id IS NOT NULL", name="actor_id"),
        Index("ix_audit_events_target", "target_type", "target_id"),
        Index("ix_audit_events_actor_id", "actor_id"),
        Index("ix_audit_events_occurred_at", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # No foreign key: events outlive anonymised users and deleted drafts.
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    actor_kind: Mapped[ActorKind] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    target_type: Mapped[str] = mapped_column(Text)
    target_id: Mapped[str] = mapped_column(Text)
    changes: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    request_id: Mapped[str | None] = mapped_column(Text)


class AuditEventContext(Base):
    """Personal data about an event (PRIV-3). Deletable; purged after retention (M1)."""

    __tablename__ = "audit_event_context"

    event_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("audit_events.id", ondelete="CASCADE"), primary_key=True
    )
    ip: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    actor_handle: Mapped[str | None] = mapped_column(Text)


class RateLimitBucket(Base):
    """Fixed-window counters shared by every API process (SEC-5)."""

    __tablename__ = "rate_limit_buckets"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
