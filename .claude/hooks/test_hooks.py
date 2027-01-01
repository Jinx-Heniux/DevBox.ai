"""Tests for the coding-agent hooks. Run: python3 -m unittest discover -s .claude/hooks

Each hook runs as Claude Code runs it: a subprocess fed the hook's JSON input on stdin.
"""

import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

HOOKS = Path(__file__).resolve().parent


def run_hook(script: str, event: dict[str, Any], cwd: Path | None = None) -> dict[str, Any] | None:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(cwd or HOOKS.parent.parent)}
    result = subprocess.run(
        [sys.executable, str(HOOKS / script)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
        check=True,
    )
    return json.loads(result.stdout) if result.stdout.strip() else None


def decision(
    script: str, tool: str, tool_input: dict[str, Any], cwd: Path | None = None
) -> str | None:
    event = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input}
    output = run_hook(script, event, cwd)
    return output["hookSpecificOutput"]["permissionDecision"] if output else None


class ProtectEnvTest(unittest.TestCase):
    def test_denies_file_tools_on_env_files(self) -> None:
        for tool in ("Read", "Edit", "Write", "MultiEdit"):
            for path in ("/repo/.env", "/repo/backend/.env", "/repo/.env.local"):
                with self.subTest(tool=tool, path=path):
                    self.assertEqual(decision("protect_env.py", tool, {"file_path": path}), "deny")

    def test_allows_env_example_and_lookalikes(self) -> None:
        for path in (
            "/repo/.env.example",
            "/repo/env.py",
            "/repo/.envrc",
            "/repo/app/.environment",
        ):
            with self.subTest(path=path):
                self.assertIsNone(decision("protect_env.py", "Edit", {"file_path": path}))

    def test_denies_bash_commands_naming_env(self) -> None:
        for command in (
            "cat .env",
            "echo X=1 >> .env",
            "sed -i 's/a/b/' backend/.env",
            "cp .env.example .env",
            "grep KEY ./.env.local",
        ):
            with self.subTest(command=command):
                self.assertEqual(decision("protect_env.py", "Bash", {"command": command}), "deny")

    def test_allows_bash_commands_without_env(self) -> None:
        for command in ("cat .env.example", "git status", "uv run python -m app.environment"):
            with self.subTest(command=command):
                self.assertIsNone(decision("protect_env.py", "Bash", {"command": command}))


def make_repo(parent: Path, branch: str) -> Path:
    """A throwaway git repo with `branch` checked out, so a test never depends on the real one."""
    repo = parent / branch
    repo.mkdir()
    for args in (
        ["init", "-q", "-b", branch],
        [
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "x",
        ],
    ):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    return repo


