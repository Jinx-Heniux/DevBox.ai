"""SEC-8: route handlers never touch owned tables directly.

Routers may not import ORM models or anything that builds SQL; they call ``app.services``,
which scope every owned-data query by the acting user.

The rule is an allowlist (review #035 R-5): from SQLAlchemy a router may import only the
``AsyncSession`` type it hands to services, and from ``app.db`` only the session dependency.
Every other form — ``import sqlalchemy``, ``from sqlalchemy import sql``, ``sqlalchemy.future``,
``from app import db``, ``import app.db.models`` — fails.
"""

import ast
from pathlib import Path

import pytest

ROUTERS = Path(__file__).resolve().parents[1] / "app" / "routers"

# module → names a router may import from it. Any other module under these roots is refused.
ALLOWED = {
    "sqlalchemy.ext.asyncio": {"AsyncSession"},
    "app.db.session": {"get_session"},
}
GUARDED_ROOTS = ("sqlalchemy", "app.db")


def _guarded(module: str) -> bool:
    return any(module == root or module.startswith(root + ".") for root in GUARDED_ROOTS)


def violations(source: str) -> list[str]:
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            # `import x.y` binds the whole package, so any guarded module is refused outright.
            found.extend(f"import {a.name}" for a in node.names if _guarded(a.name))
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            names = {alias.name for alias in node.names}
            if node.level:
                found.append(f"relative import from {module}")  # cannot be checked reliably
            elif module == "app" and "db" in names:
                found.append("from app import db")
            elif _guarded(module):
                extra = names - ALLOWED.get(module, set())
                if extra:
                    found.append(f"from {module} import {', '.join(sorted(extra))}")
    return found


ROUTER_FILES = sorted(p for p in ROUTERS.glob("*.py") if p.name != "__init__.py")


def test_there_are_routers_to_check() -> None:
    assert {p.stem for p in ROUTER_FILES} >= {"health", "catalog", "auth", "me"}


@pytest.mark.parametrize("path", ROUTER_FILES, ids=lambda p: p.name)
def test_router_does_not_import_models_or_query_builders(path: Path) -> None:
    assert violations(path.read_text(encoding="utf-8")) == [], path.name


@pytest.mark.parametrize(
    "source",
    [
        "from app.db.models import App",
        "from app.db import models",
        "from app import db",
        "import app.db.models",
        "from sqlalchemy import select",
        "from sqlalchemy import sql",
        "from sqlalchemy import text",
        "import sqlalchemy",
        "import sqlalchemy as sa",
        "from sqlalchemy.future import select",
        "from sqlalchemy.sql import expression",
        "from sqlalchemy.orm import Session",
        "from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker",
        "from ..db.models import App",
    ],
)
def test_rule_catches_a_violation(source: str) -> None:
    assert violations(source) != []


def test_rule_allows_the_session_dependency() -> None:
    source = (
        "from sqlalchemy.ext.asyncio import AsyncSession\n"
        "from app.db.session import get_session\n"
        "from app.services import catalog\n"
    )
    assert violations(source) == []
