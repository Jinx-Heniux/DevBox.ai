"""Schema rules and application-role grants (SPEC.md §12.1, SEC-10, FR-9).

Risk R7 in docs/changes/001-m0-catalog-and-accounts/PLAN.md.
"""

from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import SYSTEM, Action, record
from app.db.models import AppStatus
from tests.factories import make_app, make_user

pytestmark = pytest.mark.anyio


async def _fails_with(
    session: AsyncSession, sql: str, sqlstate: str, params: dict[str, Any] | None = None
) -> None:
    """Runs ``sql`` in a savepoint and asserts it fails with the given SQLSTATE."""
    savepoint = await session.begin_nested()
    with pytest.raises(DBAPIError) as raised:
        await session.execute(text(sql), params or {})
    await savepoint.rollback()
    assert getattr(raised.value.orig, "sqlstate", None) == sqlstate, raised.value


INSUFFICIENT_PRIVILEGE = "42501"
CHECK_VIOLATION = "23514"


async def test_application_runs_as_the_application_role(db_session: AsyncSession) -> None:
    role = (await db_session.execute(text("select current_user"))).scalar_one()
    assert role == "devbox_app"


async def test_application_role_cannot_update_or_delete_audit_events(
    db_session: AsyncSession,
) -> None:
    event = await record(
        db_session, actor=SYSTEM, action=Action.ADMIN_GRANT, target_type="user", target_id="x"
    )
    await _fails_with(
        db_session,
        "UPDATE audit_events SET action = 'tampered' WHERE id = :id",
        INSUFFICIENT_PRIVILEGE,
        {"id": event.id},
    )
    await _fails_with(
        db_session,
        "DELETE FROM audit_events WHERE id = :id",
        INSUFFICIENT_PRIVILEGE,
        {"id": event.id},
    )
    await _fails_with(db_session, "TRUNCATE audit_events", INSUFFICIENT_PRIVILEGE)
    count = await db_session.execute(
        text("SELECT count(*) FROM audit_events WHERE id = :id"), {"id": event.id}
    )
    assert count.scalar_one() == 1


async def test_owner_role_is_not_restricted(owner_session: AsyncSession) -> None:
    """Control for the test above: the refusal comes from the grants, not from the SQL."""
    await owner_session.execute(text("UPDATE audit_events SET action = action WHERE false"))


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO categories (id, title, blurb, sort_order) VALUES ('x', 'X', 'x', 1)",
        "UPDATE categories SET title = 'x'",
        "DELETE FROM users",
        "CREATE TABLE intruder (id int)",
        "ALTER TABLE apps ADD COLUMN x int",
        # oauth_states rows are inserted and consumed, never edited (migration 0004).
        "UPDATE oauth_states SET redirect_to = '/'",
        "TRUNCATE sessions",
    ],
)
async def test_application_role_least_privilege(db_session: AsyncSession, sql: str) -> None:
    await _fails_with(db_session, sql, INSUFFICIENT_PRIVILEGE)


async def test_application_role_can_purge_audit_context(db_session: AsyncSession) -> None:
    await db_session.execute(text("DELETE FROM audit_event_context WHERE false"))


@pytest.mark.parametrize(
    "slug",
    ["ab", "a" * 41, "-abc", "abc-", "ab--cd", "Abc", "ab_c", "ab c", "ab.c", "äbc"],
)
async def test_slug_format_is_enforced_by_the_database(db_session: AsyncSession, slug: str) -> None:
    provider = await make_user(db_session)
    savepoint = await db_session.begin_nested()
    with pytest.raises(IntegrityError, match="ck_apps_slug_format"):
        await make_app(db_session, provider, slug=slug)
    await savepoint.rollback()


@pytest.mark.parametrize("slug", ["abc", "a" * 40, "a-b-c", "0day", "my-app-2"])
async def test_valid_slugs_are_accepted(db_session: AsyncSession, slug: str) -> None:
    provider = await make_user(db_session)
    assert (await make_app(db_session, provider, slug=slug)).slug == slug


async def test_slugs_are_unique(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    await make_app(db_session, provider, slug="same")
    savepoint = await db_session.begin_nested()
    with pytest.raises(IntegrityError, match="uq_apps_slug"):
        await make_app(db_session, provider, slug="same")
    await savepoint.rollback()


async def test_status_values_are_enforced(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    app = await make_app(db_session, provider)
    await _fails_with(
        db_session,
        "UPDATE apps SET status = 'deleted' WHERE id = :id",
        CHECK_VIOLATION,
        {"id": app.id},
    )


async def test_taken_down_needs_a_reason_and_published_needs_a_date(
    db_session: AsyncSession,
) -> None:
    provider = await make_user(db_session)
    app = await make_app(db_session, provider, status=AppStatus.DRAFT)
    await _fails_with(
        db_session,
        "UPDATE apps SET status = 'published' WHERE id = :id",
        CHECK_VIOLATION,
        {"id": app.id},
    )
    await _fails_with(
        db_session,
        "UPDATE apps SET status = 'taken_down', published_at = now() WHERE id = :id",
        CHECK_VIOLATION,
        {"id": app.id},
    )


async def test_new_apps_default_to_draft_community_listings(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    row = (
        await db_session.execute(
            text(
                "INSERT INTO apps (slug, provider_id, name, summary, category_id, license,"
                " repo_url) VALUES ('fresh', :p, 'Fresh', 'x', 'data', 'MIT', 'https://e.org')"
                " RETURNING status, listing_kind, tags, description"
            ),
            {"p": provider.id},
        )
    ).one()
    assert tuple(row) == ("draft", "community", [], "")


async def test_search_vector_follows_edits(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    app = await make_app(db_session, provider, name="Plain", tags=["rust"])

    async def matches(word: str) -> bool:
        sql = text("SELECT search_vector @@ to_tsquery('english', :q) FROM apps WHERE id = :id")
        return bool((await db_session.execute(sql, {"q": word, "id": app.id})).scalar_one())

    assert await matches("rust")
    assert not await matches("kanban")
    await db_session.execute(
        text("UPDATE apps SET description = 'A kanban board' WHERE id = :id"), {"id": app.id}
    )
    assert await matches("kanban")


async def test_category_must_exist(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    savepoint = await db_session.begin_nested()
    with pytest.raises(IntegrityError, match="fk_apps_category_id_categories"):
        await make_app(db_session, provider, category_id="no-such-category")
    await savepoint.rollback()
