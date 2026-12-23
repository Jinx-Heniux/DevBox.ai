"""NFR-7, NFR-9 — tests run on a migrated *_test database; models match the migrations."""

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import alembic_config


@pytest.mark.anyio
async def test_tests_use_the_test_database(db_session: AsyncSession) -> None:
    name = (await db_session.execute(text("select current_database()"))).scalar_one()
    assert name.endswith("_test")


@pytest.mark.anyio
async def test_database_is_migrated_to_head(owner_session: AsyncSession) -> None:
    # Read as the owner: the application role has no grant on alembic_version.
    version = (
        await owner_session.execute(text("select version_num from alembic_version"))
    ).scalar_one()
    from alembic.script import ScriptDirectory

    assert version == ScriptDirectory.from_config(alembic_config()).get_current_head()


def test_migrations_downgrade_and_upgrade_again() -> None:
    cfg = alembic_config()
    command.downgrade(cfg, "-1")
    command.upgrade(cfg, "head")


def test_models_match_migrations() -> None:
    # `alembic check`: fails if the models would autogenerate a new migration (NFR-7).
    command.check(alembic_config())
