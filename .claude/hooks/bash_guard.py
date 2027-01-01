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
An error inside the hook denies (REVIEW.md, "Hooks that parse shell commands"): a malformed event,
or a `git merge` whose branch cannot be read, is refused instead of waved through.
The merge, pull and rebase rule reads the command with its shell quoting undone, and reads each
command inside `$(...)`, backticks, `sh -c '...'`, `eval '...'` and a here-string on its own, so
`git "merge"`, `"git" pull`, `git -C my\\ dir pull` and `out=$(git pull)` are asked about too.
The deny and ask rules for pushes, hooks, infrastructure and data read the same ways.
A command longer than 8000 characters asks: the rules are too slow on it to finish in time.
This is a backstop for honest mistakes, not a sandbox. It does not see: a command built at run
time (`bash -c "$x"`, `$GIT merge`, `git${IFS}pull`, brace expansion, a glob in the path to git,
`$'\\x6d...'` escapes, `GIT_CONFIG_*` aliases); a command in a quoted argument of any program but
`sh -c`, `eval` and `<<<` (`ssh host 'git pull'`, `echo 'git pull' | sh`, `watch 'git pull'`), an
unquoted `sh -c git\\ pull`, or a script or interpreter (`./sync.sh`, `make update`, `python -c`);
a git alias defined in a config file; git subcommands that merge or rebase indirectly (`git
submodule update --merge`, `git-merge`) and `gh pr update-branch`; an empty `-C ''` before the
subcommand; a quote that pairs across a `;` or a line break (`echo it's; git pull; echo don't`); a
quote spliced into a word (`sh -c 'echo '\\''x'\\''; git pull'`); a `$(...)` nested two parentheses
deep inside a double-quoted word; `bash +e -c`, `bash -c -x '...'` and `--rcfile f -c`; commands
nested more than four levels deep; a `git merge` after
`cd` or `git checkout main` in the same command (the branch is read from the hook's directory, so
that merge is asked about, not denied); and a hook that times out or is killed (Claude Code then
runs the command). It asks when it should not for a heredoc body that
names `git pull`, `git merge` or `git rebase` (a commit message written with `cat <<'EOF'`), and
it denies when it should not for a quoted mention that puts a `;`, `&` or `|` right after
`main` (`git commit -m "never run git push origin main; open a PR"`).
"""

import json
import re
import subprocess
import sys
from typing import NamedTuple

PROTECTED = r"(?:main|master)"
# `GIT_SUBCOMMAND_ASK` and `INNER_COMMAND` scan the command from each `git` or `sh` word to its
# end, so their time grows with the square of the length: 24 KB of `sh -o sh -o ...` took 6 s,
# 28 KB of `git -C git ...` 14 s, and the hook is killed at 10 s (then Claude Code runs the
# command). A longer command asks. The `Rule`s below are linear.
MAX_COMMAND_LENGTH = 8000
# What git accepts between `git` and the subcommand, on a command `normalize` has made whitespace
# free inside quotes: options with a value (`-C dir`, `-c k=v`, `--git-dir dir`), then flags and
# `--opt=value` forms (`--no-pager`, `-P`, `--git-dir=dir`). A flag cannot also be an option with
# a value (`-C` and `-c` are not flags; `--git-dir` followed by a space is not a flag), so any run
# of options parses in one way and a long run cannot make the match slow.
_VALUE_OPTIONS = "git-dir|work-tree|namespace|super-prefix|config-env|exec-path|attr-source"
GIT_GLOBAL_OPTIONS = (
    r"(?:\s+(?:-[Cc]\s+\S+"
    rf"|--(?:{_VALUE_OPTIONS})\s+\S+"
    rf"|--(?!(?:{_VALUE_OPTIONS})(?:\s|$))\S+"
    r"|-[ABD-Zabd-z]))*"
)
_SUBCOMMAND = r"(?<![\w-])(?:(?:svn|subtree)\s+)?(?:merge|pull|rebase)(?![\w-])"
GIT_SUBCOMMAND_ASK = re.compile(rf"\bgit{GIT_GLOBAL_OPTIONS}\s+{_SUBCOMMAND}")
QUOTED = re.compile(
    r"""'[^']*'|"(?:\\.|[^"\\])*"|\$\((?:[^()]|\([^()]*\))*\)|`[^`]*`|\$(?=['"])|\\.""",
    re.DOTALL,
)
# Text the shell runs as a command of its own: `$(...)`, backticks, `sh -c '...'`, `eval '...'`,
# and a here-string. Quoting turns these into one word, so each is searched separately.
INNER_COMMAND = re.compile(
    r"\$\(((?:[^()]|\([^()]*\))*)\)|`([^`]*)`"
    r"|(?:(?<![\w.-])(?:ba|z|da|k)?sh"
    r"(?:\s+(?:-[oO]\s+\S+|-(?![oO](?:\s|$))[\w-]+))*"
    r"\s+-[A-Za-z]{0,8}c[A-Za-z]{0,8}(?:\s+--)?|\beval|<<<)"
    r"\s*\$?(?:'([^']*)'|\"((?:\\.|[^\"\\])*)\")",
    re.DOTALL,
)


