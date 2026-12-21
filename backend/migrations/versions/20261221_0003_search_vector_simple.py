"""Search vector also holds unstemmed words, so partial words match (FR-3, review #035 R-1).

The English configuration stems words before they are stored ("Analytics" → ``analyt``), and
``to_tsquery('english', 'analyti:*')`` stems the typed prefix too, so a prefix that runs past
the stem matched nothing. The vector now also holds every word unstemmed (``simple``
configuration, which also keeps stop words), and the catalog service matches each term against
either form (``app.services.catalog``).

PostgreSQL 17 changes a generated column in place with ``SET EXPRESSION``; the table is
rewritten and the GIN index rebuilt.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-21
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _vector(configs: tuple[str, ...]) -> str:
    fields = (("name", "A"), ("devbox_tags_text(tags)", "B"), ("summary", "B"), ("description", "C"))
    return " || ".join(
        f"setweight(to_tsvector('{config}'::regconfig, {field}), '{weight}')"
        for field, weight in fields
        for config in configs
    )


# Frozen copies: a later change to app.db.models must not change what this migration does.
OLD_SEARCH_VECTOR_SQL = _vector(("english",))
NEW_SEARCH_VECTOR_SQL = _vector(("english", "simple"))


def upgrade() -> None:
    op.execute(f"ALTER TABLE apps ALTER COLUMN search_vector SET EXPRESSION AS ({NEW_SEARCH_VECTOR_SQL})")


def downgrade() -> None:
    op.execute(f"ALTER TABLE apps ALTER COLUMN search_vector SET EXPRESSION AS ({OLD_SEARCH_VECTOR_SQL})")
