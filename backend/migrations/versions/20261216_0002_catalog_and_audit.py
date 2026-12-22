"""Catalog and audit tables, seed categories, application role (M0 step 4).

Tables: users, categories, apps, audit_events, audit_event_context, rate_limit_buckets
(SPEC.md §12.1).

Roles (SPEC.md §12.1; risk R7 in docs/changes/001-m0-catalog-and-accounts/PLAN.md).
Migrations run as the database owner. The API runs as
``devbox_app``, a NOLOGIN group role created here: the API's engine switches to it on every
connection (``app.db.session``), and in deployed environments the API's login role is only a
member of it. ``devbox_app`` gets the least it needs per table; on ``audit_events`` that is
INSERT and SELECT only, so the audit log is append-only for the application (SEC-10).
Roles are cluster-wide, so the role is created if missing and only dropped on downgrade when
no other database still uses it.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "devbox_app"

# Least privilege per table for the application role.
GRANTS = {
    "users": "SELECT, INSERT, UPDATE",
    "categories": "SELECT",
    "apps": "SELECT, INSERT, UPDATE, DELETE",
    "audit_events": "SELECT, INSERT",
    "audit_event_context": "SELECT, INSERT, DELETE",
    "rate_limit_buckets": "SELECT, INSERT, UPDATE, DELETE",
}

# Initial categories, as listed in SPEC.md §1.3 (revisable; changes are new
# migrations so history stays reproducible).
CATEGORIES = [
    ("dev-tools", "Developer tools", "Code hosting, CI, editors and tools for building software."),
    ("productivity", "Productivity", "Notes, tasks, calendars and tools for everyday work."),
    ("ai-ml", "AI and machine learning", "Model serving, chat interfaces and ML tooling."),
    ("data", "Data and analytics", "Databases, dashboards, BI and web analytics."),
    ("content", "Content and media", "Websites, blogs, wikis, photos and media servers."),
    (
        "collaboration",
        "Communication and collaboration",
        "Chat, video calls, forums and shared documents.",
    ),
    ("security", "Security and identity", "Sign-in, password managers and security tools."),
    ("ops", "Monitoring and operations", "Uptime checks, metrics, logs and infrastructure tools."),
]

SEARCH_VECTOR_SQL = (
    "setweight(to_tsvector('english'::regconfig, name), 'A') || "
    "setweight(to_tsvector('english'::regconfig, devbox_tags_text(tags)), 'B') || "
    "setweight(to_tsvector('english'::regconfig, summary), 'B') || "
    "setweight(to_tsvector('english'::regconfig, description), 'C')"
)


def upgrade() -> None:
    # array_to_string() is STABLE, so it cannot appear in a generated column. Joining text
    # values with a space does not depend on any setting, so this wrapper is truly IMMUTABLE.
    op.execute(
        """
        CREATE FUNCTION devbox_tags_text(tags text[]) RETURNS text
        LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
        RETURN array_to_string(tags, ' ')
        """
    )

    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("github_id", sa.BigInteger(), nullable=True),
        sa.Column("handle", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=True),
        sa.Column("avatar_url", sa.Text(), nullable=True),
        sa.Column("is_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("last_sign_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("github_id", name=op.f("uq_users_github_id")),
    )

    categories = op.create_table(
        "categories",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("blurb", sa.Text(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categories")),
    )

    op.create_table(
        "apps",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("provider_id", sa.UUID(), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("category_id", sa.Text(), nullable=False),
        sa.Column(
            "tags",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column("license", sa.Text(), nullable=False),
        sa.Column("repo_url", sa.Text(), nullable=False),
        sa.Column("homepage_url", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), server_default=sa.text("'draft'"), nullable=False),
        sa.Column("takedown_reason", sa.Text(), nullable=True),
        sa.Column(
            "listing_kind", sa.Text(), server_default=sa.text("'community'"), nullable=False
        ),
        sa.Column("repo_host", sa.Text(), nullable=True),
        sa.Column("repo_external_id", sa.Text(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed(SEARCH_VECTOR_SQL, persisted=True),
            nullable=True,
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'unpublished', 'taken_down')",
            name=op.f("ck_apps_status"),
        ),
        sa.CheckConstraint(
            "listing_kind IN ('community', 'maintainer_verified')",
            name=op.f("ck_apps_listing_kind"),
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9](?:[a-z0-9]|-(?!-)){1,38}[a-z0-9]$'",
            name=op.f("ck_apps_slug_format"),
        ),
        sa.CheckConstraint(
            "status <> 'published' OR published_at IS NOT NULL",
            name=op.f("ck_apps_published_at"),
        ),
        sa.CheckConstraint(
            "status <> 'taken_down' OR takedown_reason IS NOT NULL",
            name=op.f("ck_apps_takedown_reason"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["categories.id"], name=op.f("fk_apps_category_id_categories")
        ),
        sa.ForeignKeyConstraint(
            ["provider_id"],
            ["users.id"],
            name=op.f("fk_apps_provider_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_apps")),
        sa.UniqueConstraint("slug", name=op.f("uq_apps_slug")),
    )
    op.create_index("ix_apps_search_vector", "apps", ["search_vector"], postgresql_using="gin")
    op.create_index("ix_apps_tags", "apps", ["tags"], postgresql_using="gin")
    op.create_index(
        "ix_apps_published_order",
        "apps",
        [sa.text("published_at DESC"), "id"],
        postgresql_where=sa.text("status = 'published'"),
    )
    op.create_index("ix_apps_provider_id", "apps", ["provider_id"])
    op.create_index("ix_apps_category_id", "apps", ["category_id"])

    op.create_table(
        "audit_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column(
            "occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("actor_id", sa.UUID(), nullable=True),
        sa.Column("actor_kind", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target_type", sa.Text(), nullable=False),
        sa.Column("target_id", sa.Text(), nullable=False),
        sa.Column(
            "changes",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("request_id", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "actor_kind IN ('user', 'admin', 'system')", name=op.f("ck_audit_events_actor_kind")
        ),
        sa.CheckConstraint(
            "actor_kind = 'system' OR actor_id IS NOT NULL", name=op.f("ck_audit_events_actor_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_events")),
    )
    op.create_index("ix_audit_events_target", "audit_events", ["target_type", "target_id"])
    op.create_index("ix_audit_events_actor_id", "audit_events", ["actor_id"])
    op.create_index("ix_audit_events_occurred_at", "audit_events", ["occurred_at"])

    op.create_table(
        "audit_event_context",
        sa.Column("event_id", sa.BigInteger(), nullable=False),
        sa.Column("ip", postgresql.INET(), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("actor_handle", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["audit_events.id"],
            name=op.f("fk_audit_event_context_event_id_audit_events"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("event_id", name=op.f("pk_audit_event_context")),
    )

    op.create_table(
        "rate_limit_buckets",
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.PrimaryKeyConstraint("key", "window_start", name=op.f("pk_rate_limit_buckets")),
    )

    op.bulk_insert(
        categories,
        [
            {"id": cid, "title": title, "blurb": blurb, "sort_order": (i + 1) * 10}
            for i, (cid, title, blurb) in enumerate(CATEGORIES)
        ],
    )

    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
                CREATE ROLE {APP_ROLE} NOLOGIN;
            END IF;
        END
        $$
        """
    )
    # The migrating (owner) role must be a member to SET ROLE to it in dev and tests. On a
    # managed database the operator does this once; here it is harmless if already granted.
    op.execute(f"GRANT {APP_ROLE} TO CURRENT_USER")
    op.execute(f"GRANT USAGE ON SCHEMA public TO {APP_ROLE}")
    op.execute(f"GRANT EXECUTE ON FUNCTION devbox_tags_text(text[]) TO {APP_ROLE}")
    for table, privileges in GRANTS.items():
        op.execute(f"GRANT {privileges} ON {table} TO {APP_ROLE}")