class BashGuardTest(unittest.TestCase):
    """`git merge` is denied on main and asked about elsewhere; every other verdict must be the
    same on both. CI checks out `main` after a merge, a developer works on a feature branch, so
    each command runs in a throwaway repo on each, unless a test names one."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repos: dict[str, Path] = {}

    def repo(self, branch: str) -> Path:
        """The throwaway repo on `branch`, created the first time a test asks for it."""
        if branch not in self.repos:
            self.repos[branch] = make_repo(self.tmp, branch)
        return self.repos[branch]

    def assert_decision(
        self,
        expected: str | None,
        commands: list[str],
        *,
        branches: tuple[str, ...] = ("feature", "main"),
    ) -> None:
        for branch in branches:
            for command in commands:
                with self.subTest(command=command, branch=branch):
                    self.assertEqual(
                        decision("bash_guard.py", "Bash", {"command": command}, self.repo(branch)),
                        expected,
                    )

    def run_raw(self, stdin: str, env: dict[str, str] | None = None) -> dict[str, Any]:
        """Run bash_guard.py on raw stdin, which `run_hook` cannot send; `{}` if no verdict."""
        result = subprocess.run(
            [sys.executable, str(HOOKS / "bash_guard.py")],
            input=stdin,
            capture_output=True,
            text=True,
            cwd=self.tmp,
            env={**os.environ, **(env or {})},
            check=True,
            timeout=10,
        )
        if not result.stdout.strip():
            return {}
        verdict: dict[str, Any] = json.loads(result.stdout)["hookSpecificOutput"]
        return verdict

    def test_denies_merging_while_main_is_checked_out(self) -> None:
        self.assert_decision(
            "deny", ["git merge feature", "git merge --no-edit origin/main"], branches=("main",)
        )

    def test_main_and_master_are_protected_by_exact_name(self) -> None:
        self.assert_decision("deny", ["git merge feature"], branches=("master",))
        self.assert_decision("ask", ["git merge feature"], branches=("main-fix", "mainline"))

    def test_asks_before_merging_on_a_feature_branch(self) -> None:
        self.assert_decision(
            "ask",
            ["git merge origin/main", "git merge --no-edit origin/main"],
            branches=("feature",),
        )

    def test_denies_force_push_hook_skipping_and_merging(self) -> None:
        self.assert_decision(
            "deny",
            [
                "git push --force",
                "git push -f origin feature",
                "git push --force-with-lease",
                "git push origin +feature",
                "git push origin main",
                "git push origin HEAD:main",
                "git commit --no-verify -m 'x'",
                "git commit -n -m 'x'",
                "git commit -anm 'x'",
                "LEFTHOOK=0 git commit -m 'x'",
                "git -c core.hooksPath=/dev/null commit -m x",
                "git config core.hooksPath /dev/null",
                "gh pr merge 12 --squash",
            ],
        )

    def test_asks_before_infrastructure_and_data_loss(self) -> None:
        self.assert_decision(
            "ask",
            [
                "tofu apply",
                "terraform destroy -auto-approve",
                "aws s3 ls",
                "gcloud compute instances list",
                "docker volume rm devbox_pgdata",
                "docker compose down -v",
                "docker compose down --volumes",
                "docker system prune -a",
                "uv run alembic downgrade -1",
                "dropdb devbox",
                "psql -c 'DROP TABLE apps'",
                "git pull",
                "git pull --rebase origin main",
                "git rebase main",
                "git -C frontend rebase origin/main",
            ],
        )

    def test_a_merge_word_that_is_not_a_subcommand_is_allowed_off_main(self) -> None:
        """On main any `git ... merge` is denied, a known false positive; elsewhere it is free."""
        self.assert_decision(
            None,
            [
                "git log --grep merge",
                'echo "run git merge"',
                "git commit -m \"$(cat <<'EOF'\nmerge things\nEOF\n)\"",
            ],
            branches=("feature",),
        )

    def test_denies_a_second_hooks_path_override_after_a_read_of_the_first(self) -> None:
        """#054: the rewritten rule once spared the whole segment after one `--get`; the old
        lookahead judged each `git config` on its own, so the second one still counts."""
        self.assert_decision(
            "deny",
            [
                "git config --get core.hooksPath\ngit config core.hooksPath /dev/null",
                "git config --get x git config core.hooksPath /x",
                "git config --unset core.hooksPath && git config core.hooksPath /x",
                "git config core.hooksPath /x; git config --get core.hooksPath",
            ],
        )
        self.assert_decision(
            None,
            [
                "git config core.hooksPath",
                "git config --get core.hooksPath",
                "git config --unset core.hooksPath",
                "git config --get core.hooksPath\ngit config --get core.hooksPath",
                # as the old lookahead: a `--get...` word after the value spares it, prefix or not
                "git config core.hooksPath /x --get",
                "git config core.hooksPath /x --unset-all",
                "git config core.hooksPath /x --get-regexp",
            ],
        )

    def test_denies_a_push_to_main_that_is_followed_by_a_separator(self) -> None:
        """A false negative of the old regexes, closed by reading each `;`, `&` or `|` segment."""
        self.assert_decision(
            "deny",
            [
                "git push origin main; echo hi",
                "git push origin main&&make",
                "git push origin HEAD:main|cat",
            ],
        )

    def test_asks_whatever_git_option_comes_before_the_subcommand(self) -> None:
        """#051: an unrequested merge. `git --no-pager merge` must not slip past the ask rule."""
        self.assert_decision(
            "ask",
            [
                "git --no-pager pull",
                "git --no-pager merge origin/main",
                "git -P rebase main",
                "git --git-dir=.git merge origin/main",
                "git --git-dir .git pull",
                "git --work-tree=. --no-pager rebase main",
                "git -C 'my dir' pull",
                'git -c user.name="a b" -C frontend rebase main',
            ],
            branches=("feature",),
        )
        self.assert_decision("deny", ["git --no-pager merge origin/main"], branches=("main",))

    def test_asks_when_shell_quoting_hides_the_subcommand(self) -> None:
        """The adversarial pass on the #054 fix: quoting, escaping and aliases."""
        self.assert_decision(
            "ask",
            [
                'git "merge" origin/main',
                "git 'pull'",
                'git mer""ge origin/main',
                "git \\\nrebase main",
                'git -C frontend "pull"',
                '"git" merge origin/main',
                "'/usr/bin/git' pull",
                'g"i"t pull',
                "\\git pull",
                "git -C my\\ dir pull",
                "git -C $(git rev-parse --show-toplevel) pull",
                'git -c "a\\"b c" merge',
                "git -c alias.mm=merge mm origin/main",
                "cd backend && git --no-pager rebase main",
            ],
            branches=("feature",),
        )
        self.assert_decision(
            "deny", ['git "merge" origin/main', 'git mer""ge x'], branches=("main",)
        )

    def test_asks_about_a_command_the_shell_runs_inside_another(self) -> None:
        self.assert_decision(
            "ask",
            [
                "out=$(git pull --ff-only 2>&1)",
                "echo $(git pull)",
                "bash -c 'git pull'",
                'sh -c "git rebase main"',
                'eval "git merge origin/main"',
                "timeout 30 bash -c 'git pull'",
                "bash <<< 'git pull'",
                "git -C `git rev-parse --show-toplevel` pull",
                "git $'merge' origin/main",
                'git $"rebase" main',
                'git -c "alias.m=merge --no-edit" m origin/main',
                "git -c 'alias.x=!git pull' x",
                "git svn rebase",
                "git subtree pull -P x y",
                "bash -c 'out=$(git pull); echo \"$out\"'",
                'eval "$(git pull)"',
                'bash -c "$(git pull)"',
                "echo $(echo $(git pull))",
                "$(bash -c 'git pull')",
                "bash -c \"bash -c 'git pull'\"",
                'bash -c "git \\"pull\\""',
                "bash -lc 'git pull'",
                "sh -ec 'git pull'",
                "bash --login -c 'git pull'",
                "bash -c $'git pull'",
                "bash -o pipefail -c 'git pull'",
                "sh -eu -o errexit -c 'git pull'",
                "bash -ce 'git pull'",
                "bash -c -- 'git pull'",
                "git -c Alias.x=merge x origin/main",
            ],
            branches=("feature",),
        )

    def test_a_heredoc_body_that_names_a_subcommand_asks(self) -> None:
        """A known false positive, pinned so that it is a decision and not a surprise."""
        self.assert_decision(
            "ask",
            ["git commit -m \"$(cat <<'EOF'\nrun git pull first\nEOF\n)\""],
            branches=("feature",),
        )

    def test_the_deny_rules_read_through_quoting_too(self) -> None:
        self.assert_decision(
            "deny",
            [
                'git push "--force"',
                'git push --fo""rce',
                'git push origin "main"',
                'git "push" -f',
                'git commit "-n"',
            ],
        )

    def test_a_long_run_of_ambiguous_git_options_does_not_hang_the_hook(self) -> None:
        """`-C` is a flag-looking word and an option with a value: a regex that lets both parse
        takes exponential time. 60 repeats never finish that way, and must finish at once."""
        runs = (" -C" * 60, " -c" * 60, " --git-dir" * 60, " --git-dir=a" * 60, " -C x" * 500)
        for options in runs:
            for subcommand, expected in (("status", {}), ("pull", "ask")):
                with self.subTest(options=options[:12], subcommand=subcommand):
                    event = json.dumps({"tool_input": {"command": f"git{options} {subcommand}"}})
                    started = time.monotonic()
                    verdict = self.run_raw(event)
                    self.assertEqual(verdict.get("permissionDecision", {}), expected)
                    self.assertLess(time.monotonic() - started, 5)

    def test_long_runs_of_shell_flags_do_not_hang_the_hook(self) -> None:
        """`--a` read as `-` + `-a` or `--` + `a` took 2^n: 28 flags took over 10 s."""
        for command in (
            "sh" + " --a" * 60 + " status",
            "./deploy.sh" + " --opt" * 60,
            "bash" + " -o x" * 60 + " status",
            "du" + " -sh" * 1500,
        ):
            with self.subTest(command=command[:14]):
                started = time.monotonic()
                event = json.dumps({"tool_input": {"command": command}})
                self.assertEqual(self.run_raw(event), {})
                self.assertLess(time.monotonic() - started, 5)

    def test_a_command_too_long_to_check_asks_and_finishes_at_once(self) -> None:
        """24 KB of `sh -o sh -o ...` took 6 s and 28 KB of `git -C git ...` 14 s: quadratic."""
        for command in ("sh -o " * 5000 + "x", "git -C " * 5000 + "status", "git " * 5000):
            with self.subTest(command=command[:12]):
                started = time.monotonic()
                verdict = self.run_raw(json.dumps({"tool_input": {"command": command}}))
                self.assertEqual(verdict.get("permissionDecision"), "ask")
                self.assertLess(time.monotonic() - started, 2)

    def test_the_longest_command_that_is_checked_finishes_in_time(self) -> None:
        for unit in ("sh -o ", "git -C ", "git "):
            command = (unit * 2000)[:7990] + " x"
            with self.subTest(unit=unit):
                started = time.monotonic()
                self.run_raw(json.dumps({"tool_input": {"command": command}}))
                self.assertLess(time.monotonic() - started, 5)

    def test_nested_commands_are_read_to_a_fixed_depth_and_never_hang(self) -> None:
        def wrap(command: str) -> str:
            return 'bash -c "' + command.replace("\\", "\\\\").replace('"', '\\"') + '"'

        nested = "git pull"
        for level in range(1, 9):
            nested = wrap(nested)
            with self.subTest(levels=level):
                started = time.monotonic()
                verdict = self.run_raw(json.dumps({"tool_input": {"command": nested}}))
                self.assertLess(time.monotonic() - started, 5)
                self.assertNotEqual(verdict.get("permissionDecision"), "deny")
                if level <= 4:
                    self.assertEqual(verdict.get("permissionDecision"), "ask")

    def test_an_error_inside_the_hook_denies(self) -> None:
        for raw in ("not json", "", '{"tool_input": '):
            with self.subTest(stdin=raw):
                self.assertEqual(self.run_raw(raw)["permissionDecision"], "deny")

    def test_a_merge_whose_branch_cannot_be_read_is_denied(self) -> None:
        not_a_repo = str(self.tmp / "no-such-git-dir")
        output = self.run_raw(
            json.dumps({"tool_input": {"command": "git merge feature"}}),
            env={"GIT_DIR": not_a_repo},
        )
        self.assertEqual(output["permissionDecision"], "deny")

    def test_allows_everyday_commands(self) -> None:
        self.assert_decision(
            None,
            [
                "git push",
                "git push -u origin m0-step-harness",
                "git commit -m '#041 — Add hooks'",
                "git commit -am 'x'",
                "git status",
                "tofu plan",
                "docker compose down",
                "docker compose up -d --wait",
                "uv run alembic upgrade head",
                "make check-quick",
                "grep -rn main docs/",
                "git config core.hooksPath",
                "git config --unset core.hooksPath",
                "git fetch origin",
                "git merge-base main HEAD",
                "git log --merges --oneline",
                "git --no-pager merge-base main HEAD",
                "git --no-pager log --merges",
                "git -C frontend status",
                "git commit -m 'Merge main, then pull and rebase'",
                'git commit -m "fix git pull docs"',
                'grep -rn "git pull" docs/',
                "git pull-request",
                "git config pull.rebase true",
                "echo pull",
            ],
        )


