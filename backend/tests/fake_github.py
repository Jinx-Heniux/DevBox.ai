"""A fake GitHub for backend tests (SEC-17, D-16): no real GitHub, accounts or secrets.

It answers the three calls sign-in makes (token exchange, profile, token revocation) through an
``httpx.MockTransport``, checks PKCE like GitHub does, and remembers every token it issued and
revoked so tests can prove the token was revoked and never stored or logged (SEC-15).

``approve()`` plays the user clicking "Authorize" on GitHub: it takes the authorize URL the API
redirected to and returns the callback URL GitHub would send the browser to.
"""

import base64
import hashlib
import json
import secrets
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

OAUTH_URL = "http://github.test"
API_URL = "http://api.github.test"
CLIENT_ID = "test-client-id"
CLIENT_SECRET = "test-client-secret"


@dataclass(frozen=True)
class Profile:
    id: int
    login: str
    name: str | None = None
    avatar_url: str | None = "https://avatars.example/u/1"


@dataclass
class _Grant:
    profile: Profile
    code_challenge: str
    redirect_uri: str


@dataclass
class FakeGitHub:
    grants: dict[str, _Grant] = field(default_factory=dict)
    tokens: dict[str, Profile] = field(default_factory=dict)
    revoked: set[str] = field(default_factory=set)
    requests: list[httpx.Request] = field(default_factory=list)
    # Failure switches for tests of the unhappy paths.
    exchange_status: int = 200
    profile_status: int = 200
    revoke_status: int = 204

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    @property
    def issued_tokens(self) -> list[str]:
        return list(self.tokens)

    def approve(self, authorize_url: str, profile: Profile) -> str:
        """The user approves on GitHub: returns the callback path and query, with a code."""
        parts = urlsplit(authorize_url)
        assert f"{parts.scheme}://{parts.netloc}" == OAUTH_URL
        assert parts.path == "/login/oauth/authorize"
        query = {k: v[0] for k, v in parse_qs(parts.query).items()}
        assert query["client_id"] == CLIENT_ID
        assert query["code_challenge_method"] == "S256"
        code = secrets.token_hex(10)
        self.grants[code] = _Grant(profile, query["code_challenge"], query["redirect_uri"])
        return _callback_path(query["redirect_uri"], code=code, state=query["state"])

    def cancel(self, authorize_url: str) -> str:
        """The user clicks Cancel on GitHub: GitHub sends the state back with an error."""
        query = {k: v[0] for k, v in parse_qs(urlsplit(authorize_url).query).items()}
        return _callback_path(query["redirect_uri"], error="access_denied", state=query["state"])

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        route = (request.method, str(request.url.copy_with(query=None)))
        if route == ("POST", f"{OAUTH_URL}/login/oauth/access_token"):
            return self._exchange(request)
        if route == ("GET", f"{API_URL}/user"):
            return self._profile(request)
        if route == ("DELETE", f"{API_URL}/applications/{CLIENT_ID}/token"):
            return self._revoke(request)
        return httpx.Response(404, json={"message": "Not Found"})

    def _exchange(self, request: httpx.Request) -> httpx.Response:
        if self.exchange_status != 200:
            return httpx.Response(self.exchange_status)
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        grant = self.grants.pop(form.get("code", ""), None)
        valid = (
            grant is not None
            and form.get("client_id") == CLIENT_ID
            and form.get("client_secret") == CLIENT_SECRET
            and form.get("redirect_uri") == grant.redirect_uri
            and _challenge(form.get("code_verifier", "")) == grant.code_challenge
        )
        if not valid or grant is None:
            # GitHub reports a bad code with 200 and an error body.
            return httpx.Response(200, json={"error": "bad_verification_code"})
        token = "gho_" + secrets.token_hex(18)  # GitHub's OAuth token shape
        self.tokens[token] = grant.profile
        return httpx.Response(
            200, json={"access_token": token, "token_type": "bearer", "scope": ""}
        )

    def _profile(self, request: httpx.Request) -> httpx.Response:
        if self.profile_status != 200:
            return httpx.Response(self.profile_status)
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        profile = self.tokens.get(token)
        if profile is None or token in self.revoked:
            return httpx.Response(401, json={"message": "Bad credentials"})
        body = {
            "id": profile.id,
            "login": profile.login,
            "name": profile.name,
            "avatar_url": profile.avatar_url,
            "email": "never-stored@example.org",
        }
        return httpx.Response(200, json=body)

    def _revoke(self, request: httpx.Request) -> httpx.Response:
        expected = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        if request.headers.get("authorization") != f"Basic {expected}":
            return httpx.Response(401)
        token = json.loads(request.content)["access_token"]
        if self.revoke_status == 204:
            self.revoked.add(token)
        return httpx.Response(self.revoke_status)


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def _callback_path(redirect_uri: str, **params: str) -> str:
    return f"{urlsplit(redirect_uri).path}?{urlencode(params)}"
