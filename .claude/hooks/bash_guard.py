#!/usr/bin/env python3
"""PreToolUse on Bash: enforce the guardrails in AGENTS.md that a command can break.

Denied outright:
  - force pushes, and pushes straight to main ("Never amend or force-push"; "Never merge")
  - skipping git hooks: --no-verify, `git commit -n`, LEFTHOOK=0, core.hooksPath overrides
  - merging: `gh pr merge`, and `git merge` while main is checked out ("Never merge")
Always asks the human first, whatever the permission mode ("Infrastructure and deployment
rules": ask first for real cloud accounts, anything that costs money, deleting data):
  - tofu/terraform apply or destroy, cloud CLIs (aws, gcloud, az), kubectl, helm
  - deleting Docker volumes or data: volume rm/prune, system prune --volumes, compose down -v
  - alembic downgrade, dropdb, DROP DATABASE/SCHEMA/TABLE
  - `git merge`, `git pull` and `git rebase` on any branch: each one creates or rewrites commits
    the owner did not ask for ("Commit or push only when the user asks"; #051, an unrequested
    merge of origin/main into a feature branch)
This is a backstop for honest mistakes, not a sandbox: a command built at run time gets past it.
"""

import json
import re
import subprocess
import sys

PROTECTED = r"(?:main|master)"
DENY: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"\bgit\b[^;&|]*\bpush\b[^;&|]*(?:\s--force(?:-with-lease)?\b|\s-[a-zA-Z]*f\b|\s\+\S)"
        ),
        "Force-pushing is not allowed unless the owner asks for that one action (AGENTS.md).",
    ),
    (
        re.compile(rf"\bgit\b[^;&|]*\bpush\b[^;&|]*\s(?:\S+:)?(?:refs/heads/)?{PROTECTED}(?=\s|$)"),
        "Pushing to main is merging; merging is the owner's decision (AGENTS.md, Never merge).",
    ),
    (
        re.compile(
            r"--no-verify\b|\bLEFTHOOK=0\b|core\.hooksPath="
            r"|\bgit\s+config\b(?![^;&|]*--(?:get|unset))[^;&|]*core\.hooksPath\s+[^\s;&|]"
        ),
        "Git hooks must not be skipped; fix what the hook reports instead.",
    ),
    (
        re.compile(r"\bgit\b[^;&|]*\bcommit\b(?:\s+-[a-zA-Z]+)*\s+-[a-mo-zA-Z]*n"),
        "`git commit -n` skips the git hooks; fix what the hook reports instead.",
    ),
    (
        re.compile(r"\bgh\s+pr\s+merge\b"),
        "Merging is the owner's decision (AGENTS.md, Never merge).",
    ),
]
ASK: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\b(?:tofu|terraform)\b[^;&|]*\b(?:apply|destroy|import|state\s+rm)\b"),
        "Changes real infrastructure.",
    ),
    (
        re.compile(r"(?:^|[\s;&|(])(?:aws|gcloud|az|kubectl|helm)\s"),
        "Acts in a cloud account or cluster.",
    ),
    (re.compile(r"\bdocker\b[^;&|]*\bvolume\s+(?:rm|prune)\b"), "Deletes Docker volumes."),
    (re.compile(r"\bdocker\b[^;&|]*\bsystem\s+prune\b"), "Prunes Docker data."),
    (
        re.compile(r"\bdocker[\s-]compose\b[^;&|]*\bdown\b[^;&|]*\s(?:-v\b|--volumes\b)"),
        "Deletes the local database volume.",
    ),
    (re.compile(r"\balembic\b[^;&|]*\bdowngrade\b"), "Rolls back database migrations."),
    (
        re.compile(r"\bdropdb\b|\bdrop\s+(?:database|schema|table)\b", re.IGNORECASE),
        "Deletes database data.",
    ),
    (
        re.compile(r"\bgit\s+(?:-[Cc]\s+\S+\s+)*(?:merge|pull|rebase)\b(?!-)"),
        "Creates or rewrites commits (merge, pull, rebase) on this branch.",
    ),
]
GIT_MERGE = re.compile(r"\bgit\b[^;&|]*\bmerge\b(?!-)")


def current_branch() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],  # noqa: S607 - fixed git command, no shell
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip()


def decide(command: str) -> tuple[str, str] | None:
    for pattern, reason in DENY:
        if pattern.search(command):
            return "deny", reason
    if GIT_MERGE.search(command) and re.fullmatch(PROTECTED, current_branch()):
        return "deny", "Merging into main is the owner's decision (AGENTS.md, Never merge)."
    for pattern, reason in ASK:
        if pattern.search(command):
            return "ask", f"{reason} AGENTS.md: ask the owner first, every time."
    return None


def main() -> None:
    event = json.load(sys.stdin)
    command = str((event.get("tool_input") or {}).get("command", ""))
    verdict = decide(command)
    if verdict:
        decision, reason = verdict
        output = {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
        print(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
