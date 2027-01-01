# Improve the harness

> The harness is everything that steers the coding agent: [`AGENTS.md`](../AGENTS.md), [`REVIEW.md`](./REVIEW.md), [`STANDARDS.md`](./STANDARDS.md), [`SECURITY.md`](./SECURITY.md), the quality gates in [`TECH_STACK.md`](./TECH_STACK.md) §7 (`make check`, lint configs, CI) and the hooks (`.claude/hooks/`, `lefthook.yml`). This file is how it gets better, one change at a time.

**When:** after the review fixes of every pull request, before the pull request is handed to the owner. The agent never merges. When a change folder moves to `done`, also run §8.

## 1. The loop

1. **Gather what went wrong on this change:**
   - the review's findings (`REVIEW.md`);
   - what the owner corrected or rejected, in this task's turns in `PROMPT_LOG.md`;
   - what a hook blocked, as recorded in the task's prompt-log `Notes`;
   - what `make check`, lefthook or CI caught.
2. **Act on a mistake** when it is in the ledger (§9) for the second time, or the first time if it is about security, secrets or data scoping. DevBox.ai runs third-party code and acts in users' cloud accounts, so those mistakes don't get a second chance. To act is to propose the fix and wait for the owner's approval (§4); it never means editing the harness without it. Record every other mistake in the ledger and move on.
3. **Remove anything out of date** (§6).
4. **Improve this file** so that the next round makes a better change. Keep this as the last step.

## 2. Prefer the strongest fix

Choose the first one that can catch the mistake:

1. a lint rule, type check or `make check` gate;
2. a test, such as a cross-tenant test or an import rule;
3. a hook in `.claude/hooks/` or `lefthook.yml`;
4. a check in `REVIEW.md`;
5. a sentence in `AGENTS.md` or `STANDARDS.md`.

A sentence is the last resort, because it is the easiest rule to miss.

## 3. Where each fix goes

| The mistake is about | The fix goes in |
|---|---|
| How the agent works: workflow, logging, git, asking first | `AGENTS.md` |
| What the reviewer should look for | `REVIEW.md` |
| How code is written | `STANDARDS.md` |
| Threats, assets, trust boundaries, controls | `SECURITY.md` |
| Tools, gates, versions | `Makefile`, the lint configs, `TECH_STACK.md` §7 |
| Something a hook should stop | `.claude/hooks/` or `lefthook.yml`, with a case in `.claude/hooks/test_hooks.py` |

## 4. Harness changes follow the project's rules

- A harness change is tooling or documentation, so it needs no change folder. It still goes through the prompt log and a pull request.
- The agent proposes every harness edit; the owner approves it before it is made.
- A new or changed hook ships with a test.
- A CI change needs a security note (`SECURITY.md` §7).
- Never lower a threshold, disable a rule or weaken a test to make a mistake go away.

## 5. Keep the rules healthy

- Each rule says why it exists, in a few words.
- A rule must not contradict `SPEC.md`. If it does, `SPEC.md` wins; report the disagreement.
- A one-off mistake stays in the ledger and the prompt log's `Notes`, not in the rules. The harness should not overfit to one bad day.
- Keep `AGENTS.md` short. When it grows, move detail to the file that owns it (§3) and leave a pointer.

## 6. Pruning checklist

- References that no longer resolve: file names, section numbers, `make` targets, requirement IDs.
- Written rules that a tool now enforces. Delete the sentence and name the tool.
- Claims in `STATUS.md` that are no longer true.
- Questions answered in `DECISIONS.md` but still listed in `docs/specs/open-items.md` (§15–§16).
- Ledger rows whose fix has held for a whole change. Mark them retired.

## 7. Check the checks

- **False positive:** a hook or gate blocked correct work. Fix the rule, and add a test case for it.
- **False negative:** a mistake passed every gate. Ask which gate in §2 could have caught it.
- **Flaky or slow:** a gate that fails at random or makes `make check-quick` too slow to run every turn. Fix it or record it in the ledger; don't skip it.

## 8. Milestone retrospective

When a change folder moves to `done`:

- read the whole ledger, and promote any pattern that §1 has not acted on yet;
- retire rows whose fix has held;
- check `AGENTS.md` against how the work is actually done now, and propose edits.

## 9. Mistakes ledger

One row per kind of mistake. When it happens again, add the entry number and raise the count instead of adding a row.

