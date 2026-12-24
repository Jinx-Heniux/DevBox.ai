#!/usr/bin/env python3
"""PreToolUse: keep the coding agent away from .env files (AGENTS.md "Security rules").

Denies Read, Edit, Write, MultiEdit and NotebookEdit on `.env` and `.env.*` anywhere in the
repo, and any Bash command that names such a file. `.env.example` is allowed: it documents the
variables and holds no secrets. The Bash check is best effort; it cannot see a file reached
indirectly (a glob, a variable), so the rule in AGENTS.md still applies.
"""

import json
import re
import sys
from pathlib import PurePath

FILE_TOOLS = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit"}
ALLOWED = {".env.example"}
# A path token ending in .env or .env.<suffix>, bounded by start/space/quote/slash/=/redirect.
ENV_IN_COMMAND = re.compile(r"""(?:^|[\s/'"=<>(])(\.env(?:\.[\w.-]+)?)(?=$|[\s'";|&)<>])""")
REASON = (
    ".env holds local secrets: the agent must not read or change it (AGENTS.md, Security rules). "
    "Document variables in .env.example instead, and ask the owner to edit .env."
)


def is_env_name(name: str) -> bool:
    return name not in ALLOWED and (name == ".env" or name.startswith(".env."))


def names_env_file(tool: str, tool_input: dict[str, object]) -> bool:
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        return is_env_name(PurePath(str(path)).name)
    if tool == "Bash":
        command = str(tool_input.get("command", ""))
        return any(is_env_name(m) for m in ENV_IN_COMMAND.findall(command))
    return False


def main() -> None:
    event = json.load(sys.stdin)
    if names_env_file(event.get("tool_name", ""), event.get("tool_input") or {}):
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }
        print(json.dumps({"hookSpecificOutput": decision}))


if __name__ == "__main__":
    main()
