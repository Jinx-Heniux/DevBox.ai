#!/usr/bin/env python3
"""Check that every prompt in docs/PROMPT_LOG.md sits in a code block that closes where it should.

Run with `make spec-check` or `python3 scripts/check_prompt_log.py` from any directory. Exits
non-zero and lists every problem found.

Prompts are recorded verbatim inside a fence of backticks with the info string `text`. Markdown
closes a fence at the first line of backticks at least as long as the opening one, so a prompt that
contains a fence line as long as its wrapper, or longer, ends the block early and shows the rest of
the log as code or as loose Markdown (#039, found in #050). The fix is a longer wrapper, never an
edit to the prompt. Checked from the first entry (`## #NNN`) on; the template above it is not:

1. a prompt block is closed by a fence of exactly its own length (a longer one belongs to the
   prompt);
2. every code block below the template opens with a fence of four or more backticks and `text`
   (a bare fence means a prompt above it closed early on a fence line of its wrapper's length);
3. no code block is left open at the end of the file.

Rule from docs/PROMPT_LOG.md "Conventions". Standard library only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

LOG = Path("docs") / "PROMPT_LOG.md"
FIRST_ENTRY = re.compile(r"^## #\d{3}")
OPENER = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
MIN_PROMPT_FENCE = 4
ROOT = Path(__file__).resolve().parent.parent

HINT = "wrap the prompt in one more backtick than the longest backtick run starting a prompt line"


def closer_at(lines: list[str], start: int, fence: str) -> int | None:
    """Index of the line that closes the fence opened at lines[start], or None."""
    closer = re.compile(rf"^ {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}\s*$")
    return next((i for i in range(start + 1, len(lines)) if closer.match(lines[i])), None)


def check_text(text: str) -> list[str]:
    """Every problem found in the prompt log's text; line numbers are 1-based."""
    lines = text.split("\n")
    i = next((n for n, line in enumerate(lines) if FIRST_ENTRY.match(line)), len(lines))
    problems: list[str] = []
    while i < len(lines):
        opener = OPENER.match(lines[i])
        if not opener:
            i += 1
            continue
        fence, info = opener.group(1), opener.group(2).strip()
        if not (fence[0] == "`" and len(fence) >= MIN_PROMPT_FENCE and info == "text"):
            problems.append(
                f"line {i + 1}: code block opens with {fence!r} and no `text`; a prompt above "
                f"probably ends early on a fence line as long as its wrapper ({HINT})"
            )
        end = closer_at(lines, i, fence)
        if end is None:
            problems.append(f"line {i + 1}: code block never closes ({HINT})")
            break
        length = len(lines[end].strip())
        if length != len(fence):
            problems.append(
                f"line {end + 1}: the prompt opened at line {i + 1} with {len(fence)} backticks "
                f"is closed by {length}, a fence inside the prompt ({HINT})"
            )
        i = end + 1
    return problems


def check(root: Path) -> list[str]:
    path = root / LOG
    if not path.is_file():
        return [f"{LOG} not found; run from the repository root"]
    return check_text(path.read_text(encoding="utf-8"))


def main() -> int:
    problems = check(ROOT)
    for problem in problems:
        print(f"prompt-log-check: {problem}", file=sys.stderr)
    if problems:
        print(f"prompt-log-check: {len(problems)} problem(s)", file=sys.stderr)
        return 1
    print("prompt-log-check: every prompt block closes where it should")
    return 0


if __name__ == "__main__":
    sys.exit(main())
