"""NFR-11 benchmark: GET /api/v1/apps p95 must be under 300 ms with 10 000 apps.

Local databases only. Creates a scratch database ``<db>_bench``, migrates it, seeds 10 000
published apps, times a fixed mix of catalog queries through the real app, then drops it.

Run from backend/ with Postgres up:  uv run python scripts/bench_apps.py [--apps N] [--rounds N]
"""

import argparse
import asyncio
import random
import statistics
import sys
import time
from pathlib import Path

import asyncpg
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.config import Environment, Settings  # noqa: E402
from app.main import create_app  # noqa: E402

TARGET_P95_MS = 300.0
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
# fmt: off
WORDS = [
    "wiki", "git", "chat", "analytics", "dashboard", "notes", "tasks", "calendar", "photo",
    "media", "monitor", "uptime", "metrics", "logs", "backup", "files", "sync", "password",
    "identity", "forum", "blog", "shop", "ci", "build", "deploy", "search", "map", "mail",
    "video", "music", "read", "feed", "kanban", "docs", "office", "ai", "model", "vector", "data",
]
TAGS = [
    "go", "python", "rust", "node", "react", "vue", "postgres", "sqlite", "redis", "docker",
    "java", "elixir", "php", "ruby",
]
# fmt: on
QUERIES = [
    "/api/v1/apps",
    "/api/v1/apps?sort=name",
    "/api/v1/apps?page=200",
    "/api/v1/apps?q=wiki",
    "/api/v1/apps?q=git+chat",
    "/api/v1/apps?q=dash",
    "/api/v1/apps?category=data",
    "/api/v1/apps?tag=go",
    "/api/v1/apps?tag=go&tag=postgres&category=dev-tools",
    "/api/v1/apps?q=monitor&category=ops&sort=name",
    "/api/v1/categories",
]


async def _admin(url: str) -> asyncpg.Connection:
    p = make_url(url)
    return await asyncpg.connect(
        user=p.username, password=p.password, host=p.host, port=p.port, database="postgres"
    )


async def _recreate(url: str, drop_only: bool = False) -> None:
    name = make_url(url).database
    if not name or not name.endswith("_bench"):
        raise RuntimeError(f"refusing to touch {name!r}: benchmark databases end in _bench")
    conn = await _admin(url)
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        if not drop_only:
            await conn.execute(f'CREATE DATABASE "{name}"')
    finally:
        await conn.close()


async def _seed(url: str, n: int) -> None:
    p = make_url(url)
    conn = await asyncpg.connect(
        user=p.username, password=p.password, host=p.host, port=p.port, database=p.database
    )
    rng = random.Random(11)  # noqa: S311  # deterministic test data, not security
    try:
        user_id = await conn.fetchval(
            "INSERT INTO users (github_id, handle) VALUES (1, 'bench') RETURNING id"
        )
        categories = [r["id"] for r in await conn.fetch("SELECT id FROM categories")]
        rows = []
        for i in range(n):
            words = rng.sample(WORDS, 6)
            rows.append(
                (
                    f"app-{i:05d}",
                    user_id,
                    f"{words[0].title()} {words[1].title()} {i}",
                    f"A self-hosted {words[2]} and {words[3]} app.",
                    " ".join(rng.choices(WORDS, k=150)),
                    rng.choice(categories),
                    rng.sample(TAGS, rng.randint(1, 4)),
                )
            )
        await conn.executemany(
            """
            INSERT INTO apps (slug, provider_id, name, summary, description, category_id, tags,
                              license, repo_url, status, published_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, 'MIT', 'https://example.org/r', 'published',
                    now() - random() * interval '365 days')
            """,
            rows,
        )
        await conn.execute("ANALYZE")
    finally:
        await conn.close()


async def _measure(url: str, rounds: int) -> dict[str, list[float]]:
    app = create_app(Settings(environment=Environment.TEST, database_url=url))
    timings: dict[str, list[float]] = {q: [] for q in QUERIES}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://bench") as client:
        for q in QUERIES:  # warm-up
            (await client.get(q)).raise_for_status()
        for _ in range(rounds):
            for q in QUERIES:
                started = time.perf_counter()
                (await client.get(q)).raise_for_status()
                timings[q].append((time.perf_counter() - started) * 1000)
    await app.state.engine.dispose()
    return timings


def _p95(values: list[float]) -> float:
    return statistics.quantiles(values, n=20, method="inclusive")[18]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apps", type=int, default=10_000)
    parser.add_argument("--rounds", type=int, default=30)
    args = parser.parse_args()

    base = make_url(str(Settings().database_url))
    if base.host not in LOCAL_HOSTS:
        print(f"refusing to run against non-local host {base.host!r}", file=sys.stderr)
        return 2
    url = base.set(database=f"{base.database}_bench").render_as_string(hide_password=False)

    asyncio.run(_recreate(url))
    try:
        cfg = Config(str(BACKEND / "alembic.ini"))
        cfg.attributes["database_url"] = url
        command.upgrade(cfg, "head")
        asyncio.run(_seed(url, args.apps))
        timings = asyncio.run(_measure(url, args.rounds))
    finally:
        asyncio.run(_recreate(url, drop_only=True))

    every = [t for values in timings.values() for t in values]
    print(f"{args.apps} apps, {args.rounds} rounds")
    for q, values in timings.items():
        print(f"  p95 {_p95(values):7.1f} ms  {q}")
    overall = _p95(every)
    verdict = "PASS" if overall < TARGET_P95_MS else "FAIL"
    print(f"overall p95 {overall:.1f} ms (target < {TARGET_P95_MS:.0f} ms): {verdict}")
    return 0 if overall < TARGET_P95_MS else 1


if __name__ == "__main__":
    sys.exit(main())
