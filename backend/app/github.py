"""GitHub OAuth and profile calls for sign-in (FR-6, SEC-15, SEC-17).

The access token never leaves ``sign_in_profile``: it is exchanged, used for one profile call
and revoked in the same request. It is never stored, logged or returned. Error messages carry
no response bodies, which could echo the code or the token.

The base URLs come from settings, so tests can point them at a fake GitHub; production refuses
to start with anything but the real ones (``app.config``).
"""

import logging
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10.0
API_HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


class GitHubError(Exception):
    """A GitHub call failed or answered with something unusable."""


class GitHubProfile(BaseModel):
    """The public profile fields DevBox keeps (FR-6, PRIV-1). Anything else is ignored."""

    id: int
    login: str
    name: str | None = None
    avatar_url: str | None = None


class _TokenResponse(BaseModel):
    access_token: str


class GitHubClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self._oauth_url = settings.github_oauth_url
        self._api_url = settings.github_api_url
        self._client_id = settings.github_client_id
        self._client_secret = settings.github_client_secret
        self._callback_url = settings.github_callback_url
        self._http = httpx.AsyncClient(
            timeout=TIMEOUT_SECONDS,
            transport=transport,
            headers={"User-Agent": "DevBox.ai"},
            follow_redirects=False,
        )

    @property
    def is_configured(self) -> bool:
        return bool(self._client_id and self._client_secret.get_secret_value())

    def authorize_url(self, state: str, code_challenge: str) -> str:
        """Where the browser goes to sign in. No ``scope``: DevBox asks for nothing (FR-6)."""
        query = urlencode(
            {
                "client_id": self._client_id,
                "redirect_uri": self._callback_url,
                "state": state,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
            }
        )
        return f"{self._oauth_url}/login/oauth/authorize?{query}"

    async def sign_in_profile(self, code: str, code_verifier: str) -> GitHubProfile:
        """Exchange ``code``, read the profile, and revoke the token (SEC-15)."""
        token = await self._exchange_code(code, code_verifier)
        try:
            return await self._fetch_profile(token)
        finally:
            await self._revoke(token)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _exchange_code(self, code: str, code_verifier: str) -> str:
        response = await self._request(
            "POST",
            f"{self._oauth_url}/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": self._client_id,
                "client_secret": self._client_secret.get_secret_value(),
                "code": code,
                "redirect_uri": self._callback_url,
                "code_verifier": code_verifier,
            },
        )
        # GitHub answers a bad code with 200 and {"error": ...}; that fails validation here.
        return _parse(_TokenResponse, response, "token exchange").access_token

    async def _fetch_profile(self, token: str) -> GitHubProfile:
        response = await self._request(
            "GET",
            f"{self._api_url}/user",
            headers={**API_HEADERS, "Authorization": f"Bearer {token}"},
        )
        return _parse(GitHubProfile, response, "profile")

    async def _revoke(self, token: str) -> None:
        """Best effort: a failed revocation is logged and does not fail the sign-in.

        The token has no scopes, so it can read only public data, and it was never stored.
        """
        try:
            response = await self._http.request(
                "DELETE",
                f"{self._api_url}/applications/{self._client_id}/token",
                headers=API_HEADERS,
                auth=(self._client_id, self._client_secret.get_secret_value()),
                json={"access_token": token},
            )
        except httpx.HTTPError as exc:
            log.warning("github.revoke_failed", extra={"error": type(exc).__name__})
            return
        if response.status_code != httpx.codes.NO_CONTENT:
            log.warning("github.revoke_failed", extra={"status": response.status_code})

    async def _request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        data: dict[str, str] | None = None,
    ) -> httpx.Response:
        try:
            response = await self._http.request(method, url, headers=headers, data=data)
        except httpx.HTTPError as exc:
            raise GitHubError(f"{method} {url} failed: {type(exc).__name__}") from None
        if response.status_code != httpx.codes.OK:
            raise GitHubError(f"{method} {url} answered {response.status_code}")
        return response


def _parse[ModelT: BaseModel](model: type[ModelT], response: httpx.Response, what: str) -> ModelT:
    try:
        return model.model_validate_json(response.content)
    except ValidationError:
        raise GitHubError(f"unexpected {what} response from GitHub") from None
