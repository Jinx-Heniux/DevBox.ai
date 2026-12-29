"""Random secrets, their hashes, PKCE and the post-sign-in redirect rule (SEC-2, SEC-4).

Pure functions, no I/O.
"""

import base64
import hashlib
import secrets
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# SEC-2, SEC-4: session ids and OAuth states carry 256 random bits.
SECRET_BYTES = 32
# RFC 7636 allows 43 to 128 characters; 64 bytes of randomness encode to 86.
PKCE_VERIFIER_BYTES = 64
MAX_REDIRECT_LENGTH = 512
# The query parameter the portal reads to show "Sign-in did not complete" (SPEC.md §6.4).
SIGN_IN_FAILED_PARAM = "sign_in"
DEFAULT_REDIRECT = "/"


def new_secret() -> str:
    return secrets.token_urlsafe(SECRET_BYTES)


def new_pkce_verifier() -> str:
    return secrets.token_urlsafe(PKCE_VERIFIER_BYTES)


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def pkce_challenge(verifier: str) -> str:
    """The S256 code challenge for ``verifier`` (RFC 7636 §4.2)."""
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _is_spa_path(value: str) -> bool:
    if not value.startswith("/") or value.startswith("//"):
        return False  # absolute or protocol-relative
    # Browsers treat "\" as "/" and drop tabs and newlines, so "/\evil.org" and "/\t/evil.org"
    # would leave the site.
    if "\\" in value or any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return False
    parts = urlsplit(value)
    if parts.scheme or parts.netloc or parts.fragment:
        return False
    return not (parts.path == "/api" or parts.path.startswith("/api/"))


def safe_redirect(next_path: str | None) -> str:
    """SEC-4: where to send the browser after sign-in.

    Only a relative path inside the SPA is accepted; anything else becomes ``/``. A leftover
    ``sign_in`` parameter from an earlier failed attempt is dropped.
    """
    if not next_path or len(next_path) > MAX_REDIRECT_LENGTH or not _is_spa_path(next_path):
        return DEFAULT_REDIRECT
    parts = urlsplit(next_path)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != SIGN_IN_FAILED_PARAM]
    return urlunsplit(("", "", parts.path, urlencode(query), ""))


def failed_redirect(path: str) -> str:
    """``path`` with ``sign_in=failed`` added, so the portal can say sign-in did not complete."""
    separator = "&" if "?" in path else "?"
    return f"{path}{separator}{SIGN_IN_FAILED_PARAM}=failed"
