#!/usr/bin/env python3
"""Turn gate for the coding agent: the prompt log and the quick quality gates.

One script, three hook events (the event name is in the hook input):

SessionStart       Logging starts ON in every new, cleared or compacted session (AGENTS.md).
UserPromptSubmit   Notes the start of a turn: whether this prompt must be logged (`[off]`,
                   `log off` and `log on` are honoured), and a fingerprint of the prompt log,
                   HEAD and the uncommitted code changes. A message that a subagent or a
                   background task sends into the session also arrives as a prompt; it is not
                   the owner's, so it leaves the state of the owner's turn untouched.
Stop               Blocks the agent from stopping, once, when
                   - the prompt had to be logged and docs/PROMPT_LOG.md did not change; an
                     off-record turn that changed code or made a commit counts as work and must
                     be logged too ("Work always gets logged");
                   - code changed during the turn and `make check-quick` fails; the tail of its
                     output goes back to the agent. Docs-only changes skip the check. When Docker
                     or the local Postgres is not running, it warns and lets the agent stop.
                   It also warns, without blocking, when the newest turn heading in the prompt
                   log names a time later than the clock: a time typed by hand instead of taken
                   from `date` (IMPROVE.md ledger, seen in #044 and #049).
                   Claude Code sets stop_hook_active once a stop hook has blocked; the gate then
                   lets the agent stop, so it can never loop.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

PROMPT_LOG = "docs/PROMPT_LOG.md"
STATE_DIR = Path(tempfile.gettempdir()) / "devbox-claude-hooks"
CHECK_TIMEOUT_SECONDS = 1100
OUTPUT_TAIL_LINES = 60
# Openings of the prompts that an agent, not the owner, sends into the session, exactly as the
# UserPromptSubmit payload carried them (#044): a subagent's report while the main agent is idle,
# the same report while it is working, and a background task's notification.
# Accepted risk: the payload has no field that marks these, so an owner prompt that begins with
# one of these exact openings also skips the gate (owner sign-off asked for in the #044 PR).
# The agent's own logging rule in AGENTS.md still applies. A prompt that only quotes one is gated.
AGENT_MESSAGE_PREFIXES = (
    'Another Claude session sent a message:\n<agent-message from="',
    '<agent-message from="',
    "<task-notification>\n<task-id>",
)
# A turn heading as the log template writes it: "### Turn 5 — 12:30 CET — …", optionally with the
# date ("### Turn 4 — 2026-12-29 12:24 CET — …"). Headings that give a range ("between …") or
# a bound ("by …") are not matched, so they are not checked.
TURN_HEADING = re.compile(
    r"^### Turn \d+ — (?:(\d{4}-\d{2}-\d{2}) )?(\d{2}):(\d{2})\b", re.MULTILINE
)
MINUTES_PER_DAY = 24 * 60
# A time-only heading up to this far ahead of the clock counts as in the future; further ahead, it
# is read as yesterday's (a turn logged just before midnight).
FUTURE_WINDOW_MINUTES = 12 * 60


def run(args: list[str], root: Path, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - callers pass fixed git, docker and make commands
        args, cwd=root, capture_output=True, text=True, timeout=timeout, check=False
    )


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "absent"


def is_docs_only(path: str) -> bool:
    return path.startswith("docs/") or path.endswith(".md")


def code_changes(root: Path) -> dict[str, str]:
    """Uncommitted changes outside the docs, as {path: content hash}."""
    status = run(["git", "status", "--porcelain", "-z", "--untracked-files=all"], root).stdout
    entries = [entry for entry in status.split("\0") if entry]
    changes: dict[str, str] = {}
    skip_next = False
    for entry in entries:
        if skip_next:  # the original path of a rename
            skip_next = False
            continue
        code, path = entry[:2], entry[3:]
        skip_next = "R" in code or "C" in code
        if not is_docs_only(path):
            changes[path] = sha256_of(root / path)
    return changes


def snapshot(root: Path) -> dict[str, Any]:
    return {
        "log": sha256_of(root / PROMPT_LOG),
        "head": run(["git", "rev-parse", "HEAD"], root).stdout.strip(),
        "code": code_changes(root),
    }


def state_path(session_id: str) -> Path:
    safe = "".join(c for c in session_id if c.isalnum() or c in "-_") or "unknown"
    return STATE_DIR / f"{safe}.json"


def load_state(session_id: str) -> dict[str, Any]:
    try:
        loaded: dict[str, Any] = json.loads(state_path(session_id).read_text())
        return loaded
    except (OSError, ValueError):
        return {}


def save_state(session_id: str, state: dict[str, Any]) -> None:
    STATE_DIR.mkdir(mode=0o700, exist_ok=True)
    state_path(session_id).write_text(json.dumps(state))


def on_session_start(event: dict[str, Any]) -> None:
    state = load_state(event["session_id"])
    state["logging_on"] = True
    save_state(event["session_id"], state)


def is_agent_message(prompt: str) -> bool:
    return prompt.startswith(AGENT_MESSAGE_PREFIXES)


def on_prompt(event: dict[str, Any], root: Path) -> None:
    prompt = str(event.get("prompt", "")).strip()
    if is_agent_message(prompt):
        return
    state = load_state(event["session_id"])
    command = prompt.lower()
    logging_on = state.get("logging_on", True)
    if command == "log off":
        logging_on, must_log = False, False
    elif command == "log on":
        logging_on, must_log = True, False
    else:
        must_log = logging_on and not prompt.startswith("[off]")
    state.update(logging_on=logging_on, must_log=must_log, start=snapshot(root))
    save_state(event["session_id"], state)


def services_down(root: Path) -> str | None:
    if run(["docker", "info"], root).returncode != 0:
        return "Docker is not running"
    running = run(["docker", "compose", "ps", "--status", "running", "--services"], root)
    if "postgres" not in running.stdout.split():
        return "the local Postgres is not running (docker compose up -d --wait)"
    return None


def check_quick(root: Path) -> tuple[str | None, str | None]:
    """Run make check-quick. Returns (failure for the agent, warning for the human)."""
    reason = services_down(root)
    if reason:
        return None, f"Turn gate: make check-quick skipped because {reason}."
    try:
        result = run(["make", "check-quick"], root, timeout=CHECK_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return f"make check-quick did not finish within {CHECK_TIMEOUT_SECONDS} s.", None
    if result.returncode == 0:
        return None, None
    tail = "\n".join((result.stdout + result.stderr).splitlines()[-OUTPUT_TAIL_LINES:])
    return f"make check-quick failed. Fix it, then finish the turn. Last lines:\n{tail}", None


def newest_turn_is_in_the_future(log_text: str, now: datetime) -> bool:
    """True when the last turn heading in the log names a time later than `now`."""
    headings = TURN_HEADING.findall(log_text)
    if not headings:
        return False
    day, hour, minute = headings[-1]
    if day:
        return datetime.fromisoformat(f"{day} {hour}:{minute}") > now.replace(
            second=0, microsecond=0
        )
    ahead = (int(hour) * 60 + int(minute) - (now.hour * 60 + now.minute)) % MINUTES_PER_DAY
    return 0 < ahead < FUTURE_WINDOW_MINUTES


def log_time_warning(root: Path) -> str | None:
    try:
        log_text = (root / PROMPT_LOG).read_text()
    except OSError:
        return None
    if not newest_turn_is_in_the_future(log_text, datetime.now()):
        return None
    return (
        f"Turn gate: the newest turn in {PROMPT_LOG} names a time later than now. "
        "Take turn times from `date`, not by hand (AGENTS.md)."
    )


def on_stop(event: dict[str, Any], root: Path) -> None:
    if event.get("stop_hook_active"):
        return
    state = load_state(event["session_id"])
    start = state.get("start")
    if not start:  # the gate was installed mid-session; nothing to compare against
        return
    now = snapshot(root)
    did_work = now["code"] != start["code"] or now["head"] != start["head"]
    problems: list[str] = []
    if (state.get("must_log") or did_work) and now["log"] == start["log"]:
        problems.append(
            f"This prompt is not in {PROMPT_LOG} yet. Log it before you finish the turn "
            '(AGENTS.md, "Always: log the prompt").'
        )
    warnings: list[str] = []
    if now["log"] != start["log"] and (time_warning := log_time_warning(root)):
        warnings.append(time_warning)
    if now["code"] and now["code"] != start["code"]:
        failure, check_warning = check_quick(root)
        if failure:
            problems.append(failure)
        if check_warning:
            warnings.append(check_warning)
    if problems:
        print(json.dumps({"decision": "block", "reason": "\n\n".join(problems + warnings)}))
    elif warnings:
        print(json.dumps({"systemMessage": "\n\n".join(warnings)}))


def main() -> None:
    event = json.load(sys.stdin)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
    name = event.get("hook_event_name")
    if name == "SessionStart":
        on_session_start(event)
    elif name == "UserPromptSubmit":
        on_prompt(event, root)
    elif name == "Stop":
        on_stop(event, root)


if __name__ == "__main__":
    main()