class Rule(NamedTuple):
    """Words that must appear in this order inside one command (one `;`, `&` or `|` segment).

    A single regex `git\\b[^;&|]*push\\b[^;&|]*force` retries every `git` against every `push`
    against the rest of the segment, which is cubic: 4000 characters of `git push git push ...`
    took 15 s and 8000 never finished (`origin/main` had these rules). Finding each word after
    the end of the previous one, leftmost first, gives the same answer in linear time."""

    reason: str
    steps: tuple[re.Pattern[str], ...]
    # Spares an occurrence of the first word that `unless` follows. The old lookahead did this per
    # occurrence, so a later occurrence with no `unless` after it still counts.
    unless: re.Pattern[str] | None = None

    def applies(self, text: str) -> bool:
        return any(self.applies_to_segment(segment) for segment in SEGMENT.split(text))

    def applies_to_segment(self, segment: str) -> bool:
        position = 0
        if self.unless:
            for last in self.unless.finditer(segment):
                position = last.start()  # no occurrence before the last `unless` can pass
        for step in self.steps:
            found = step.search(segment, position)
            if not found:
                return False
            position = found.end()
        return True


SEGMENT = re.compile(r"[;&|]")


def rule(reason: str, *steps: str, unless: str | None = None, flags: int = 0) -> Rule:
    compiled = tuple(re.compile(step, flags) for step in steps)
    return Rule(reason, compiled, re.compile(unless) if unless else None)


DENY = [
    rule(
        "Force-pushing is not allowed unless the owner asks for that one action (AGENTS.md).",
        r"\bgit\b",
        r"\bpush\b",
        r"\s--force(?:-with-lease)?\b|\s-[a-zA-Z]*f\b|\s\+\S",
    ),
    rule(
        "Pushing to main is merging; merging is the owner's decision (AGENTS.md, Never merge).",
        r"\bgit\b",
        r"\bpush\b",
        rf"\s(?:\S+:)?(?:refs/heads/)?{PROTECTED}(?=\s|$)",
    ),
    rule(
        "Git hooks must not be skipped; fix what the hook reports instead.",
        r"--no-verify\b|\bLEFTHOOK=0\b|core\.hooksPath=",
    ),
    rule(
        "Git hooks must not be skipped; fix what the hook reports instead.",
        r"\bgit\s+config\b",
        r"core\.hooksPath\s+[^\s;&|]",
        unless=r"--(?:get|unset)",
    ),
    rule(
        "`git commit -n` skips the git hooks; fix what the hook reports instead.",
        r"\bgit\b",
        r"\bcommit\b(?:\s+-[a-zA-Z]+)*\s+-[a-mo-zA-Z]*n",
    ),
    rule("Merging is the owner's decision (AGENTS.md, Never merge).", r"\bgh\s+pr\s+merge\b"),
]
ASK = [
    rule(
        "Changes real infrastructure.",
        r"\b(?:tofu|terraform)\b",
        r"\b(?:apply|destroy|import|state\s+rm)\b",
    ),
    rule("Acts in a cloud account or cluster.", r"(?:^|[\s;&|(])(?:aws|gcloud|az|kubectl|helm)\s"),
    rule("Deletes Docker volumes.", r"\bdocker\b", r"\bvolume\s+(?:rm|prune)\b"),
    rule("Prunes Docker data.", r"\bdocker\b", r"\bsystem\s+prune\b"),
    rule(
        "Deletes the local database volume.",
        r"\bdocker[\s-]compose\b",
        r"\bdown\b",
        r"\s(?:-v\b|--volumes\b)",
    ),
    rule("Rolls back database migrations.", r"\balembic\b", r"\bdowngrade\b"),
    rule(
        "Deletes database data.",
        r"\bdropdb\b|\bdrop\s+(?:database|schema|table)\b",
        flags=re.IGNORECASE,
    ),
]
GIT_MERGE = rule("", r"\bgit\b", r"\bmerge\b(?!-)")
# `-c alias.x=merge --no-edit` becomes `alias.x=merge_--no-edit`: `_` is not a word break here
GIT_ALIAS_ASK = rule(
    "",
    r"\bgit\b",
    r"\s-c\s+(?i:alias)\.[^\s=]+=\S*(?<![A-Za-z0-9-])(?:merge|pull|rebase)(?![A-Za-z0-9-])",
)
CREATES_COMMITS = "Creates or rewrites commits (merge, pull, rebase) on this branch."


