"""Baseline: empty schema.

Gives the upgrade → downgrade -1 → upgrade round trip (NFR-7) a revision to run before the
first tables arrive in M0 step 4.

Revision ID: 0001
Revises:
Create Date: 2026-12-15
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
