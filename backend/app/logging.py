"""Structured JSON logging with a request id and secret redaction (SEC-11, NFR-13).

Rules:
- One JSON object per line, always carrying the current request id (or null).
- Values of sensitive keys are replaced by ``[REDACTED]``, at any nesting depth.
- Anything shaped like a GitHub token is redacted wherever it appears in a string.
- Request bodies and query strings are never logged (the access log records the path only).
"""

import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

REDACTED = "[REDACTED]"

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Key names whose values are always redacted (SEC-11). Matched case-insensitively as substrings,
# so "access_token", "X-CSRF-Token" and "client_secret" are covered.
_SENSITIVE_KEY = re.compile(r"token|secret|password|authorization|cookie|code|state", re.IGNORECASE)

# GitHub token formats: classic and fine-grained PATs, OAuth, user-to-server, server-to-server,
# refresh tokens. See GitHub's "About authentication" token prefixes.
_GITHUB_TOKEN = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")

# Attributes every LogRecord has; anything else was passed through `extra=` and is logged.
# `color_message` is uvicorn's copy of the message with terminal colour codes.
_STANDARD_ATTRS = frozenset(vars(logging.makeLogRecord({}))) | {
    "message",
    "asctime",
    "taskName",
    "color_message",
}


def redact(value: Any, key: str | None = None) -> Any:
    """Return a copy of ``value`` with sensitive keys and GitHub-token-shaped strings redacted."""
    if key is not None and _SENSITIVE_KEY.search(key):
        return REDACTED
    if isinstance(value, dict):
        return {k: redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list | tuple | set):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return _GITHUB_TOKEN.sub(REDACTED, value)
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage()),
            "request_id": request_id_var.get(),
        }
        for name, value in vars(record).items():
            if name not in _STANDARD_ATTRS and name not in entry:
                entry[name] = redact(value, name)
        if record.exc_info:
            entry["exc"] = redact(self.formatException(record.exc_info))
        return json.dumps(entry, default=str, ensure_ascii=False)


# Loggers that write full URLs, query strings included, at INFO. Outbound calls to GitHub
# (M0 step 7) carry OAuth values in URLs, so these only log warnings and errors.
URL_LOGGERS = ("httpx", "httpcore")


def limit_url_logging() -> None:
    for name in URL_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


def configure_logging(level: str = "INFO") -> None:
    """Send every log line, including uvicorn's, through the JSON formatter."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers[:] = []
        logging.getLogger(name).propagate = True
    # Uvicorn's own access log includes the query string (which can carry OAuth `code` and
    # `state`), so it is switched off; app.middleware.request_context logs requests instead.
    logging.getLogger("uvicorn.access").disabled = True
