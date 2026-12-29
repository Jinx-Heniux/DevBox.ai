"""Fixed-window rate limits stored in Postgres, shared by every API process (SEC-5).

Each check is one atomic upsert. Subjects that are personal data (IP addresses) are stored only
as a hash, and buckets are deleted once their window is long past.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.tokens import sha256_hex
from app.db.models import RateLimitBucket

# Buckets older than this are deleted; it must exceed the longest window in use.
BUCKET_RETENTION = timedelta(hours=2)


@dataclass(frozen=True)
class Limit:
    name: str
    max_requests: int
    window: timedelta


SIGN_IN_START = Limit("sign_in_start", 10, timedelta(minutes=1))
SIGN_IN_CALLBACK = Limit("sign_in_callback", 10, timedelta(minutes=1))
WRITES = Limit("writes", 60, timedelta(minutes=1))


def ip_subject(ip: str | None) -> str:
    """A per-IP subject without the IP itself (PRIV-1 lists no IPs in rate-limit data)."""
    return "ip:" + sha256_hex(ip or "unknown")


def _window_start(now: datetime, window: timedelta) -> datetime:
    seconds = int(window.total_seconds())
    epoch = int(now.timestamp())
    return datetime.fromtimestamp(epoch - epoch % seconds, tz=now.tzinfo)


async def hit(session: AsyncSession, limit: Limit, subject: str, now: datetime) -> bool:
    """Count one request for ``subject``; ``False`` once it is over the limit."""
    counted = insert(RateLimitBucket).values(
        key=f"{limit.name}:{subject}",
        window_start=_window_start(now, limit.window),
        count=1,
    )
    statement = counted.on_conflict_do_update(
        index_elements=[RateLimitBucket.key, RateLimitBucket.window_start],
        set_={"count": RateLimitBucket.count + 1},
    ).returning(RateLimitBucket.count)
    count: int = (await session.execute(statement)).scalar_one()
    if count == 1:  # first request of a new window: a good moment to drop old buckets
        await session.execute(
            delete(RateLimitBucket).where(RateLimitBucket.window_start < now - BUCKET_RETENTION)
        )
    return count <= limit.max_requests
