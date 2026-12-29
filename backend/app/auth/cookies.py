"""The session cookie (SEC-2) and the sign-in binding cookie (SEC-4, D-20).

Both are ``__Host-`` prefixed, ``HttpOnly``, ``Secure``, ``SameSite=Lax``, ``Path=/``. On a
plain-http localhost portal the ``__Host-`` prefix and ``Secure`` are dropped, because browsers
refuse both without https.

The binding cookie holds the OAuth state for the 10 minutes a sign-in may take. The callback
accepts a state only from the browser that holds it, so a callback link made by someone else
cannot sign a victim in to the attacker's account (login CSRF). ``SameSite=Lax`` still sends it
on GitHub's top-level redirect back to the portal.
"""

import hmac

from starlette.responses import Response

from app.config import Settings

SECURE_NAME = "__Host-devbox_session"
LOCALHOST_NAME = "devbox_session"
# Matches the absolute session lifetime; the server enforces both expiries regardless.
MAX_AGE_SECONDS = 14 * 24 * 60 * 60

BINDING_SECURE_NAME = "__Host-devbox_oauth"
BINDING_LOCALHOST_NAME = "devbox_oauth"
# Matches the OAuth state lifetime (SEC-4).
BINDING_MAX_AGE_SECONDS = 10 * 60


def session_cookie_name(settings: Settings) -> str:
    return SECURE_NAME if settings.secure_cookies else LOCALHOST_NAME


def set_session_cookie(response: Response, settings: Settings, session_id: str) -> None:
    response.set_cookie(
        session_cookie_name(settings),
        session_id,
        max_age=MAX_AGE_SECONDS,
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        session_cookie_name(settings),
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )


def binding_cookie_name(settings: Settings) -> str:
    return BINDING_SECURE_NAME if settings.secure_cookies else BINDING_LOCALHOST_NAME


def set_binding_cookie(response: Response, settings: Settings, state: str) -> None:
    response.set_cookie(
        binding_cookie_name(settings),
        state,
        max_age=BINDING_MAX_AGE_SECONDS,
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )


def clear_binding_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        binding_cookie_name(settings),
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )


def is_bound_to_this_browser(state: str, cookie_value: str | None) -> bool:
    """SEC-4: the callback's state is the one this browser was given (constant-time)."""
    return cookie_value is not None and hmac.compare_digest(state.encode(), cookie_value.encode())
