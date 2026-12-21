"""Catalog service: detail visibility by viewer (FR-5, SEC-9) and search input handling (FR-3).

Sign-in arrives in step 7, so the provider and admin cases are tested here on the service; the
API tests for them follow with sessions.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AppStatus
from app.services import catalog
from tests.factories import make_app, make_user

NON_PUBLISHED = [AppStatus.DRAFT, AppStatus.UNPUBLISHED, AppStatus.TAKEN_DOWN]


@pytest.mark.anyio
@pytest.mark.parametrize("status", NON_PUBLISHED)
async def test_non_published_app_is_visible_to_its_provider_and_admins_only(
    db_session: AsyncSession, status: AppStatus
) -> None:
    provider = await make_user(db_session)
    other = await make_user(db_session)
    admin = await make_user(db_session, is_admin=True)
    app = await make_app(db_session, provider, status=status)

    own = await catalog.get_app(db_session, app.slug, provider)
    assert own is not None
    assert own.status == status.value
    assert await catalog.get_app(db_session, app.slug, admin) is not None
    # Cross-tenant: another user gets the same answer as for a missing app.
    assert await catalog.get_app(db_session, app.slug, other) is None
    assert await catalog.get_app(db_session, app.slug, None) is None


@pytest.mark.anyio
async def test_provider_sees_the_takedown_reason(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    app = await make_app(db_session, provider, status=AppStatus.TAKEN_DOWN)
    detail = await catalog.get_app(db_session, app.slug, provider)
    assert detail is not None
    assert detail.takedown_reason == "Reason for this test."


@pytest.mark.anyio
async def test_unowned_non_published_app_is_visible_to_admins_only(
    db_session: AsyncSession,
) -> None:
    user = await make_user(db_session)
    admin = await make_user(db_session, is_admin=True)
    app = await make_app(db_session, None, status=AppStatus.UNPUBLISHED)
    assert await catalog.get_app(db_session, app.slug, user) is None
    assert await catalog.get_app(db_session, app.slug, admin) is not None


@pytest.mark.anyio
async def test_missing_slug_is_none(db_session: AsyncSession) -> None:
    admin = await make_user(db_session, is_admin=True)
    assert await catalog.get_app(db_session, "no-such-app", admin) is None


@pytest.mark.anyio
async def test_service_clamps_paging(db_session: AsyncSession) -> None:
    page = await catalog.search_published_apps(db_session, catalog.AppQuery(page=0, page_size=1000))
    assert (page.page, page.page_size) == (1, catalog.MAX_PAGE_SIZE)


# --- Unit: search input ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("q", "terms"),
    [
        (None, []),
        ("", []),
        ("Wiki", ["wiki"]),
        ("wiki & !chat | (git)", ["wiki", "chat", "git"]),
        ("a:* b'c", ["a", "b", "c"]),
        ("snake_case-name", ["snake", "case", "name"]),
        ("wiki wiki WIKI", ["wiki"]),
        ("Ünïcode 日本", ["ünïcode", "日本"]),
        ("!!! ***", []),
    ],
)
def test_search_terms(q: str | None, terms: list[str]) -> None:
    assert catalog.search_terms(q) == terms


def test_search_terms_are_limited_in_number_and_length() -> None:
    terms = catalog.search_terms(" ".join(f"w{i}" for i in range(20)) + " " + "x" * 500)
    assert len(terms) == catalog.MAX_QUERY_TERMS
    assert catalog.search_terms("y" * 500) == ["y" * catalog.MAX_TERM_LENGTH]


def test_prefix_match_binds_every_term_in_both_configurations() -> None:
    compiled = catalog.prefix_match(["wiki", "git"]).compile()
    # User text only ever travels as bound parameters, never inside the SQL string.
    assert "wiki" not in str(compiled)
    assert "git" not in str(compiled)
    assert sorted(v for v in compiled.params.values() if v.endswith(":*")) == [
        "git:*",
        "git:*",
        "wiki:*",
        "wiki:*",
    ]
    assert {"english", "simple"} <= set(compiled.params.values())


def test_normalise_tags() -> None:
    assert catalog.normalise_tags([" Go ", "go", "", "Postgres"]) == ("go", "postgres")
    assert len(catalog.normalise_tags([f"t{i}" for i in range(20)])) == catalog.MAX_TAG_FILTERS
