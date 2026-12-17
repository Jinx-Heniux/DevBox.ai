"""Create the end-to-end test database: ``<db>_e2e``, migrated and seeded with fixed data.

Local and CI databases only (the host must be localhost and the name must end in ``_e2e``).
Playwright runs this before it starts the backend (frontend/playwright.config.ts). The data is
fixed so the specs can name apps, counts and pages; it includes non-published apps, which no
public page may show (FR-2, FR-14).

Run from backend/:  uv run python scripts/e2e_db.py        (prints the database URL)
"""

import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import asyncpg
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.config import Settings  # noqa: E402

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)

# The Markdown page for the detail spec: every allowlisted element, plus content the renderer
# must drop or neutralise (SEC-7).
RICH_DESCRIPTION = """\
## What it does

Wikibox is a **wiki** for small teams, with *Markdown* pages and `full-text` search.

### Features

- Page history
- Access control

1. Install
2. Sign in

> Your notes stay on your server.

```
docker compose up -d
```

| Feature | Included |
| --- | --- |
| Search | yes |

See the [project site](https://example.org/wikibox) or [write to us](mailto:team@example.org).

<script>window.__xss = 1</script>
<img src=x onerror="window.__xss = 1">

[click me](javascript:window.__xss=1)

![diagram](https://example.org/diagram.png)

# A top-level heading
"""

# slug, name, summary, category, tags, provider, days since published
PUBLISHED = [
    ("wikibox", "Wikibox", "A wiki for small teams.", "content", ["python", "postgres"], "ana", 1),
    (
        "gitbase",
        "Gitbase",
        "Self-hosted Git with code review.",
        "dev-tools",
        ["go", "sqlite"],
        "ana",
        2,
    ),
    (
        "pulse-stats",
        "Pulse Stats",
        "Cookie-free web analytics.",
        "data",
        ["elixir", "postgres"],
        "ben",
        3,
    ),
    (
        "uptime-owl",
        "Uptime Owl",
        "Checks your sites and alerts you.",
        "ops",
        ["node", "sqlite"],
        "ben",
        4,
    ),
    ("vaultkeep", "Vaultkeep", "A password manager for families.", "security", ["rust"], "ana", 5),
    ("chatter", "Chatter", "Team chat with threads.", "productivity", ["go", "redis"], "ben", 6),
    ("modelhub", "Modelhub", "Serve open models over HTTP.", "ai-ml", ["python"], "ana", 7),
]
# 23 more published apps, so the marketplace has two pages at 24 per page.
FILLER = [
    (
        f"tool-{i:02d}",
        f"Tool {i:02d}",
        "A small developer tool.",
        "dev-tools",
        ["go"],
        "ben",
        10 + i,
    )
    for i in range(1, 24)
]
HIDDEN = [
    # slug, name, status
    ("secret-draft", "Secret Draft", "draft"),
    ("old-unpublished", "Old Unpublished", "unpublished"),
    ("removed-app", "Removed App", "taken_down"),
]


def _e2e_url() -> str:
    base = make_url(str(Settings().database_url))
    if base.host not in LOCAL_HOSTS:
        raise SystemExit(f"refusing to run against non-local host {base.host!r}")
    return base.set(database=f"{base.database}_e2e").render_as_string(hide_password=False)


async def _connect(url: str, database: str | None = None) -> asyncpg.Connection:
    p = make_url(url)
    return await asyncpg.connect(
        user=p.username,
        password=p.password,
        host=p.host,
        port=p.port,
        database=database or p.database,
    )


async def _recreate(url: str) -> None:
    name = make_url(url).database
    if not name or not name.endswith("_e2e"):
        raise SystemExit(f"refusing to touch {name!r}: e2e databases end in _e2e")
    conn = await _connect(url, "postgres")
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        await conn.execute(f'CREATE DATABASE "{name}"')
    finally:
        await conn.close()


async def _seed(url: str) -> None:
    conn = await _connect(url)
    try:
        users = {}
        for gid, handle in ((1, "ana"), (2, "ben")):
            users[handle] = await conn.fetchval(
                "INSERT INTO users (github_id, handle) VALUES ($1, $2) RETURNING id", gid, handle
            )
        rows = []
        for slug, name, summary, category, tags, provider, days in PUBLISHED + FILLER:
            description = RICH_DESCRIPTION if slug == "wikibox" else f"About {name}."
            homepage = "https://example.org/wikibox" if slug == "wikibox" else None
            published = NOW - timedelta(days=days)
            rows.append(
                (
                    slug,
                    users[provider],
                    name,
                    summary,
                    description,
                    category,
                    tags,
                    "published",
                    None,
                    homepage,
                    published,
                )
            )
        for slug, name, status in HIDDEN:
            reason = "Broke the listing rules." if status == "taken_down" else None
            published = None if status == "draft" else NOW
            rows.append(
                (
                    slug,
                    users["ana"],
                    name,
                    "Must never appear in public.",
                    "",
                    "dev-tools",
                    ["go"],
                    status,
                    reason,
                    None,
                    published,
                )
            )
        await conn.executemany(
            """
            INSERT INTO apps (slug, provider_id, name, summary, description, category_id, tags,
                              status, takedown_reason, homepage_url, published_at,
                              license, repo_url, updated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11,
                    'MIT', 'https://example.org/' || $1, coalesce($11, now()))
            """,
            rows,
        )
    finally:
        await conn.close()


def main() -> None:
    url = _e2e_url()
    asyncio.run(_recreate(url))
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.attributes["database_url"] = url
    cfg.attributes["configure_logger"] = False
    command.upgrade(cfg, "head")
    asyncio.run(_seed(url))
    print(url)


if __name__ == "__main__":
    main()