def normalize(command: str) -> str:
    """The command as the shell reads its words: quotes and backslashes removed, and whitespace
    inside a quoted, escaped or `$(...)` word turned into `_`, so that one word stays one word."""

    def unquote(match: re.Match[str]) -> str:
        text = match.group(0)
        if text == "$":
            return ""
        if text[0] == "\\":
            return "_" if text[1].isspace() else text[1]
        inner = text if text[0] in "$`" else text[1:-1]
        return re.sub(r"\s", "_", re.sub(r"\\(.)", r"\1", inner) if text[0] == '"' else inner)

    return QUOTED.sub(unquote, command.replace("\\\n", ""))


def readings(command: str, depth: int = 4) -> list[str]:
    """The ways the command can be read: as typed, with its quoting undone, and each command the
    shell runs inside it (`$(...)`, backticks, `sh -c '...'`, `eval`), read the same ways in turn
    (`bash -c 'out=$(git pull)'`). `depth` stops a deeply nested command from costing more than
    the hook's time limit."""
    texts = [command, normalize(command)]
    if depth:
        for match in INNER_COMMAND.finditer(command):
            inner = next(group for group in match.groups() if group is not None)
            if match.group(4) is not None:  # a double-quoted word: `\"` is a quote inside it
                inner = re.sub(r"\\(.)", r"\1", inner)
            texts += readings(inner, depth - 1)
    return texts


def current_branch() -> str:
    """The branch checked out in the hook's directory, even for `git -C other merge`: that merge
    is asked about, not denied, when main is checked out elsewhere. Raises when it cannot be
    read: the caller denies on an error."""
    result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],  # noqa: S607 - fixed git command, no shell
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def decide(command: str) -> tuple[str, str] | None:
    if len(command) > MAX_COMMAND_LENGTH:
        return "ask", (
            f"Command is longer than {MAX_COMMAND_LENGTH} characters, too long to check. "
            "AGENTS.md: ask the owner first, every time."
        )
    texts = readings(command)
    for denied in DENY:
        if any(denied.applies(text) for text in texts):
            return "deny", denied.reason
    if any(GIT_MERGE.applies(text) for text in texts) and re.fullmatch(PROTECTED, current_branch()):
        return "deny", "Merging into main is the owner's decision (AGENTS.md, Never merge)."
    if any(GIT_SUBCOMMAND_ASK.search(t) or GIT_ALIAS_ASK.applies(t) for t in texts[1:]):
        return "ask", f"{CREATES_COMMITS} AGENTS.md: ask the owner first, every time."
    for asked in ASK:
        if any(asked.applies(text) for text in texts):
            return "ask", f"{asked.reason} AGENTS.md: ask the owner first, every time."
    return None


def verdict_for(raw_event: str) -> tuple[str, str] | None:
    event = json.loads(raw_event)
    command = str((event.get("tool_input") or {}).get("command", ""))
    return decide(command)


def main() -> None:
    try:
        verdict = verdict_for(sys.stdin.read())
    except Exception as error:  # any failure must deny: exit 1 would let the command run
        verdict = ("deny", f"bash_guard.py failed ({type(error).__name__}); refusing the command.")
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
