"""The API's engine always runs as the application role.

Risk R7 in docs/changes/001-m0-catalog-and-accounts/PLAN.md.
"""

import pytest
from sqlalchemy import text

from app.db.session import create_engine
from tests.conftest import TEST_DATABASE_URL


@pytest.mark.parametrize("role", ["devbox_app; drop table apps", "Devbox", "a b", "x" * 64, ""])
def test_unsafe_role_names_are_refused(role: str) -> None:
    with pytest.raises(ValueError, match="invalid database role"):
        create_engine(TEST_DATABASE_URL, role)


@pytest.mark.anyio
async def test_reset_role_does_not_escape_the_application_role() -> None:
    engine = create_engine(TEST_DATABASE_URL)
    try:
        async with engine.connect() as connection:
            await connection.execute(text("RESET ROLE"))
            role = (await connection.execute(text("select current_user"))).scalar_one()
            assert role == "devbox_app"
    finally:
        await engine.dispose()