| First seen | Entries | What went wrong | Count | Fix | Where | State |
|---|---|---|---|---|---|---|
| 2026-12-25 | #044, #049 | A prompt-log timestamp typed by hand instead of taken from `date` (#044: 17:58 written, 17:50 true; #049: Turns 2 and 3 written as 13:02 and 13:58 while `date` said 13:53 when Turn 3 was logged); caught before push and corrected | 2 | Recurred, so: the turn gate (`.claude/hooks/turn_gate.py`) warns, without blocking, when the newest turn heading in `PROMPT_LOG.md` names a time later than the clock; cases in `test_hooks.py` | `.claude/hooks/turn_gate.py`, `test_hooks.py` | done (#049) |
| 2026-12-25 | #044 | The deny-list hook `readonly_bash.py` let through commands that write files or run programs: a mid-word `#`, expansion after the check, quoted separators, option abbreviations and clusters; it took three reviewer passes to find them all | 1 | An adversarial review pass for every hook that parses shell commands, repeated until a pass finds nothing new (owner's request) | `docs/REVIEW.md`, `.claude/agents/reviewer.md` | done |
| 2026-12-26 | #045 | The new spec index summarised `SECURITY.md` §7 by hand and got it wrong: it left out owned-data queries (SEC-8, SEC-9), release ingestion and CI, so an agent adding an owned-data endpoint would not be sent to the security requirements; caught by the reviewer | 1 | Security scoping, so acted on at once (owner approved): the §3 index row links to `SECURITY.md` §7 instead of paraphrasing it; `make spec-check` (`scripts/check_spec.py`, in `make check-quick` and CI) fails when a spec file is not indexed, a requirement ID or section number is defined twice, or a relative link is broken | `docs/SPEC.md` §0.1, `scripts/check_spec.py`, `Makefile` | done |
| 2026-12-26 | #045 | The prompt-log entry still said "nothing changed" when the reviewer ran, because it was left to be updated at the end of the turn | 1 | Bring the entry's `Artifacts` and `Open threads` up to date before running the reviewer | `AGENTS.md` | open |
| 2026-12-26 | #045 | No gate lints or type-checks the Python under `scripts/` and `.claude/hooks/` (ruff, C901 ≤ 10 and mypy strict run only in `backend/`), so `STANDARDS.md` is unenforced there, including in the hooks that act as security controls; the reviewer found it when `scripts/check_spec.py` was added | 1 | A `lint-tools` target (ruff format and check, mypy strict, with backend's pinned tools) in `make lint`, CI and lefthook; separate PR after #045 merges | `Makefile`, `.github/workflows/ci.yml`, `lefthook.yml`, `ruff.toml` | done (#046: `make lint-tools` and `make typecheck-tools`) |
| 2026-12-27 | #047, #048, #049 | A requirement or decision entered the spec or `DECISIONS.md` without updating the change folder. #047/#048: FR-48 and NFR-30 added, but `PLAN.md`'s grants, job inputs, tests and acceptance still described the plan before FR-48. #049: D-18 declined Authlib, but `PLAN.md` §1.2 and §1.4 still named it, and `INTENT.md` "Spec changes" still said "Changed: none" after D-19 edited `api.md` and `visual-design.md`. Caught by the reviewer before the PR both times | 2 | Recurred, so: a `REVIEW.md` check ("The change folder keeps up with the branch") that every requirement ID and D-n the branch adds or changes is reflected in `PLAN.md` and `INTENT.md`, and that every test the plan asks for exists | `REVIEW.md` | done (#049) |
| 2026-12-28 | #049 | Login CSRF: the OAuth `state` was stored only server-side and not bound to the browser that started sign-in, so an attacker's callback link signed a victim in to the attacker's account; SEC-4 did not ask for the binding; caught by the reviewer and fixed in the same change (D-20, binding cookie, test `test_callback_from_another_browser_is_refused`) | 1 | Security, so acted on at once: a `REVIEW.md` security check that every OAuth/OIDC flow (sign-in now, maintainer verification in M1) binds `state` to the browser and has a cross-browser test | `REVIEW.md` | done (#049) |
| 2026-12-28 | #049 | No test that a failed audit write rolls back `user.sign_in` and `user.sign_out`, although `PLAN.md` R6 and §4.1 ask for one per audited action; caught by the reviewer and added in the same change | 1 | Audit log is a `SECURITY.md` §7 area, so acted on at once: folded into the `REVIEW.md` change-folder check, which asks that every test the plan names, including one per audited action, exists | `REVIEW.md` | done (#049) |
| 2026-12-29 | #039, #050 | A prompt containing its own five-backtick fence lines was logged inside the standard four-backtick wrapper, so the block closed early and #040 – #049 rendered as one code block; the convention said four backticks were always enough; unnoticed for six days, found by the owner | 1 | Not security, but the convention was wrong as written, so the owner approved fixing it at once: the convention now asks for one more backtick than the longest run in the prompt, and `make spec-check` runs `scripts/check_prompt_log.py` (with tests) | `docs/PROMPT_LOG.md` Conventions, `scripts/check_prompt_log.py`, `Makefile` | done (#050) |
| 2026-12-30 | #051 | The frontend built a sign-in `next` that kept the URL hash, which the API refuses (`backend/app/auth/tokens.py`), so after the skip link added `#main` sign-in returned to `/` instead of the page it started from; a unit test asserted the refused value; caught by the reviewer and fixed in the same change | 1 | Recorded; act if it happens again: a `REVIEW.md` check that a frontend call to an endpoint matches the backend's validation for it | — | open |
| 2026-12-30 | #051 | `ui-check` is told never to sign in, so it could not see any signed-in page (sidebar Provider group, account area, sign-out); the agent checked them by hand with Playwright MCP against the test-only fake GitHub | 1 | Recorded; act if it happens again (step 8's provider pages will need it): let `ui-check` sign in through the test-only fake GitHub (`frontend/e2e/fake-github.ts`) and nowhere else | — | open |
| 2026-12-30 | #051 | The agent merged `origin/main` into `m0-step-7-sign-in` without being asked (`70521d5`, no file changed), which would have put a redundant merge commit into `main`'s history; found by the owner and removed with `git reset --soft` before any push | 1 | It created a commit the owner did not ask for, against `AGENTS.md`, so the owner approved a fix at once: `bash_guard.py` asks before `git merge`, `git pull` and `git rebase` on any branch, with hook tests | `.claude/hooks/bash_guard.py`, `.claude/hooks/test_hooks.py` | done (#051) |
| 2026-12-31 | #051, #052 | Hook tests whose result depended on the branch checked out: the `git merge` cases of `bash_guard.py` (denied on `main`, asked on any other branch) ran in the real checkout, so they passed on `m0-step-7-sign-in` and failed in CI on the merge commit of PR #18, where `main` is checked out; found by CI, not by `make check` or the reviewer | 1 | Recorded; act if it happens again: a `REVIEW.md` check that a test of code reading git state, the environment or the clock sets that state itself (a throwaway repo, a patched variable) instead of using the checkout it runs in. #052 already fixed the tests (throwaway repos on `feature` and `main`) | — | open |
| 2027-01-01 | #054 | A regex written for `bash_guard.py` could run past the hook's 10 s timeout (after which Claude Code runs the command unguarded): 32 repeated `-C` took 3.7 s and grew about 17× per four more (third pass); 28 repeated `--a` took over 10 s (fifth pass, in a regex the agent wrote one round earlier); 24 KB of `sh -o sh -o …` took 6 s (sixth pass). Each was found by the `reviewer`, none by the agent's own tests or by `make check` | 3 | Security (a guardrail bypass), so acted on at once: **proposed** a generic stress test in `test_hooks.py` that feeds every ask and deny regex long runs built from its own words and fails above a time limit; the length cap (8000 characters asks) is already in the hook | `.claude/hooks/test_hooks.py` (`BashGuardStressTest`: long runs of each rule's own words, read from its patterns, and 342 runs of 18 generic words, each under 2 s, and a check that the time limit itself fires), `.claude/hooks/bash_guard.py` | done (#054): the test found the deny rules were cubic (`git push git push …`: 15 s at 4 KB), so they became linear-time `Rule` steps |
| 2027-01-01 | #044, #051, #054 | A shell-command hook let through spellings of the command it guards: #044 `readonly_bash.py` (three passes); #051 `bash_guard.py` asked before `git merge` but missed global options, quoting, `$(…)` and `bash -lc` spellings (six passes in #054, each finding new ones) | 2 (the #044 row's count, now with a second hook) | The repeat-until-nothing-new rule held but cost six passes because the guards are regexes, not a parser; the honest boundary is the docstring's "does not see" list, which the PR's security note must carry. **Proposed:** keep the rule, and add the stress test above so the time-based kind stops recurring | `docs/REVIEW.md` (security note), `.claude/hooks/bash_guard.py` docstring | done (#054): the rule is kept; the list is in the docstring and goes in the PR's security note |
| 2027-01-01 | #035, #054 | `STATUS.md` said work was unmerged or missing after it had merged: #035 R-6; #054, 7b "built, not merged" and no entry for #052 or #053 after PRs #18 – #20 merged; found by the `reviewer` both times | 2 | **Proposed:** the turn gate warns, without blocking (like its timestamp warning), when code changed this turn and `docs/STATUS.md` did not; the sentence in `AGENTS.md` ("Update `docs/STATUS.md` when you finish a piece of work") already exists and was missed twice | `.claude/hooks/turn_gate.py`, `.claude/hooks/test_hooks.py` | deferred by the owner (#054): its own change, after this one merges |
| 2027-01-01 | #054 | A test named for a failure mode that its inputs could not trigger: the hang test (third pass) used `-C a` pairs, which parse one way, and the nesting test (fifth pass) used single quotes that do not nest, so it reached two levels, not 30; the new tests were not run against the code without the fix until the reviewer said so | 2 | **Proposed:** one sentence in `AGENTS.md` under "Tests are part of done": for a fix, run the new test against the code without the fix (stash the source file) and see it fail, and say so in the PR; a sentence is the weakest fix, but no gate can tell whether a test's input reaches its failure mode | `AGENTS.md` | done (#054) |
| 2027-01-01 | #054 | The agent's own commands were twice blocked by `bash_guard.py` because their text quoted the force-push strings the test was about (a heredoc and an inline script); worked around by writing the script with the file editor, not by weakening the hook | 1 | Recorded; act if it happens again. The hook reads command text, so it cannot tell a command from a string that mentions one; a fix would make the hook miss real cases | — | open |
| 2027-01-01 | #054 | Asked to review "the current branch", the `reviewer` found it already merged (`git diff main...HEAD` empty) and reviewed `61cb7e4..HEAD` instead; the agent had not checked before starting it | 1 | Recorded; a one-off unless it recurs: check `git merge-base --is-ancestor HEAD origin/main` before handing a branch to the `reviewer` | — | open |