class ReadonlyBashTest(unittest.TestCase):
    """The reviewer subagent's hook: only read-only commands get through."""

    def check(self, command: str) -> str | None:
        return decision("readonly_bash.py", "Bash", {"command": command})

    def test_allows_read_only_commands(self) -> None:
        for command in (
            "git diff main...HEAD",
            "git diff --stat main...HEAD -- backend/",
            "git log --oneline main..HEAD",
            "git show HEAD~1:docs/SPEC.md",
            "git status --short",
            "git blame -L 10,20 backend/app/main.py",
            "git branch --show-current",
            "git merge-base main HEAD",
            "git log -p main..HEAD | head -200",
            "grep -rn 'FR-21' docs/SPEC.md",
            "grep -E 'a|b' docs/SPEC.md",
            "rg -n search_vector backend",
            "find backend -name '*.py' -newer Makefile",
            "cd backend && ls app",
            "cat docs/REVIEW.md | wc -l",
            "sort docs/STATUS.md | head",
            "sort -rn docs/STATUS.md",
            "git log --oneline --pretty=short",
            "git diff --output-indicator-new=+ main",
            "rg --pretty --pre-glob '*.gz' x",
            "tail -n 20 docs/STATUS.md",
            "grep -n '#' docs/SPEC.md",
            "grep -n 'end$' docs/SPEC.md",
            "rg -n 'a{2}|b*' docs",
            'grep -n "FR-21" docs/SPEC.md',
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.check(command))

    def test_denies_commands_that_write_or_run_programs(self) -> None:
        for command in (
            "rm -rf backend",
            "git commit -m x",
            "git checkout main",
            "git stash",
            "git branch new-branch",
            "git branch -D old",
            "git fetch origin",
            "git -c core.pager=touch log",
            "git diff --output=out.txt",
            "git grep -Ovim TODO",
            "rg --pre=sh x",
            "sort -o out.txt docs/STATUS.md",
            "find . -name x -delete",
            "find . -exec rm {} +",
            "make check",
            "python3 -c 'print(1)'",
            "sed -i s/a/b/ docs/SPEC.md",
            "FOO=1 git log",
            "",
            # found by the reviewer on its own hook (#044): clusters, abbreviations, other options
            "sort -ro out docs/STATUS.md",
            "sort -nro out docs/STATUS.md",
            "sort --out=f docs/STATUS.md",
            "sort --compress-p=sh docs/STATUS.md",
            "rg --hostname-bin=sh x",
            "git grep --open-files-in=sh x",
            "git grep -nO x",
            "git diff --outp=f",
            "find . -fprintf out '%p'",
            "tail -f docs/STATUS.md",
            "tail -fn5 docs/STATUS.md",
            "tail --foll docs/STATUS.md",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.check(command), "deny")

    def test_denies_chaining_redirection_and_substitution(self) -> None:
        for command in (
            "git log; rm x",
            "git diff > out.patch",
            "cat docs/SPEC.md >> notes.md",
            "git log & rm x",
            "ls && touch x",
            "git log | sh",
            "cat $(echo x)",
            "cat `echo x`",
            "git log\nrm x",
            "(cd backend; ls)",
            "cat 'unterminated",
            # a `#` mid-word is literal to bash, so what follows it must still be checked
            "cat docs/SPEC.md#; touch /tmp/x",
            "git log x#>out.txt",
            "git log a#&& touch y",
            # expansion after the check (#044 re-review): ANSI-C quotes, variables, braces, globs
            "cat $'\\'' x; touch /tmp/p #'",
            "find . -${x}exec touch /tmp/p {} +",
            "find . -$'exec' touch /tmp/p {} +",
            "git log --o{utput,utput}=/tmp/p",
            "sort --out$@put=/tmp/p f",
            "rg --p{re,re}=sh x",
            "git grep -$'\\x4f'\"touch /tmp/p;\" x",
            "tail --fol$@low x",
            'cat "$HOME"',
            "cat docs\\ x",
            "find . -exe? x",
            "ls docs/*.md",
            # a quoted separator is an argument to bash, not a pipe (#044 third review)
            "find docs '|' cat -delete",
            "rg x docs '|' cat --pre=rm",
            'ls "&&" cat -exec x',
            "sort a '||' cat -o out",
            "cat \"a\"'b'",
            "diff -l a b",
            "diff --pag a b",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.check(command), "deny")

    def test_fails_closed_on_bad_input(self) -> None:
        result = subprocess.run(
            [sys.executable, str(HOOKS / "readonly_bash.py")],
            input="not json",
            capture_output=True,
            text=True,
            check=False,
        )
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")

    def test_ignores_other_tools(self) -> None:
        self.assertIsNone(decision("readonly_bash.py", "Read", {"file_path": "/repo/x"}))


