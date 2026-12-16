"""SEC-8: route handlers never touch owned tables directly.

Routers may not import ORM models or SQLAlchemy query building; they call ``app.services``,
which scope every owned-data query by the acting user.
"""

import ast
from pathlib import Path

import pytest

ROUTERS = Path(__file__).resolve().parents[1] / "app" / "routers"
FORBIDDEN_PREFIXES = ("app.db.models", "sqlalchemy.sql", "sqlalchemy.orm")
FORBIDDEN_NAMES = {"select", "insert", "update", "delete", "text"}


def _imports(path: Path) -> list[tuple[str, set[str]]]:
    found: list[tuple[str, set[str]]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.extend((alias.name, set()) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append((node.module, {alias.name for alias in node.names}))
    return found


ROUTER_FILES = sorted(p for p in ROUTERS.glob("*.py") if p.name != "__init__.py")


def test_there_are_routers_to_check() -> None:
    assert {p.stem for p in ROUTER_FILES} >= {"health", "catalog"}


@pytest.mark.parametrize("path", ROUTER_FILES, ids=lambda p: p.name)
def test_router_does_not_import_models_or_query_builders(path: Path) -> None:
    for module, names in _imports(path):
        assert not module.startswith(FORBIDDEN_PREFIXES), f"{path.name} imports {module}"
        if module == "app.db" or module == "sqlalchemy":
            assert not names & (FORBIDDEN_NAMES | {"models"}), f"{path.name}: {module} {names}"


def test_rule_catches_a_violation(tmp_path: Path) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text("from app.db.models import App\nfrom sqlalchemy import select\n")
    with pytest.raises(AssertionError):
        test_router_does_not_import_models_or_query_builders(bad)
