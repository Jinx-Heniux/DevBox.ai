"""Unit tests for secrets, PKCE and the post-sign-in redirect rule (SEC-2, SEC-4)."""

import base64
import hashlib

import pytest

from app.auth.tokens import (
    failed_redirect,
    new_pkce_verifier,
    new_secret,
    pkce_challenge,
    safe_redirect,
    sha256_hex,
)


def test_secrets_carry_256_bits() -> None:
    secret = new_secret()
    assert len(base64.urlsafe_b64decode(secret + "=")) == 32
    assert new_secret() != secret


def test_pkce_verifier_has_a_length_rfc_7636_allows() -> None:
    assert 43 <= len(new_pkce_verifier()) <= 128


def test_pkce_challenge_matches_rfc_7636_example() -> None:
    # RFC 7636, appendix B.
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    assert pkce_challenge(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_sha256_hex() -> None:
    assert sha256_hex("abc") == hashlib.sha256(b"abc").hexdigest()


@pytest.mark.parametrize(
    "next_path",
    ["/", "/provider/apps/new", "/apps?q=wiki&tag=go", "/apps/some-app"],
)
def test_relative_spa_paths_are_kept(next_path: str) -> None:
    assert safe_redirect(next_path) == next_path


@pytest.mark.parametrize(
    "next_path",
    [
        None,
        "",
        "https://evil.example/",
        "//evil.example/",
        "///evil.example",
        "/\\evil.example",
        "\\\\evil.example",
        "/\t/evil.example",
        "/\n/evil.example",
        "javascript:alert(1)",
        "evil.example",
        "apps",
        "/api/v1/auth/logout",
        "/api",
        "/apps#fragment",
        "/" + "a" * 600,
    ],
)
def test_anything_else_becomes_home(next_path: str | None) -> None:
    assert safe_redirect(next_path) == "/"


def test_an_earlier_failure_flag_is_dropped() -> None:
    assert safe_redirect("/apps?sign_in=failed&q=wiki") == "/apps?q=wiki"


@pytest.mark.parametrize(
    ("path", "expected"),
    [("/", "/?sign_in=failed"), ("/apps?q=wiki", "/apps?q=wiki&sign_in=failed")],
)
def test_failed_redirect_adds_the_flag(path: str, expected: str) -> None:
    assert failed_redirect(path) == expected
