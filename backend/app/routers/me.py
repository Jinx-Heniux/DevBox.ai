"""The signed-in user (SPEC.md §13.1). ``GET /me/apps`` arrives with provider flows (step 8)."""

from fastapi import APIRouter

from app.auth.dependencies import Viewer
from app.schemas.auth import Me

router = APIRouter(tags=["me"])


@router.get("/me", responses={401: {"description": "Not signed in"}})
async def get_me(viewer: Viewer) -> Me:
    """Who is signed in, whether they are an admin, and their CSRF token (SEC-3)."""
    return Me(
        handle=viewer.handle,
        display_name=viewer.display_name,
        is_admin=viewer.is_admin,
        csrf_token=viewer.csrf_token,
    )