class TurnGateTest(unittest.TestCase):
    """Runs the gate against a throwaway git repo. check-quick is only reached with code changes."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.session = f"test-{os.getpid()}-{id(self)}"
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "PROMPT_LOG.md").write_text("# Prompt Log\n")
        for args in (
            ["init", "-q"],
            ["add", "."],
            ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init"],
        ):
            subprocess.run(["git", *args], cwd=self.repo, check=True)

    def tearDown(self) -> None:
        (Path(tempfile.gettempdir()) / "devbox-claude-hooks" / f"{self.session}.json").unlink(
            missing_ok=True
        )
        self.tmp.cleanup()

    def gate(self, event: str, **fields: Any) -> dict[str, Any] | None:
        payload = {"hook_event_name": event, "session_id": self.session, **fields}
        return run_hook("turn_gate.py", payload, cwd=self.repo)

    def log_prompt(self) -> None:
        with (self.repo / "docs" / "PROMPT_LOG.md").open("a") as log:
            log.write("\n## #001 — entry\n")

    def test_blocks_once_when_the_prompt_is_not_logged(self) -> None:
        self.gate("UserPromptSubmit", prompt="please do X")
        blocked = self.gate("Stop", stop_hook_active=False)
        assert blocked is not None
        self.assertEqual(blocked["decision"], "block")
        self.assertIn("PROMPT_LOG.md", blocked["reason"])
        self.assertIsNone(self.gate("Stop", stop_hook_active=True))

    def test_lets_a_logged_prompt_stop(self) -> None:
        self.gate("UserPromptSubmit", prompt="please do X")
        self.log_prompt()
        self.assertIsNone(self.gate("Stop", stop_hook_active=False))

    def test_agent_messages_keep_the_owners_turn(self) -> None:
        for message in (  # the three openings observed in real payloads
            'Another Claude session sent a message:\n<agent-message from="a1">\nreport',
            '<agent-message from="a1">\n[Subagent hand-back] report\n</agent-message>',
            "<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>",
        ):
            with self.subTest(message=message[:20]):
                self.gate("UserPromptSubmit", prompt="please do X")
                self.log_prompt()
                self.gate("UserPromptSubmit", prompt=message)
                self.assertIsNone(self.gate("Stop", stop_hook_active=False))

    def test_agent_messages_do_not_excuse_an_unlogged_prompt(self) -> None:
        self.gate("UserPromptSubmit", prompt="please do X")
        self.gate("UserPromptSubmit", prompt="Another Claude session sent a message: done")
        blocked = self.gate("Stop", stop_hook_active=False)
        assert blocked is not None
        self.assertIn("PROMPT_LOG.md", blocked["reason"])

    def test_an_owner_prompt_quoting_an_agent_message_is_still_logged(self) -> None:
        self.gate("UserPromptSubmit", prompt="why did this fail? <task-notification>...")
        self.assertIsNotNone(self.gate("Stop", stop_hook_active=False))

    def test_only_the_exact_openings_skip_the_gate(self) -> None:
        for prompt in (
            "<task-notification> pasted, now please fix it",
            "Another Claude session sent a message about X, what do you think?",
            "<agent-message> fix this",
        ):
            with self.subTest(prompt=prompt):
                self.gate("UserPromptSubmit", prompt=prompt)
                self.assertIsNotNone(self.gate("Stop", stop_hook_active=False))

    def test_off_record_prompts_need_no_log(self) -> None:
        for prompt in ("[off] how are you?", "log off", "log on"):
            with self.subTest(prompt=prompt):
                self.gate("UserPromptSubmit", prompt=prompt)
                self.assertIsNone(self.gate("Stop", stop_hook_active=False))

    def test_log_off_lasts_until_log_on_or_a_new_session(self) -> None:
        self.gate("UserPromptSubmit", prompt="log off")
        self.gate("UserPromptSubmit", prompt="chit-chat")
        self.assertIsNone(self.gate("Stop", stop_hook_active=False))
        self.gate("SessionStart", source="compact")
        self.gate("UserPromptSubmit", prompt="work")
        self.assertIsNotNone(self.gate("Stop", stop_hook_active=False))

    def test_off_record_work_must_still_be_logged(self) -> None:
        self.gate("UserPromptSubmit", prompt="[off] quick fix")
        (self.repo / "fix.py").write_text("x = 1\n")
        blocked = self.gate("Stop", stop_hook_active=False)
        assert blocked is not None
        self.assertIn("PROMPT_LOG.md", blocked["reason"])

    def log_turn_at(self, when: datetime, with_date: bool = False) -> None:
        stamp = when.strftime("%Y-%m-%d %H:%M" if with_date else "%H:%M")
        with (self.repo / "docs" / "PROMPT_LOG.md").open("a") as log:
            log.write(f"\n### Turn 1 — {stamp} CET — a turn\n")

    def test_warns_when_the_newest_turn_is_in_the_future(self) -> None:
        for with_date in (False, True):
            with self.subTest(with_date=with_date):
                self.gate("UserPromptSubmit", prompt="please do X")
                self.log_turn_at(datetime.now() + timedelta(hours=2), with_date)
                result = self.gate("Stop", stop_hook_active=False)
                assert result is not None
                self.assertNotIn("decision", result)
                self.assertIn("later than now", result["systemMessage"])

    def test_no_time_warning_for_a_turn_in_the_past(self) -> None:
        for with_date in (False, True):
            with self.subTest(with_date=with_date):
                self.gate("UserPromptSubmit", prompt="please do X")
                self.log_turn_at(datetime.now() - timedelta(hours=2), with_date)
                self.assertIsNone(self.gate("Stop", stop_hook_active=False))

    def test_a_turn_just_before_midnight_counts_as_yesterday(self) -> None:
        gate = load_hook("turn_gate")
        log = "### Turn 3 — 23:50 CET — late\n"
        self.assertFalse(gate.newest_turn_is_in_the_future(log, datetime(2026, 12, 29, 0, 5)))
        self.assertTrue(gate.newest_turn_is_in_the_future(log, datetime(2026, 12, 29, 23, 45)))

    def test_turn_headings_without_a_clock_time_are_not_checked(self) -> None:
        gate = load_hook("turn_gate")
        log = "### Turn 1 — 09:00 CET — a\n### Turn 2 — by 23:59 CET (logged later) — b\n"
        self.assertFalse(gate.newest_turn_is_in_the_future(log, datetime(2026, 12, 29, 12, 0)))

    def test_docs_only_changes_skip_check_quick(self) -> None:
        self.gate("UserPromptSubmit", prompt="edit the docs")
        self.log_prompt()
        (self.repo / "docs" / "NOTES.md").write_text("notes\n")
        self.assertIsNone(self.gate("Stop", stop_hook_active=False))


def load_hook(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BashGuardStressTest(unittest.TestCase):
    """A hook killed at its 10 s timeout lets the command run, and in #054 three regexes of
    `bash_guard.py` could be pushed past it, each found by the reviewer and not by a test. Every
    rule is fed long runs built from its own words (read from its patterns), and from 18 generic
    ones, up to the longest command it still checks; each run must finish quickly."""

    WORDS = (
        "git", "sh", "bash", "-C", "-c", "-o", "--a", "--git-dir", "$(", "'", '"', "\\", "`",
        "(", ";", "push", "merge", "x",
    )  # fmt: skip
    LIMIT_SECONDS = 2.0

    def setUp(self) -> None:
        self.guard = load_hook("bash_guard")
        self.guard.current_branch = lambda: "feature"  # `git merge` reads the branch: no process
        self.length = self.guard.MAX_COMMAND_LENGTH - 10

    def decide_within_limit(self, command: str) -> None:
        def expire(_signal: int, _frame: object) -> None:
            raise TimeoutError(f"no verdict in {self.LIMIT_SECONDS} s for {command[:40]!r}...")

        previous = signal.signal(signal.SIGALRM, expire)
        signal.setitimer(signal.ITIMER_REAL, self.LIMIT_SECONDS)
        try:
            self.guard.decide(command)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)

    def run_of(self, unit: str) -> str:
        run: str = unit * (self.length // len(unit) + 1)
        return run[: self.length]

    def test_a_long_run_of_one_word_is_checked_in_time(self) -> None:
        for word in self.WORDS:
            with self.subTest(word=word):
                self.decide_within_limit(self.run_of(f"{word} "))

    def rules_words(self) -> list[tuple[str, list[str]]]:
        """The literal words of each rule, read from its own patterns, in order."""
        rules = [*self.guard.DENY, *self.guard.ASK, self.guard.GIT_MERGE, self.guard.GIT_ALIAS_ASK]
        found: list[tuple[str, list[str]]] = []
        for rule in rules:
            words: list[str] = []
            for step in rule.steps:
                text = re.sub(r"\(\?(?:<?[=!][^)]*\)|i:|:)", "", step.pattern)
                text = re.sub(r"\\s[+*]?|\\[A-Za-z]", " ", text)
                text = re.sub(r"\\(.)", r"\1", text)
                words += re.findall(r"[-+]*[A-Za-z][\w.+-]*", text)
            found.append((rule.reason or rule.steps[-1].pattern, words))
        return found

    def test_every_rule_is_checked_in_time_on_runs_of_its_own_words(self) -> None:
        """A rule is slow on its words in order (`docker compose down` repeated), on each word,
        and on each neighbouring pair. Taken from the patterns, so a new rule is covered."""
        runs = 0
        for name, words in self.rules_words():
            units = {" ".join(words[:end]) for end in range(1, len(words) + 1)}
            units |= {" ".join(words[i : i + 2]) for i in range(len(words))}
            units |= {word for word in words}
            for unit in sorted(units):
                with self.subTest(rule=name[:40], unit=unit[:40]):
                    self.decide_within_limit(self.run_of(f"{unit} "))
                    runs += 1
        self.assertGreater(runs, 100)  # the extraction found the rules' words

    def test_a_long_run_of_two_words_is_checked_in_time(self) -> None:
        for first in self.WORDS:
            for second in self.WORDS:
                with self.subTest(first=first, second=second):
                    self.decide_within_limit(self.run_of(f"{first} {second} "))

    def test_the_time_limit_catches_a_slow_rule(self) -> None:
        """The harness itself: a rule that loops must fail the test, not hang it."""
        self.guard.decide = lambda _command: time.sleep(5)
        try:
            self.decide_within_limit("x")
        except TimeoutError:
            return
        self.fail("a rule that takes 5 s passed a 2 s limit")


class FormatFileTest(unittest.TestCase):
    """Which formatter runs, and from where, for the file the agent just changed."""

    def setUp(self) -> None:
        self.root = Path("/repo")
        self.commands_for = load_hook("format_file").commands_for

    def plan(self, relative: str) -> tuple[Path, list[list[str]]] | None:
        result: tuple[Path, list[list[str]]] | None = self.commands_for(
            self.root / relative, self.root
        )
        return result

    def test_frontend_file_goes_to_prettier(self) -> None:
        plan = self.plan("frontend/src/App.vue")
        assert plan is not None
        self.assertEqual(plan[0], self.root / "frontend")
        self.assertEqual(plan[1][0][:2], ["npx", "prettier"])

    def test_backend_python_runs_ruff_in_backend(self) -> None:
        plan = self.plan("backend/app/main.py")
        assert plan is not None
        ruff = ["uv", "run", "--locked", "ruff"]
        path = str(self.root / "backend/app/main.py")
        self.assertEqual(plan[0], self.root / "backend")
        self.assertEqual(
            plan[1],
            [
                [*ruff, "check", "--force-exclude", "--select", "I", "--fix", "--quiet", path],
                [*ruff, "format", "--force-exclude", "--quiet", path],
            ],
        )

    def test_tool_python_runs_backend_ruff_from_repo_root(self) -> None:
        ruff = ["uv", "run", "--locked", "--project", "backend", "ruff"]
        for relative in ("scripts/check_spec.py", ".claude/hooks/turn_gate.py", "scripts/a/b.py"):
            with self.subTest(relative):
                plan = self.plan(relative)
                assert plan is not None
                path = str(self.root / relative)
                self.assertEqual(plan[0], self.root)
                self.assertEqual(
                    plan[1],
                    [
                        [
                            *ruff,
                            "check",
                            "--force-exclude",
                            "--select",
                            "I",
                            "--fix",
                            "--quiet",
                            path,
                        ],
                        [*ruff, "format", "--force-exclude", "--quiet", path],
                    ],
                )

    def test_other_files_are_left_alone(self) -> None:
        for relative in (
            "scripts/secret-scan.sh",
            ".claude/settings.json",
            ".claude/agents/reviewer.md",
            "docs/SPEC.md",
            "tools.py",
            "backend/pyproject.toml",
        ):
            with self.subTest(relative):
                self.assertIsNone(self.plan(relative))

    def test_path_outside_the_repo_is_left_alone(self) -> None:
        self.assertIsNone(self.commands_for(Path("/elsewhere/scripts/x.py"), self.root))


if __name__ == "__main__":
    unittest.main()
