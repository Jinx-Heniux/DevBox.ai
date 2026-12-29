"""SEC-3: every state-changing route checks CSRF and Origin.

The checks live in the ``require_writer`` dependency rather than in each handler. This test
takes every ``POST``/``PUT``/``PATCH``/``DELETE`` operation from the app's OpenAPI schema and
sends it as a signed-in user without a CSRF token, so a new write route that forgets the
dependency fails here instead of shipping unprotected.
"""

import re

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from tests.auth_helpers import sign_in
from tests.conftest import PORTAL_ORIGIN
from tests.fake_github import FakeGitHub, Profile

pytestmark = pytest.mark.anyio

UNSAFE_METHODS = {"post", "put", "patch", "delete"}
PATH_PARAM = re.compile(r"\{[^}]+\}")


def write_operations(app: FastAPI) -> list[tuple[str, str]]:
    paths: dict[str, dict[str, object]] = app.openapi()["paths"]
    return sorted(
        (method.upper(), PATH_PARAM.sub("x", path))
        for path, operations in paths.items()
        for method in operations
        if method in UNSAFE_METHODS
    )


async def test_there_are_write_routes_to_check(app: FastAPI) -> None:
    assert ("POST", "/api/v1/auth/logout") in write_operations(app)


async def test_every_write_route_refuses_a_request_without_csrf_token(
    app: FastAPI, client: AsyncClient, github: FakeGitHub
) -> None:
    await sign_in(client, github, Profile(id=801, login="ada"))
    unprotected = []
    for method, path in write_operations(app):
        response = await client.request(method, path, headers={"Origin": PORTAL_ORIGIN}, json={})
        if response.status_code != 403:
            unprotected.append((method, path, response.status_code))
    assert unprotected == []
