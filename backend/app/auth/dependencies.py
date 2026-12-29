"""FastAPI dependencies: who is asking, and may they write (SEC-2, SEC-3, SEC-5).

Every state-changing route depends on ``require_writer``; ``tests/test_write_routes.py`` fails
if one does not. Route guards in the SPA are convenience only: these checks are the control.
"""

import hmac
import ipaddress
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import RequestContext
from app.auth.cookies import clear_session_cookie, session_cookie_name
from app.config import Settings
from app.db.session import get_session
from app.github import GitHubClient
from app.services import accounts, rate_limits
from app.services.accounts import SignedIn

MAX_USER_AGENT_LENGTH = 512
CSRF_HEADER = "X-CSRF-Token"

DbSession = Annotated[AsyncSession, Depends(get_session)]


def utcnow() -> datetime:
    return datetime.now(UTC)


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_github(request: Request) -> GitHubClient:
    github: GitHubClient = request.app.state.github
    return github


def client_ip(request: Request) -> str | None:
    """The peer address, if it is an IP address. Proxy headers are not trusted (yet)."""
    host = request.client.host if request.client else None
    if host is None:
        return None
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return None


def request_context(request: Request) -> RequestContext:
    user_agent = request.headers.get("user-agent")
    return RequestContext(
        ip=client_ip(request),
        user_agent=user_agent[:MAX_USER_AGENT_LENGTH] if user_agent else None,
    )


async def optional_viewer(
    request: Request,
    response: Response,
    session: DbSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> SignedIn | None:
    """The signed-in user, or ``None``. A stale cookie is cleared."""
    session_id = request.cookies.get(session_cookie_name(settings))
    if not session_id:
        return None
    viewer = await accounts.find_signed_in(session, session_id, utcnow())
    await session.commit()  # keeps a refreshed last_seen_at or a deleted expired session
    if viewer is None:
        clear_session_cookie(response, settings)
        request.state.stale_session_cookie = True
    return viewer


OptionalViewer = Annotated[SignedIn | None, Depends(optional_viewer)]


async def require_viewer(
    request: Request,
    viewer: OptionalViewer,
    settings: Annotated[Settings, Depends(get_settings)],
) -> SignedIn:
    if viewer is not None:
        return viewer
    headers = None
    if getattr(request.state, "stale_session_cookie", False):
        # An exception response drops the headers set on ``response``; clear the cookie here.
        cleared = Response()
        clear_session_cookie(cleared, settings)
        headers = {"set-cookie": cleared.headers["set-cookie"]}
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Not signed in", headers=headers)


Viewer = Annotated[SignedIn, Depends(require_viewer)]


async def require_writer(
    request: Request,
    viewer: Viewer,
    session: DbSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> SignedIn:
    """SEC-3 then SEC-5: same-origin request with the session's CSRF token, within 60/min.

    CSRF is checked first, so a forged request cannot use up the user's write budget.
    """
    if request.headers.get("origin") != settings.portal_origin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Cross-origin request refused")
    sent = request.headers.get(CSRF_HEADER, "")
    if not hmac.compare_digest(sent.encode(), viewer.csrf_token.encode()):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Missing or invalid CSRF token")
    allowed = await rate_limits.hit(session, rate_limits.WRITES, f"user:{viewer.id}", utcnow())
    await session.commit()
    if not allowed:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many requests")
    return viewer


Writer = Annotated[SignedIn, Depends(require_writer)]


def limit_per_ip(
    limit: rate_limits.Limit,
) -> Callable[[Request, AsyncSession], Awaitable[None]]:
    """A dependency that counts the request against ``limit`` for the caller's IP (SEC-5)."""

    async def dependency(request: Request, session: DbSession) -> None:
        subject = rate_limits.ip_subject(client_ip(request))
        allowed = await rate_limits.hit(session, limit, subject, utcnow())
        await session.commit()
        if not allowed:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many requests")

    return dependency
