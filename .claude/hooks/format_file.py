#!/usr/bin/env python3
"""PostToolUse on Edit/Write/MultiEdit: format the file the agent just changed.

Frontend files go through Prettier (its .prettierignore applies); backend Python goes through
ruff's import sorting and ruff format (its excludes apply). Anything else is left alone. A file
the formatter cannot parse is left as it is: the lint gates report it.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

TIMEOUT_SECONDS = 60


def commands_for(path: Path, root: Path) -> tuple[Path, list[list[str]]] | None:
    try:
        relative = path.resolve().relative_to(root)
    except ValueError:
        return None
    if relative.parts[:1] == ("frontend",):
        return root / "frontend", [["npx", "prettier", "--write", "--ignore-unknown", str(path)]]
    if relative.parts[:1] == ("backend",) and path.suffix == ".py":
        ruff = ["uv", "run", "--locked", "ruff"]
        return root / "backend", [
            [*ruff, "check", "--force-exclude", "--select", "I", "--fix", "--quiet", str(path)],
            [*ruff, "format", "--force-exclude", "--quiet", str(path)],
        ]
    return None


def main() -> None:
    event = json.load(sys.stdin)
    file_path = (event.get("tool_input") or {}).get("file_path")
    if not file_path or not Path(file_path).is_file():
        return
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
    plan = commands_for(Path(file_path), root)
    if plan is None:
        return
    cwd, commands = plan
    for command in commands:
        result = subprocess.run(  # noqa: S603 - fixed formatter command, path is one argument
            command, cwd=cwd, capture_output=True, timeout=TIMEOUT_SECONDS, check=False
        )
        if result.returncode != 0:
            return


if __name__ == "__main__":
    main()
