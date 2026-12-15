"""SEC-11, NFR-13 — structured logs, redaction, request id."""

import io
import json
import logging
from typing import Any

import pytest
from httpx import AsyncClient

from app.logging import REDACTED, JsonFormatter, redact, request_id_var

# Built at runtime so no token-shaped literal sits in the repo for secret scanners to flag.
FAKE_GITHUB_TOKENS = [
    "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8",
    "gho_" + "Z" * 36,
    "ghu_" + "x9" * 18,
    "ghs_" + "Q" * 36,
    "ghr_" + "7" * 36,
    "github_pat_" + "11ABCDEFG0" + "_" + "h" * 40,
]


def _lines(stream: io.StringIO) -> list[dict[str, Any]]:
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


@pytest.mark.parametrize(
    "key",
    [
        "token",
        "access_token",
        "X-CSRF-Token",
        "secret",
        "client_secret",
        "password",
        "POSTGRES_PASSWORD",
        "authorization",
        "Authorization",
        "cookie",
        "set-cookie",
        "code",
        "state",
    ],
)
def test_sensitive_keys_are_redacted(key: str) -> None:
    assert redact({key: "value-that-must-not-appear"}) == {key: REDACTED}


def test_redaction_reaches_nested_values() -> None:
    data = {"outer": {"headers": [{"authorization": "Bearer abc"}], "safe": "kept"}}
    assert redact(data) == {"outer": {"headers": [{"authorization": REDACTED}], "safe": "kept"}}


@pytest.mark.parametrize(
    "token", FAKE_GITHUB_TOKENS, ids=["ghp", "gho", "ghu", "ghs", "ghr", "github_pat"]
)
def test_github_token_shapes_are_redacted_inside_strings(token: str) -> None:
    assert redact(f"calling GitHub with {token} now") == f"calling GitHub with {REDACTED} now"


def test_ordinary_values_are_kept() -> None:
    data = {"path": "/api/v1/apps", "status": 200, "slug": "hello-echo", "items": [1, 2]}
    assert redact(data) == data


def test_formatter_writes_one_json_object_with_request_id_and_redacted_extras() -> None:
    token = request_id_var.set("req-123")
    try:
        record = logging.LogRecord(
            "devbox.test", logging.INFO, __file__, 1, "msg %s", (FAKE_GITHUB_TOKENS[0],), None
        )
        record.access_token = "should-vanish"
        record.app_slug = "hello-echo"
        line = json.loads(JsonFormatter().format(record))
    finally:
        request_id_var.reset(token)

    assert line["request_id"] == "req-123"
    assert line["level"] == "INFO"
    assert line["msg"] == f"msg {REDACTED}"
    assert line["access_token"] == REDACTED
    assert line["app_slug"] == "hello-echo"


def test_formatter_redacts_exception_text() -> None:
    try:
        raise RuntimeError(f"GitHub said no to {FAKE_GITHUB_TOKENS[1]}")
    except RuntimeError:
        record = logging.LogRecord("devbox.test", logging.ERROR, __file__, 1, "failed", (), None)
        import sys

        record.exc_info = sys.exc_info()
    line = json.loads(JsonFormatter().format(record))
    assert FAKE_GITHUB_TOKENS[1] not in line["exc"]
    assert REDACTED in line["exc"]


@pytest.mark.anyio
async def test_access_log_has_path_only_and_matches_response_request_id(
    client: AsyncClient, log_output: io.StringIO
) -> None:
    secret_body = "password=hunter2-body-value"
    response = await client.post(
        "/api/v1/health?code=oauth-code-value&state=oauth-state-value",
        content=secret_body,
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    request_id = response.headers["x-request-id"]
    raw = log_output.getvalue()

    assert "oauth-code-value" not in raw
    assert "oauth-state-value" not in raw
    assert "hunter2-body-value" not in raw

    access = [line for line in _lines(log_output) if line["logger"] == "devbox.access"]
    assert len(access) == 1
    assert access[0]["path"] == "/api/v1/health"
    assert access[0]["method"] == "POST"
    assert access[0]["status"] == 405
    assert access[0]["request_id"] == request_id


@pytest.mark.anyio
async def test_every_log_line_during_a_request_carries_its_request_id(
    client: AsyncClient, log_output: io.StringIO
) -> None:
    response = await client.get("/api/v1/health")
    lines = _lines(log_output)
    assert lines, "expected at least the access log line"
    assert {line["request_id"] for line in lines} == {response.headers["x-request-id"]}


@pytest.mark.anyio
async def test_request_id_is_generated_server_side(client: AsyncClient) -> None:
    first = await client.get("/api/v1/health", headers={"x-request-id": "attacker\ninjected"})
    second = await client.get("/api/v1/health")
    for response in (first, second):
        value = response.headers["x-request-id"]
        assert len(value) == 32
        int(value, 16)  # hex
    assert first.headers["x-request-id"] != second.headers["x-request-id"]
    assert first.headers.get_list("x-request-id") == [first.headers["x-request-id"]]


def test_request_id_is_unset_outside_requests() -> None:
    assert request_id_var.get() is None


@pytest.mark.anyio
async def test_url_logging_libraries_are_limited_to_warnings(client: AsyncClient) -> None:
    # The `client` fixture builds the app, which applies the limit (SEC-11).
    for name in ("httpx", "httpcore"):
        assert logging.getLogger(name).getEffectiveLevel() >= logging.WARNING, name
