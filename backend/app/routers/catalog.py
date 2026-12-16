"""Public catalog endpoints (SPEC.md §13.1): categories, app list, app detail.

Route handlers only parse input and call ``app.services.catalog``; they never query owned
tables themselves (SEC-8).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.schemas.catalog import AppDetail, AppPage, Category, SortOrder
from app.services import catalog

router = APIRouter(tags=["catalog"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.get("/categories")
async def list_categories(session: Session) -> list[Category]:
    """Every category with its number of published apps (FR-14, FR-22)."""
    return await catalog.list_categories(session)


@router.get("/apps")
async def list_apps(
    session: Session,
    q: Annotated[str | None, Query(max_length=200, description="Free-text search")] = None,
    category: Annotated[str | None, Query(max_length=64)] = None,
    tag: Annotated[
        list[str],
        Query(
            max_length=catalog.MAX_TAG_FILTERS,
            description="Tech tag; repeat for several (all must match)",
        ),
    ] = [],  # noqa: B006  # FastAPI copies query defaults per request
    sort: SortOrder = "newest",
    page: Annotated[int, Query(ge=1, le=catalog.MAX_PAGE)] = 1,
    page_size: Annotated[int, Query(ge=1, le=catalog.MAX_PAGE_SIZE)] = catalog.DEFAULT_PAGE_SIZE,
) -> AppPage:
    """Published apps; search, filters and sort combine with AND (FR-2 to FR-4)."""
    query = catalog.AppQuery(
        q=q, category=category, tags=tuple(tag), sort=sort, page=page, page_size=page_size
    )
    return await catalog.search_published_apps(session, query)


@router.get("/apps/{slug}", responses={404: {"description": "No such app, or not visible"}})
async def get_app(session: Session, slug: str) -> AppDetail:
    """One app (FR-5). Non-published apps are 404 to everyone but their provider and admins.

    Sign-in arrives in M0 step 7; until then every caller is anonymous.
    """
    app = await catalog.get_app(session, slug, viewer=None)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    return app
