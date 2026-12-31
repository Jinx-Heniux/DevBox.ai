"""Tests for the coding-agent hooks. Run: python3 -m unittest discover -s .claude/hooks

Each hook runs as Claude Code runs it: a subprocess fed the hook's JSON input on stdin.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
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
