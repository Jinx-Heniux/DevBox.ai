"""Sign-ins in progress (SEC-4): single-use OAuth states with their PKCE verifiers.

Only the state's SHA-256 hash is stored. A state is consumed by deleting it, so it works once;
the caller commits that deletion before calling GitHub, so a later failure cannot bring it
back.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.tokens import new_pkce_verifier, new_secret, pkce_challenge, sha256_hex
from app.db.models import OAuthPurpose, OAuthState

STATE_LIFETIME = timedelta(minutes=10)


@dataclass(frozen=True)
class StartedSignIn:
    state: str
    code_challenge: str


@dataclass(frozen=True)
class PendingSignIn:
    purpose: OAuthPurpose
    pkce_verifier: str
    redirect_to: str
    is_expired: bool

    @property
    def can_finish_sign_in(self) -> bool:
        """Unexpired, and started as a sign-in (not maintainer verification, M1)."""
        return not self.is_expired and self.purpose is OAuthPurpose.SIGN_IN


async def start_sign_in(session: AsyncSession, redirect_to: str, now: datetime) -> StartedSignIn:
    """Store a new state for a sign-in that returns to ``redirect_to`` (already checked)."""
    await session.execute(delete(OAuthState).where(OAuthState.expires_at <= now))
    state = new_secret()
    verifier = new_pkce_verifier()
    session.add(
        OAuthState(
            state_hash=sha256_hex(state),
            purpose=OAuthPurpose.SIGN_IN,
            pkce_verifier=verifier,
            redirect_to=redirect_to,
            expires_at=now + STATE_LIFETIME,
        )
    )
    await session.flush()
    return StartedSignIn(state=state, code_challenge=pkce_challenge(verifier))


async def consume(session: AsyncSession, state: str, now: datetime) -> PendingSignIn | None:
    """Delete and return the sign-in ``state`` belongs to; ``None`` if there is none."""
    row = (
        await session.execute(
            delete(OAuthState)
            .where(OAuthState.state_hash == sha256_hex(state))
            .returning(
                OAuthState.purpose,
                OAuthState.pkce_verifier,
                OAuthState.redirect_to,
                OAuthState.expires_at,
            )
        )
    ).one_or_none()
    if row is None:
        return None
    return PendingSignIn(
        purpose=OAuthPurpose(row.purpose),
        pkce_verifier=row.pkce_verifier,
        redirect_to=row.redirect_to,
        is_expired=row.expires_at <= now,
    )
