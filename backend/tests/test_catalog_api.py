"""Public catalog API (SPEC.md §13.1): FR-2 to FR-5, FR-14, FR-18, FR-22."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AppStatus
from tests.factories import make_app, make_user

pytestmark = pytest.mark.anyio

QueryList = list[tuple[str, str | int | float | bool | None]]

SEED_IDS = [
    "dev-tools",
    "productivity",
    "ai-ml",
    "data",
    "content",
    "collaboration",
    "security",
    "ops",
]


async def _get(client: AsyncClient, url: str, **params: Any) -> Any:
    response = await client.get(url, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _q(pairs: list[tuple[str, str]]) -> QueryList:
    return list(pairs)


def _slugs(page: dict[str, Any]) -> list[str]:
    return [item["slug"] for item in page["items"]]


# --- Categories (FR-14, FR-22) ---------------------------------------------------------------


async def test_categories_are_seeded_in_sort_order(client: AsyncClient) -> None:
    body = await _get(client, "/api/v1/categories")
    assert [c["id"] for c in body] == SEED_IDS
    assert all(set(c) == {"id", "title", "blurb", "app_count"} for c in body)
    assert all(c["title"] and c["blurb"] for c in body)


async def test_app_count_counts_published_apps_only(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    provider = await make_user(db_session)
    await make_app(db_session, provider, category_id="data")
    await make_app(db_session, provider, category_id="data")
    for status in (AppStatus.DRAFT, AppStatus.UNPUBLISHED, AppStatus.TAKEN_DOWN):
        await make_app(db_session, provider, category_id="data", status=status)
    await make_app(db_session, provider, category_id="ops", status=AppStatus.DRAFT)

    counts = {c["id"]: c["app_count"] for c in await _get(client, "/api/v1/categories")}
    assert counts["data"] == 2
    assert counts["ops"] == 0
    assert counts["dev-tools"] == 0


# --- List: visibility and shape (FR-2, FR-18) ------------------------------------------------


async def test_list_contains_only_published_apps(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    provider = await make_user(db_session)
    published = await make_app(db_session, provider, slug="visible")
    for status in (AppStatus.DRAFT, AppStatus.UNPUBLISHED, AppStatus.TAKEN_DOWN):
        await make_app(db_session, provider, status=status)

    page = await _get(client, "/api/v1/apps")
    assert _slugs(page) == [published.slug]
    assert page["total"] == 1


async def test_list_item_shape(client: AsyncClient, db_session: AsyncSession) -> None:
    provider = await make_user(db_session, handle="octo")
    await make_app(
        db_session,
        provider,
        slug="gitea",
        name="Gitea",
        summary="Git hosting.",
        category_id="dev-tools",
        tags=["go", "sqlite"],
        description="secret-free long text",
    )
    item = (await _get(client, "/api/v1/apps"))["items"][0]
    assert item == {
        "slug": "gitea",
        "name": "Gitea",
        "summary": "Git hosting.",
        "category": {"id": "dev-tools", "title": "Developer tools"},
        "tags": ["go", "sqlite"],
        "provider_handle": "octo",
        "listing_kind": "community",
        "published_at": item["published_at"],
    }
    assert item["published_at"] is not None


async def test_unowned_listing_has_no_provider_handle(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await make_app(db_session, None, slug="orphan")
    assert (await _get(client, "/api/v1/apps"))["items"][0]["provider_handle"] is None


# --- Search (FR-3) ---------------------------------------------------------------------------


@pytest.fixture
async def searchable(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    await make_app(db_session, provider, slug="by-name", name="Wikimedia Tool")
    await make_app(db_session, provider, slug="by-summary", summary="A wiki for teams.")
    await make_app(
        db_session, provider, slug="by-description", description="Runs a **wiki** engine."
    )
    await make_app(db_session, provider, slug="by-tag", tags=["wiki"])
    await make_app(db_session, provider, slug="unrelated", name="Chat server", tags=["go"])
    await make_app(
        db_session, provider, slug="hidden-draft", name="Wiki draft", status=AppStatus.DRAFT
    )


@pytest.mark.usefixtures("searchable")
async def test_q_matches_name_summary_description_and_tags(client: AsyncClient) -> None:
    page = await _get(client, "/api/v1/apps", q="wiki")
    assert sorted(_slugs(page)) == ["by-description", "by-name", "by-summary", "by-tag"]
    assert page["total"] == 4


@pytest.mark.usefixtures("searchable")
async def test_q_matches_word_prefixes_and_ignores_case(client: AsyncClient) -> None:
    assert "by-name" in _slugs(await _get(client, "/api/v1/apps", q="WIKIM"))
    assert _slugs(await _get(client, "/api/v1/apps", q="cha")) == ["unrelated"]


@pytest.fixture
async def stemmed(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    await make_app(db_session, provider, slug="stats", name="Analytics", summary="Monitoring.")
    await make_app(db_session, provider, slug="themes", name="Theme gallery", summary="Looks.")
    await make_app(db_session, provider, slug="team-chat", name="Chat", summary="For teams.")


@pytest.mark.usefixtures("stemmed")
@pytest.mark.parametrize("q", ["analyti", "ANALYTIC", "analytics", "monitori", "monitoring"])
async def test_partial_words_past_the_stem_still_match(client: AsyncClient, q: str) -> None:
    # Review #035 R-1: the English stem of "Analytics" is "analyt", so "analyti" used to miss.
    assert _slugs(await _get(client, "/api/v1/apps", q=q)) == ["stats"]


@pytest.mark.usefixtures("stemmed")
async def test_stemming_still_applies(client: AsyncClient) -> None:
    assert _slugs(await _get(client, "/api/v1/apps", q="team")) == ["team-chat"]
    assert _slugs(await _get(client, "/api/v1/apps", q="teams")) == ["team-chat"]


@pytest.mark.usefixtures("stemmed")
async def test_a_stop_word_matches_as_a_word_prefix(client: AsyncClient) -> None:
    # Review #035 R-2: a query of only stop words used to match nothing.
    assert _slugs(await _get(client, "/api/v1/apps", q="the")) == ["themes"]
    assert _slugs(await _get(client, "/api/v1/apps", q="for teams")) == ["team-chat"]


@pytest.mark.usefixtures("searchable")
async def test_every_search_term_must_match(client: AsyncClient) -> None:
    assert _slugs(await _get(client, "/api/v1/apps", q="wiki teams")) == ["by-summary"]
    assert _slugs(await _get(client, "/api/v1/apps", q="wiki chat")) == []


@pytest.mark.usefixtures("searchable")
@pytest.mark.parametrize(
    "q", ["wiki & !chat", "wiki:*|", "'); drop table apps; --", "(wiki", "wiki <-> teams", "*"]
)
async def test_query_syntax_in_q_is_treated_as_plain_text(client: AsyncClient, q: str) -> None:
    response = await client.get("/api/v1/apps", params={"q": q})
    assert response.status_code == 200


@pytest.mark.usefixtures("searchable")
async def test_q_without_letters_or_digits_does_not_filter(client: AsyncClient) -> None:
    assert (await _get(client, "/api/v1/apps", q="&&& !!"))["total"] == 5


async def test_q_longer_than_200_characters_is_rejected(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/apps", params={"q": "a" * 201})).status_code == 422


# --- Filters (FR-3) --------------------------------------------------------------------------


@pytest.fixture
async def filterable(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    await make_app(
        db_session, provider, slug="go-pg-dev", category_id="dev-tools", tags=["go", "postgres"]
    )
    await make_app(db_session, provider, slug="go-dev", category_id="dev-tools", tags=["go"])
    await make_app(
        db_session, provider, slug="go-pg-data", category_id="data", tags=["go", "postgres"]
    )
    await make_app(db_session, provider, slug="py-data", category_id="data", tags=["python"])


@pytest.mark.usefixtures("filterable")
async def test_category_filter(client: AsyncClient) -> None:
    page = await _get(client, "/api/v1/apps", category="data")
    assert sorted(_slugs(page)) == ["go-pg-data", "py-data"]


@pytest.mark.usefixtures("filterable")
async def test_tag_filters_combine_with_and(client: AsyncClient) -> None:
    page = await client.get("/api/v1/apps", params=_q([("tag", "go"), ("tag", "postgres")]))
    assert sorted(_slugs(page.json())) == ["go-pg-data", "go-pg-dev"]


@pytest.mark.usefixtures("filterable")
async def test_tag_filter_is_case_insensitive(client: AsyncClient) -> None:
    assert sorted(_slugs(await _get(client, "/api/v1/apps", tag="PYTHON"))) == ["py-data"]


@pytest.mark.usefixtures("filterable")
async def test_category_and_tag_and_text_combine_with_and(client: AsyncClient) -> None:
    page = await client.get(
        "/api/v1/apps", params=_q([("category", "dev-tools"), ("tag", "postgres"), ("q", "app")])
    )
    assert _slugs(page.json()) == ["go-pg-dev"]


@pytest.mark.usefixtures("filterable")
async def test_unknown_category_returns_an_empty_page(client: AsyncClient) -> None:
    page = await _get(client, "/api/v1/apps", category="nope")
    assert page == {"items": [], "total": 0, "page": 1, "page_size": 24}


async def test_more_than_ten_tag_filters_is_rejected(client: AsyncClient) -> None:
    params: QueryList = [("tag", f"t{i}") for i in range(11)]
    assert (await client.get("/api/v1/apps", params=params)).status_code == 422


# --- Sort (FR-4) -----------------------------------------------------------------------------


@pytest.fixture
async def sortable(db_session: AsyncSession) -> None:
    provider = await make_user(db_session)
    await make_app(db_session, provider, slug="middle", name="beta", published_days_ago=5)
    await make_app(db_session, provider, slug="newest", name="Gamma", published_days_ago=1)
    await make_app(db_session, provider, slug="oldest", name="Alpha", published_days_ago=9)


@pytest.mark.usefixtures("sortable")
async def test_default_sort_is_most_recently_published(client: AsyncClient) -> None:
    assert _slugs(await _get(client, "/api/v1/apps")) == ["newest", "middle", "oldest"]


@pytest.mark.usefixtures("sortable")
async def test_sort_by_name_ignores_case(client: AsyncClient) -> None:
    assert _slugs(await _get(client, "/api/v1/apps", sort="name")) == [
        "oldest",
        "middle",
        "newest",
    ]


async def test_unknown_sort_is_rejected(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/apps", params={"sort": "rating"})).status_code == 422


# --- Pagination (FR-4) -----------------------------------------------------------------------


async def test_pagination_default_24_and_total(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    provider = await make_user(db_session)
    for days in range(30):
        await make_app(db_session, provider, slug=f"app-p{days:02d}", published_days_ago=days)

    first = await _get(client, "/api/v1/apps")
    assert (first["page"], first["page_size"], first["total"]) == (1, 24, 30)
    assert len(first["items"]) == 24

    second = await _get(client, "/api/v1/apps", page=2)
    assert len(second["items"]) == 6
    assert set(_slugs(first)).isdisjoint(_slugs(second))

    small = await _get(client, "/api/v1/apps", page=3, page_size=5)
    assert _slugs(small) == [f"app-p{d:02d}" for d in range(10, 15)]

    beyond = await _get(client, "/api/v1/apps", page=99)
    assert beyond["items"] == []
    assert beyond["total"] == 30


async def test_page_size_100_is_allowed(client: AsyncClient) -> None:
    assert (await _get(client, "/api/v1/apps", page_size=100))["page_size"] == 100


@pytest.mark.parametrize(
    "params",
    [{"page_size": 101}, {"page_size": 0}, {"page": 0}, {"page": -1}, {"page": 10_001}],
)
async def test_out_of_range_paging_is_rejected(client: AsyncClient, params: dict[str, int]) -> None:
    assert (await client.get("/api/v1/apps", params=params)).status_code == 422


# --- Detail (FR-5) ---------------------------------------------------------------------------


async def test_detail_of_a_published_app(client: AsyncClient, db_session: AsyncSession) -> None:
    provider = await make_user(db_session, handle="octo")
    await make_app(
        db_session,
        provider,
        slug="gitea",
        name="Gitea",
        description="# Hello",
        license="MIT",
        repo_url="https://example.org/gitea",
        homepage_url="https://gitea.example.org",
        tags=["go"],
    )
    body = await _get(client, "/api/v1/apps/gitea")
    assert body["name"] == "Gitea"
    assert body["description"] == "# Hello"
    assert body["license"] == "MIT"
    assert body["repo_url"] == "https://example.org/gitea"
    assert body["homepage_url"] == "https://gitea.example.org"
    assert body["provider_handle"] == "octo"
    assert body["listing_kind"] == "community"
    assert body["status"] == "published"
    assert body["takedown_reason"] is None
    assert body["category"] == {"id": "dev-tools", "title": "Developer tools"}
    assert body["updated_at"]


@pytest.mark.parametrize("status", [AppStatus.DRAFT, AppStatus.UNPUBLISHED, AppStatus.TAKEN_DOWN])
async def test_detail_of_a_non_published_app_is_404_to_anonymous_visitors(
    client: AsyncClient, db_session: AsyncSession, status: AppStatus
) -> None:
    provider = await make_user(db_session)
    app = await make_app(db_session, provider, status=status)
    response = await client.get(f"/api/v1/apps/{app.slug}")
    assert response.status_code == 404
    # Same answer as for a slug that does not exist: existence does not leak (SPEC.md §13).
    missing = await client.get("/api/v1/apps/does-not-exist")
    assert response.json() == missing.json() == {"detail": "App not found"}
