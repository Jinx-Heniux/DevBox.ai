"""Public catalog reads (FR-2 to FR-5, FR-14, SPEC.md §13.1).

``apps`` is an owned table, so every query on it lives here and not in a router (SEC-8). The
public list and the category counts only ever see published apps; the detail lookup takes the
viewer and decides visibility for non-published apps (FR-5).
"""

import re
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import ColumnElement, Select, func, literal, select
from sqlalchemy.dialects.postgresql import REGCONFIG
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import App, AppStatus, Category, User
from app.schemas.catalog import AppDetail, AppPage, AppSummary, CategoryRef, SortOrder
from app.schemas.catalog import Category as CategoryOut

DEFAULT_PAGE_SIZE = 24
MAX_PAGE_SIZE = 100
MAX_PAGE = 10_000
MAX_QUERY_TERMS = 10
MAX_TERM_LENGTH = 64
MAX_TAG_FILTERS = 10

# Letters and digits in any script. Everything else, including every tsquery operator
# (& | ! ( ) : * ' < >), is a separator, so user input never reaches the query syntax.
_TERM = re.compile(r"[^\W_]+")

# Text-search configurations, as typed literals so Postgres picks to_tsquery(regconfig, text).
_ENGLISH = literal("english", REGCONFIG)
_SIMPLE = literal("simple", REGCONFIG)


class Viewer(Protocol):
    """Who is asking. ``None`` means an anonymous visitor."""

    @property
    def id(self) -> UUID: ...

    @property
    def is_admin(self) -> bool: ...


@dataclass(frozen=True)
class AppQuery:
    q: str | None = None
    category: str | None = None
    tags: tuple[str, ...] = ()
    sort: SortOrder = "newest"
    page: int = 1
    page_size: int = DEFAULT_PAGE_SIZE


def search_terms(q: str | None) -> list[str]:
    """Split free text into at most ten lowercase search terms."""
    if not q:
        return []
    terms = [t[:MAX_TERM_LENGTH] for t in _TERM.findall(q.lower())]
    return list(dict.fromkeys(terms))[:MAX_QUERY_TERMS]


def prefix_match(terms: list[str]) -> ColumnElement[Any]:
    """A tsquery where every term must match as a word prefix, stemmed or not (FR-3).

    Each term is tried in both forms the search vector stores (migration 0003): stemmed
    (``english``: "teams" finds "team") and unstemmed (``simple``: "analyti" finds "analytics",
    which the stem ``analyt`` alone would miss). A stop word has no English form; the empty
    query that gives is dropped by ``||``, so the word still matches as a plain prefix. Terms
    are letters and digits only (``search_terms``) and are sent as bound parameters.
    """
    per_term = [
        func.to_tsquery(_ENGLISH, f"{t}:*").op("||")(func.to_tsquery(_SIMPLE, f"{t}:*"))
        for t in terms
    ]
    query = per_term[0]
    for part in per_term[1:]:
        query = query.op("&&")(part)
    return query


def normalise_tags(tags: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    cleaned = (t.strip().lower() for t in tags)
    return tuple(dict.fromkeys(t for t in cleaned if t))[:MAX_TAG_FILTERS]


def _summary(app: App, category: Category, provider_handle: str | None) -> AppSummary:
    return AppSummary(
        slug=app.slug,
        name=app.name,
        summary=app.summary,
        category=CategoryRef.model_validate(category),
        tags=list(app.tags),
        provider_handle=provider_handle,
        listing_kind=app.listing_kind,
        published_at=app.published_at,
    )


def _with_category_and_provider() -> Select[App, Category, str]:
    # provider handle is None for unowned listings (outer join).
    return (
        select(App, Category, User.handle)
        .join(Category, Category.id == App.category_id)
        .outerjoin(User, User.id == App.provider_id)
    )


async def list_categories(session: AsyncSession) -> list[CategoryOut]:
    """Every category in ``sort_order`` with its count of published apps (FR-14, FR-22)."""
    published = (
        select(App.category_id, func.count().label("n"))
        .where(App.status == AppStatus.PUBLISHED)
        .group_by(App.category_id)
        .subquery()
    )
    rows = await session.execute(
        select(Category, func.coalesce(published.c.n, 0))
        .outerjoin(published, published.c.category_id == Category.id)
        .order_by(Category.sort_order, Category.id)
    )
    return [CategoryOut(id=c.id, title=c.title, blurb=c.blurb, app_count=n) for c, n in rows.all()]


async def search_published_apps(session: AsyncSession, query: AppQuery) -> AppPage:
    """Published apps matching text, category and tags, all combined with AND (FR-2 to FR-4)."""
    page = min(max(query.page, 1), MAX_PAGE)
    page_size = min(max(query.page_size, 1), MAX_PAGE_SIZE)

    conditions = [App.status == AppStatus.PUBLISHED]
    terms = search_terms(query.q)
    if terms:
        conditions.append(App.search_vector.op("@@")(prefix_match(terms)))
    if query.category:
        conditions.append(App.category_id == query.category)
    tags = normalise_tags(query.tags)
    if tags:
        conditions.append(App.tags.contains(list(tags)))

    total = (await session.execute(select(func.count()).where(*conditions))).scalar_one()

    order = (
        (func.lower(App.name), App.slug)
        if query.sort == "name"
        else (App.published_at.desc(), App.id.desc())
    )
    rows = await session.execute(
        _with_category_and_provider()
        .where(*conditions)
        .order_by(*order)
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    items = [_summary(a, c, h) for a, c, h in rows.all()]
    return AppPage(items=items, total=total, page=page, page_size=page_size)


async def get_app(session: AsyncSession, slug: str, viewer: Viewer | None) -> AppDetail | None:
    """One app, or ``None`` when it does not exist **or** the viewer may not see it (FR-5).

    Published apps are public. Any other status is visible only to the app's provider and to
    admins; everyone else gets the same answer as for a missing slug, so existence never leaks
    (SPEC.md §13).
    """
    row = (
        await session.execute(_with_category_and_provider().where(App.slug == slug))
    ).one_or_none()
    if row is None:
        return None
    app, category, provider_handle = row
    if app.status != AppStatus.PUBLISHED and not _may_see_unpublished(app, viewer):
        return None
    return AppDetail(
        **_summary(app, category, provider_handle).model_dump(),
        description=app.description,
        license=app.license,
        repo_url=app.repo_url,
        homepage_url=app.homepage_url,
        status=app.status,
        takedown_reason=app.takedown_reason,
        updated_at=app.updated_at,
    )


def _may_see_unpublished(app: App, viewer: Viewer | None) -> bool:
    if viewer is None:
        return False
    return viewer.is_admin or (app.provider_id is not None and app.provider_id == viewer.id)
