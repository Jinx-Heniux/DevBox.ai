"""GitHub sign-in and sign-out (FR-6, FR-7, SEC-1, SEC-4, SEC-5, SPEC.md §13.1).

The browser leaves for GitHub from ``/auth/github/login`` and comes back to
``/auth/github/callback``. The state travels in the URL and in a binding cookie; the callback
needs both to match (D-20). A sign-in that does not complete sends the browser back where it
started with ``sign_in=failed``, so the portal can say so (D-19).
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse

from app.auth.cookies import (
    binding_cookie_name,
    clear_binding_cookie,
    clear_session_cookie,
    is_bound_to_this_browser,
    session_cookie_name,
    set_binding_cookie,
    set_session_cookie,
)
from app.auth.dependencies import (
    DbSession,
    Writer,
    get_github,
    get_settings,
    limit_per_ip,
    request_context,
    utcnow,
)
from app.auth.tokens import failed_redirect, safe_redirect
from app.config import Settings
from app.github import GitHubClient, GitHubError
from app.services import accounts, oauth_states, rate_limits

log = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

GitHub = Annotated[GitHubClient, Depends(get_github)]
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.get(
    "/github/login",
    status_code=status.HTTP_302_FOUND,
    response_class=RedirectResponse,
    dependencies=[Depends(limit_per_ip(rate_limits.SIGN_IN_START))],
    responses={503: {"description": "GitHub sign-in is not configured"}},
)
async def github_login(
    session: DbSession,
    github: GitHub,
    settings: AppSettings,
    next: Annotated[str | None, Query(max_length=2048)] = None,
) -> RedirectResponse:
    """Send the browser to GitHub, asking for no scopes, with a fresh state and PKCE (SEC-4)."""
    if not github.is_configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "GitHub sign-in is not configured")
    started = await oauth_states.start_sign_in(session, safe_redirect(next), utcnow())
    await session.commit()
    response = RedirectResponse(
        github.authorize_url(started.state, started.code_challenge), status.HTTP_302_FOUND
    )
    set_binding_cookie(response, settings, started.state)
    return response


@router.get(
    "/github/callback",
    status_code=status.HTTP_302_FOUND,
    response_class=RedirectResponse,
    dependencies=[Depends(limit_per_ip(rate_limits.SIGN_IN_CALLBACK))],
)
async def github_callback(
    request: Request,
    session: DbSession,
    github: GitHub,
    settings: AppSettings,
    code: Annotated[str | None, Query(max_length=512)] = None,
    state: Annotated[str | None, Query(max_length=512)] = None,
) -> RedirectResponse:
    """Finish sign-in: check the state, read the GitHub profile, start a session (FR-6)."""
    if not state or not is_bound_to_this_browser(
        state, request.cookies.get(binding_cookie_name(settings))
    ):
        # Not started in this browser: refused before the state is touched (D-20).
        return _sign_in_failed("/", "unbound_state", settings)
    pending = await oauth_states.consume(session, state, utcnow())
    await session.commit()  # the state is spent even if the rest fails (single use)
    if pending is None or not pending.can_finish_sign_in:
        return _sign_in_failed(pending.redirect_to if pending else "/", "invalid_state", settings)
    if not code:  # the user cancelled on GitHub, or GitHub reported an error
        return _sign_in_failed(pending.redirect_to, "no_code", settings)
    try:
        profile = await github.sign_in_profile(code, pending.pkce_verifier)
    except GitHubError as exc:
        log.warning("sign_in.github_failed", extra={"error": str(exc)})
        return _sign_in_failed(pending.redirect_to, "github_error", settings)

    new_session = await accounts.sign_in(
        session,
        profile,
        request_context(request),
        utcnow(),
        replaced_session_id=request.cookies.get(session_cookie_name(settings)),
    )
    await session.commit()
    response = RedirectResponse(pending.redirect_to, status.HTTP_302_FOUND)
    clear_binding_cookie(response, settings)
    set_session_cookie(response, settings, new_session.session_id)
    return response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request, session: DbSession, viewer: Writer, settings: AppSettings
) -> Response:
    """End this browser's session and clear its cookie (FR-7)."""
    await accounts.sign_out(session, viewer, request_context(request))
    await session.commit()
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookie(response, settings)
    return response


def _sign_in_failed(redirect_to: str, reason: str, settings: Settings) -> RedirectResponse:
    log.info("sign_in.failed", extra={"reason": reason})
    response = RedirectResponse(failed_redirect(redirect_to), status.HTTP_302_FOUND)
    clear_binding_cookie(response, settings)
    return response
