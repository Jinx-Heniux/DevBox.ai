"""Response model for the signed-in user (SPEC.md §13.1, NFR-6)."""

from pydantic import BaseModel


class Me(BaseModel):
    """``GET /me``: who is signed in, their role, and the CSRF token for writes (SEC-3)."""

    handle: str
    display_name: str | None
    is_admin: bool
    csrf_token: str
