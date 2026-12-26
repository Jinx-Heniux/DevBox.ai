#!/usr/bin/env python3
"""PreToolUse for the `reviewer` subagent only: allow Bash commands that only read.

Wired in `.claude/agents/reviewer.md`, not in `.claude/settings.json`, so it binds the reviewer
and nothing else. The reviewer reports findings and never changes anything (docs/REVIEW.md);
this turns that instruction into a check (docs/IMPROVE.md: a tool before a rule).

A command is allowed when every part of it, split on unquoted `|`, `&&` and `||`, is an
allowlisted read-only program with no option that writes a file or runs another program, and
`tail` without `-f`.

What the check sees must be what bash runs, so nothing may be left for bash to expand or
reinterpret after the check: no `$` (variables, `$'...'`, `$(...)`), backtick or backslash
outside single quotes; no brace or glob character (`{ } * ? [`) outside any quotes; no newline
anywhere. A quoted separator such as `'|'` is an argument, not a pipe, and is denied. `#` is an
ordinary character to the check, so it cannot hide the rest of a command. Also denied: `;`, a
lone `&`, redirection, parentheses, an environment assignment in front of the program, and git's
global options (`git -c core.pager=...` would run a command).

Options are matched the way the programs parse them: a long option also matches its
abbreviations (`--out` for `--output`), and a short option also matches anywhere in a cluster
(`-ro` for `-o`; this also denies an attached value that contains the letter, such as `-SOops`).

An exception while checking denies the command; a hook that cannot start at all is a
non-blocking error in Claude Code. Not covered: a read that never ends on an endless file such
as `/dev/zero` (the Bash tool's timeout ends it); reads outside the repo (the `.env` guard still
applies); `git status` and `git diff` refreshing `.git/index`; and programs that git or rg run
from their own configuration (`--ext-diff`, `--textconv`, `rg -z`), which this repo does not
set. The project hooks (`.env` guard, Bash guard) still run as well.
"""

import json
import shlex
import sys

# Characters bash expands or reinterprets after the check has run: outside any quotes, and
# inside double quotes. Inside single quotes everything is literal.
EXPANDS_UNQUOTED = set("$`\\{}*?[")
EXPANDS_IN_DOUBLE_QUOTES = set("$`\\")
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
# Long options that write a file, run a program or never end, per program. An abbreviation
# (git and GNU tools accept any unambiguous prefix, down to `--o`) is denied too.
FORBIDDEN_LONG = {
    "git": ("--output", "--open-files-in-pager"),
    "rg": ("--pre", "--hostname-bin"),
    "sort": ("--output", "--compress-program"),
    "tail": ("--follow",),
    "diff": ("--paginate",),
}
# Short options with the same effect, denied anywhere in a cluster such as `-ro` or `-fn5`.
FORBIDDEN_SHORT = {"git": "O", "sort": "o", "tail": "fF", "diff": "l"}
# find's actions are single-dash words; denied by prefix (`-fprint` covers `-fprintf`).
FIND_FORBIDDEN = ("-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fls")
REASON = (
    "The reviewer only reads (docs/REVIEW.md). Allowed: git diff/log/show/status/blame/grep and "
    "other read-only git subcommands, grep, rg, find without -exec/-delete, ls, cat, head, tail, "
    "wc, sort, diff, cd — joined only by |, && or ||, with no redirection or substitution."
)


def forbidden_long(name: str, forbidden: tuple[str, ...]) -> bool:
    """`name` is a forbidden long option or an abbreviation of one."""
    return len(name) > 2 and any(option.startswith(name) for option in forbidden)


def forbidden_arg(program: str, arg: str) -> bool:
    if program == "find":
        return arg.startswith(FIND_FORBIDDEN)
    if arg.startswith("--"):
        return forbidden_long(arg.split("=", 1)[0], FORBIDDEN_LONG.get(program, ()))
    if arg.startswith("-"):
        return any(flag in arg[1:] for flag in FORBIDDEN_SHORT.get(program, ""))
    return False


def has_forbidden_option(program: str, args: list[str]) -> bool:
    return any(forbidden_arg(program, arg) for arg in args)


def git_part_allowed(args: list[str]) -> bool:
    if not args:
        return False
    sub, rest = args[0], args[1:]
    if sub == "branch":
        return all(arg in GIT_BRANCH_FLAGS for arg in rest)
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


def tokenize(command: str, posix: bool) -> list[str]:
    lexer = shlex.shlex(command, posix=posix, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""  # shlex's default would hide everything after a `#`; bash does not
    return list(lexer)


def split_parts(command: str) -> list[list[str]] | None:
    """Shell words grouped by |, && and ||; None when the command cannot be tokenized.

    The words are the quote-removed (posix) tokens. Whether a token is a separator is decided on
    the raw tokens, which keep their quotes: a quoted `'|'` is an argument to bash, not a pipe,
    and stays in its part, where `part_allowed` denies it. When the two tokenizations do not line
    up one to one (words glued from several quoted pieces), the command is not tokenized.
    """
    try:
        words, raw = tokenize(command, posix=True), tokenize(command, posix=False)
    except ValueError:
        return None
    if len(words) != len(raw):
        return None
    parts: list[list[str]] = [[]]
    for word, raw_token in zip(words, raw, strict=True):
        if raw_token in SEPARATORS:
            parts.append([])
        else:
            parts[-1].append(word)
    return parts


def has_expansion(command: str) -> bool:
    """True when bash would expand or reinterpret part of the command after the check."""
    quote = ""
    for char in command:
        if char in "\n\r":
            return True
        if quote == "'":
            quote = "" if char == "'" else quote
        elif char == quote:
            quote = ""
        elif char in (EXPANDS_IN_DOUBLE_QUOTES if quote else EXPANDS_UNQUOTED):
            return True
        elif not quote and char in "'\"":
            quote = char
    return False


def command_allowed(command: str) -> bool:
    if not command.strip() or has_expansion(command):
        return False
    parts = split_parts(command)
    return parts is not None and all(part_allowed(part) for part in parts)


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if event.get("tool_name") != "Bash":
            return
        allowed = command_allowed(str((event.get("tool_input") or {}).get("command", "")))
    except Exception:  # noqa: BLE001 - fail closed: a check that crashed must not let it through
        allowed = False
    if not allowed:
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }
        print(json.dumps({"hookSpecificOutput": decision}))


if __name__ == "__main__":
    main()
