#!/usr/bin/env python3
"""PreToolUse for the `reviewer` subagent only: allow Bash commands that only read.

Wired in `.claude/agents/reviewer.md`, not in `.claude/settings.json`, so it binds the reviewer
and nothing else. The reviewer reports findings and never changes anything (docs/REVIEW.md);
this turns that instruction into a check (docs/IMPROVE.md: a tool before a rule).

A command is allowed when every part of it, split on `|`, `&&` and `||`, is an allowlisted
read-only program with no option that writes a file or runs another program. Anything the
check cannot see through is denied: `;`, a lone `&`, redirection, command or process
substitution, a newline, an environment assignment in front of the program, and git's global
options (`git -c core.pager=...` would run a command). The project hooks (`.env` guard, Bash
guard) still run as well.
"""

import json
import re
import shlex
import sys

# Substitution and line breaks run code even inside double quotes: denied wherever they appear.
SUBSTITUTION = re.compile(r"`|\$\(|[\n\r]")
SEPARATORS = {"|", "&&", "||"}
SHELL_PUNCTUATION = set("();<>|&")

PLAIN = {"cat", "head", "tail", "wc", "ls", "pwd", "cd", "grep", "egrep", "fgrep", "diff"}
GIT_READ = {
    "diff",
    "log",
    "show",
    "status",
    "blame",
    "grep",
    "rev-parse",
    "merge-base",
    "ls-files",
    "ls-tree",
    "cat-file",
    "shortlog",
    "describe",
    "rev-list",
}
GIT_BRANCH_FLAGS = {
    "-a",
    "--all",
    "-r",
    "--remotes",
    "--list",
    "-l",
    "-v",
    "-vv",
    "--verbose",
    "--show-current",
    "--no-color",
}
# Option prefixes that write a file or run a program, per program.
FORBIDDEN_PREFIXES = {
    "git": ("--output", "--open-files-in-pager", "-O"),
    "rg": ("--pre",),
    "sort": ("-o", "--output", "--compress-program"),
    "find": ("-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fls"),
}
REASON = (
    "The reviewer only reads (docs/REVIEW.md). Allowed: git diff/log/show/status/blame/grep and "
    "other read-only git subcommands, grep, rg, find without -exec/-delete, ls, cat, head, tail, "
    "wc, sort, diff, cd — joined only by |, && or ||, with no redirection or substitution."
)


def has_forbidden_option(program: str, args: list[str]) -> bool:
    prefixes = FORBIDDEN_PREFIXES.get(program, ())
    return any(arg.startswith(prefixes) for arg in args)


def git_part_allowed(args: list[str]) -> bool:
    if not args:
        return False
    sub, rest = args[0], args[1:]
    if sub == "branch":
        return all(arg in GIT_BRANCH_FLAGS for arg in rest)
    if sub == "grep" and any(a.startswith("-O") for a in rest):
        return False
    return sub in GIT_READ


def part_allowed(tokens: list[str]) -> bool:
    if not tokens or any(set(t) <= SHELL_PUNCTUATION for t in tokens):
        return False
    program, args = tokens[0], tokens[1:]
    if has_forbidden_option(program, args):
        return False
    if program == "git":
        return git_part_allowed(args)
    return program in PLAIN or program in {"rg", "sort", "find"}


def split_parts(command: str) -> list[list[str]] | None:
    """Shell words grouped by |, && and ||; None when the command cannot be tokenized."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    parts: list[list[str]] = [[]]
    for token in tokens:
        if token in SEPARATORS:
            parts.append([])
        else:
            parts[-1].append(token)
    return parts


def command_allowed(command: str) -> bool:
    if not command.strip() or SUBSTITUTION.search(command):
        return False
    parts = split_parts(command)
    return parts is not None and all(part_allowed(part) for part in parts)


def main() -> None:
    event = json.load(sys.stdin)
    if event.get("tool_name") != "Bash":
        return
    command = str((event.get("tool_input") or {}).get("command", ""))
    if not command_allowed(command):
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }
        print(json.dumps({"hookSpecificOutput": decision}))


if __name__ == "__main__":
    main()
