"""Response models for the public catalog (SPEC.md §13.1, NFR-6)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

AppStatusName = Literal["draft", "published", "unpublished", "taken_down"]
ListingKindName = Literal["community", "maintainer_verified"]
SortOrder = Literal["newest", "name"]


class Category(BaseModel):
    """FR-14: ``app_count`` counts published apps only."""

    id: str
    title: str
    blurb: str
    app_count: int


class CategoryRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str


class AppSummary(BaseModel):
    """A marketplace card (FR-2, FR-18)."""

    slug: str
    name: str
    summary: str
    category: CategoryRef
    tags: list[str]
    # Null for an unowned listing (M1, FR-41).
    provider_handle: str | None
    listing_kind: ListingKindName
    published_at: datetime | None


class AppDetail(AppSummary):
    """The app detail page (FR-5). Non-published apps are only returned to their provider and
    to admins, so ``status`` and ``takedown_reason`` reach no one else (FR-12)."""

    description: str
    license: str
    repo_url: str
    homepage_url: str | None
    status: AppStatusName
    takedown_reason: str | None
    updated_at: datetime


class AppPage(BaseModel):
    items: list[AppSummary]
    total: int
    page: int
    page_size: int