def downgrade() -> None:
    for table in GRANTS:
        op.execute(f"REVOKE ALL ON {table} FROM {APP_ROLE}")
    op.execute(f"REVOKE ALL ON FUNCTION devbox_tags_text(text[]) FROM {APP_ROLE}")
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {APP_ROLE}")

    op.drop_table("rate_limit_buckets")
    op.drop_table("audit_event_context")
    op.drop_index("ix_audit_events_occurred_at", table_name="audit_events")
    op.drop_index("ix_audit_events_actor_id", table_name="audit_events")
    op.drop_index("ix_audit_events_target", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_apps_category_id", table_name="apps")
    op.drop_index("ix_apps_provider_id", table_name="apps")
    op.drop_index("ix_apps_published_order", table_name="apps")
    op.drop_index("ix_apps_tags", table_name="apps")
    op.drop_index("ix_apps_search_vector", table_name="apps")
    op.drop_table("apps")
    op.drop_table("categories")
    op.drop_table("users")
    op.execute("DROP FUNCTION devbox_tags_text(text[])")

    # Another database on the same server (e.g. the test database) may still use the role.
    op.execute(
        f"""
        DO $$
        BEGIN
            DROP ROLE IF EXISTS {APP_ROLE};
        EXCEPTION WHEN dependent_objects_still_exist THEN
            RAISE NOTICE 'role {APP_ROLE} kept: still used by another database';
        END
        $$
        """
    )
