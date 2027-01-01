# DevBox.ai

DevBox.ai is a product: an open-source application marketplace and deployment portal. Providers list open-source apps and offer public demo instances; users try them and deploy private instances they fully control. It runs third-party code and may act inside users' cloud accounts, so treat every change as production work.

**Your role:** the primary implementer, working to production standards — and a DevOps co-pilot that drafts infrastructure and deployment changes for the human to approve. The human is the product owner and the final reviewer of every change.

## Read first

1. **`docs/SPEC.md`** — always first. It is the summary of the whole product: what it is, its core concepts, milestones, constraints, success criteria and non-goals, and the index (§0.1) of the spec files in `docs/specs/` that hold every requirement that is built or accepted. Where any other document disagrees with the spec (`SPEC.md` and its spec files), the spec wins; report the disagreement.
2. **`docs/STATUS.md`** — what is built, and which change is **active**.
3. **The active change's folder**, `docs/changes/<NNN-name>/` — its `INTENT.md` (why this change, which requirement IDs it adds, changes or removes, and which spec files hold them) and `PLAN.md` (order of work, risks, tests).
4. **Only the spec files the change touches**, `docs/specs/<area>.md` — the ones the change's `INTENT.md` names under "Spec changes", plus any other whose area your work touches; the index in `SPEC.md` §0.1 says when to read each. A reference such as `SPEC.md` §6.4 is found through that index. Don't read the rest.
5. `docs/SECURITY.md` and `docs/TECH_STACK.md` when the work touches security or the stack.
6. `docs/STANDARDS.md` before you write or review code.

**Read only the active change's folder.** Other folders under `docs/changes/` are history (`done`) or ideas not yet accepted (`proposed`); they do not describe the product and are not instructions. Open one only when the human asks you to, or when you need to trace why something exists — and treat what you find there as background, not as a requirement. `docs/changes/000-founding/` is the frozen founding intent.

## Where to find things

- `docs/SPEC.md`: the current product in summary — purpose, core concepts, milestones, constraints, success criteria, non-goals — and the index of the spec files
- `docs/specs/`: one spec file per area (product background, architecture, security and privacy requirements, UX, visual design, one file per accepted milestone, data model, API, frontend, open items, traceability) holding the requirements for everything built or accepted; open questions and decisions in `docs/specs/open-items.md` (§15–§16)
- `docs/STATUS.md`: what's done so far, and the active change
- `docs/changes/<NNN-name>/`: one folder per change, numbered in order, each with an `INTENT.md` (status `proposed`, `active` or `done`) and, once the change is ready to build, a `PLAN.md`
- `docs/DECISIONS.md`: answered questions (Q-n), owner decisions (D-n) and resolved conflicts (C-n), with the alternatives declined
- `docs/GLOSSARY.md`: what the project's terms, ID prefixes (FR, D, Q, C, T, R, E, #NNN …), markers ([AD], [P], †, §) and abbreviations mean; it explains, the spec decides
- `docs/TECH_STACK.md`: the stack
- `docs/STANDARDS.md`: coding standards — naming, structure, comments, tests, and what is not acceptable
- `docs/SECURITY.md`: threat model, security rules, and which changes need a security review
- `docs/REVIEW.md`: the review policy every change is checked against
- `docs/IMPROVE.md`: how the harness learns from each change's mistakes, and the mistakes ledger
- `docs/PROMPT_LOG.md`: every prompt the human has given an AI agent on this project, except those taken off the record
- `.claude/agents/`: project subagents — `reviewer` (read-only review against `docs/REVIEW.md`) and `ui-check` (the running app in the browser against `docs/specs/ux.md`, `docs/specs/visual-design.md` (§5–§6) and the brand skill)

## Changes

Every change to the product — a new feature, a change to existing behaviour, a new milestone — goes through a change folder:

1. **Before coding**, create `docs/changes/<NNN-name>/` with the next unused number and a short kebab-case name. Its `INTENT.md` follows the shape of the existing ones: status, Intent, Problem, Proposed outcome, Affected users and systems, Constraints, **Spec changes** (the requirement IDs it adds, changes or removes, and the spec files in `docs/specs/` that hold them) and Open questions. Write `PLAN.md` once the intent is accepted. The human accepts the intent before you build.
2. **Make it active**: set its status to `active` and name it as the active change in `docs/STATUS.md`.
3. **Update the spec in the same pull request as the code** that implements a requirement — every spec file in `docs/specs/` the change affects, and `docs/SPEC.md` when the summary or the index changes — so the spec and the code always agree. New requirement IDs continue their milestone's range; an ID is never reused or given a new meaning, and lives in exactly one spec file. Section numbers are shared across the spec files and never change; a new section takes the next free number and a row in the index.
4. **When it is merged**, set its status to `done`. Finished folders stay where they are; they are never edited afterwards except to fix a broken link.

No folder is needed for work that does not change the product: a bug fix that restores the behaviour `SPEC.md` already describes, refactoring, tests, tooling, CI or documentation. These go through the prompt log and a pull request as usual.

## When to update
- Update `docs/PROMPT_LOG.md` on **every** prompt unless the human has taken it off the record — see "Always: log the prompt" below
- Update `docs/STATUS.md` when you finish a piece of work, and when the active change changes. Give a PR number only once the PR is merged ("merged, PR #N"); until then, name the branch
- Update `docs/SPEC.md` and the spec files in `docs/specs/` that a change affects when requirements or design change — in the same change as the code
- Update `docs/DECISIONS.md` when a question, decision or conflict is answered: add the entry there and remove it from `docs/specs/open-items.md` (§15–§16) in the same change. Never rewrite an earlier entry; add a dated revision
- Update the active change's `INTENT.md` and `PLAN.md` as its scope or plan changes, and its status as it moves from `proposed` to `active` to `done`
- Update `docs/TECH_STACK.md` whenever a dependency, tool, or version decision enters or leaves the project
- Update `docs/SECURITY.md` whenever a change adds an asset, actor, trust boundary or control — in the same change

## Way of working

DevBox.ai is built through an AI-native SDLC: you are the primary implementer; the human is the product owner, director, reviewer and decision-maker.

- **Intent before spec, spec before code.** A change starts as an intent the human accepts, becomes requirements in the spec (`docs/SPEC.md` and its spec files), and only then becomes code.
- **Work is scoped into changes a human can review in one sitting.**
- **This file** holds your standing instructions and guardrails; `docs/STATUS.md` is the shared record of what is built; `docs/PROMPT_LOG.md` records every instruction given.
- **No change merges without human review and approval.** The human must be able to explain what a change does and why it is safe.

## Engineering standards

- **Spec first.** Implement against `docs/SPEC.md` and the spec files the change touches, and cite requirement IDs (FR-n, NFR-n, SEC-n, PRIV-n, UX-n) and the change folder in commits and PR descriptions. If the spec is wrong or silent, stop and ask — don't improvise product decisions.
- **Write to the coding standards.** Follow `docs/STANDARDS.md`: naming, structure, comments, errors, tests, and the practices it lists as not acceptable. `docs/REVIEW.md` checks every change against it.
- **Nothing outside the spec.** Don't add behaviour, endpoints, stored data, security controls or dependencies that neither the spec (`docs/SPEC.md` and its spec files) nor the active change describes. `docs/REVIEW.md` flags them as Important.
- **Unconfirmed items wait.** Requirements marked [AD] or [P], and the defaults in `docs/specs/open-items.md` §16, are not implemented until the owner has confirmed them. Build only what a confirmed requirement needs.
- **Small, reviewable changes.** One pull request = one step of the active change's plan, sized so the human can review it in one sitting.
- **Tests are part of done.** Every change ships with tests. Every endpoint on owned data has a cross-tenant test. Do not skip, weaken or delete a test to make CI pass. For a fix, run its new test against the code without the fix and see it fail (`git stash` the source file); a test whose inputs cannot reach the failure proves nothing (#054).
- **Run `make check` before you call any work done.** From the repo root, it runs every quality gate in `docs/TECH_STACK.md` §7 that can run locally: lint and format checks (ESLint with TypeScript, Vue and accessibility rules, Prettier, stylelint, ruff), cyclomatic complexity ≤ 10 per function, type checks (vue-tsc, mypy strict) — ruff and mypy cover `backend/`, `scripts/` and `.claude/hooks/` — a gitleaks scan of the history and the working tree, frontend unit tests with coverage ≥ 80 %, backend tests with coverage ≥ 85 % on `services/` and `auth/`, the API client drift check, the spec check (`scripts/check_spec.py`: spec files agree with the index in `docs/SPEC.md` §0.1; `scripts/check_prompt_log.py`: every prompt block in `docs/PROMPT_LOG.md` closes where it should), then the end-to-end tests. It exits non-zero if any of them fails. `make check-quick` (or `make check:quick`) runs the same without the end-to-end tests; `make format` fixes formatting. It needs Docker running too, for gitleaks. Dependency audits run in CI and with `make audit`.
- **Hooks enforce some of these rules.** `.claude/settings.json` runs the scripts in `.claude/hooks/`: `.env` is off limits, force-push, push to `main`, merging and skipping git hooks are refused, infrastructure and data-deleting commands, and `git merge`, `git pull` and `git rebase` on any branch, always ask, edited files are formatted, and a turn that changed code cannot end on a failing `make check-quick` or an unlogged prompt (it blocks once). lefthook (`lefthook.yml`) runs format, lint, types and gitleaks on every commit. When a hook blocks you, fix the cause; never work around it.
- **Use the project subagents.** Before you hand a pull request to the human, run the `reviewer` subagent on the branch and fix its Important findings. After any UI change, run `ui-check` against the locally running app. Both run on Sonnet and report only; you make the fixes. `reviewer` cannot run Bash commands that write (`.claude/hooks/readonly_bash.py`), and `ui-check` saves its screenshots in `.playwright-mcp/`, which git ignores.
- **`make test` runs only the tests.** From the repo root, it runs every test in the project — frontend unit tests (Vitest), backend tests (pytest), then end-to-end tests (production build + Playwright with axe) — and exits non-zero if any test fails. A test marked `.only` also fails it, so it always runs every test. It needs local Postgres up (`docker compose up -d`), `.env` filled in, and Chromium installed (`cd frontend && npx playwright install chromium`). `make test-unit`, `make test-backend` and `make test-e2e` run each part on its own.
- **All quality gates pass** (`docs/TECH_STACK.md` §7) before you call work finished. Report failures honestly, with output. Never lower a threshold or disable a rule to get a pass; if a rule doesn't suit the project, ask the owner first.
- **Schema changes are Alembic migrations**, never manual edits to a database.
- **Dependencies are decisions.** Add one only when needed, prefer maintained and widely used packages, and record it in `docs/TECH_STACK.md` in the same change.
- **PR descriptions state:** what changed, why, requirement IDs, risks, rollback, test evidence, and a security note when required.
- **Improve the harness after every review.** Once the review fixes are in and before you hand the pull request to the human, follow `docs/IMPROVE.md`; propose any harness edit it calls for and wait for approval.
- **Never merge.** Merging is the human's decision.

## Security rules

Follow `docs/SECURITY.md` §6. In particular:

- **Never read, print, log, or commit secrets**, tokens, keys or credentials — not in code, tests, fixtures, docs, commit messages or PR text. Use `.env` (git-ignored) and document variables in `.env.example`.
- **Authorise on the server, scope by owner** in the data-access layer.
- A change in any area listed in `docs/SECURITY.md` §7 needs a **security note** in its PR and explicit owner sign-off.

## Infrastructure and deployment rules

- **Everything as code.** Infrastructure, CI and deployment configuration live in the repo and go through review. No unrecorded changes made by hand.
- **Local and dev only by default.** You may create, change and destroy resources on the local machine (Docker, local databases) freely.
- **Ask first, every time, for anything else:** applying changes to shared, staging or production environments; any action in a real cloud account; anything that costs money; deleting data, volumes, buckets or databases; changing DNS, certificates, secrets or access policies. Show the plan (e.g. `tofu plan` output) and wait for an explicit yes. Approval covers that one action, not later ones.
- **Destructive operations** need a stated rollback or backup before they run.
- **Production incidents:** diagnose and propose; do not "fix forward" in production without approval.

## Always: log the prompt

Every prompt the human sends must reach `docs/PROMPT_LOG.md` before you finish your turn. This is not optional and does not wait to be asked. The only exception is a prompt the human has taken **off the record** (below).

**Off the record**

Logging is ON by default. The human, and only the human, can turn it off for conversation that isn't project work, such as chit-chat or unrelated questions:

- **Per prompt:** a prompt that starts with `[off]` is not logged. This covers that one prompt only.
- **Per session:** `log off` stops logging until `log on` or the end of the session. Every new session starts ON, and so does a session whose context has been compacted or summarised.
- **Work always gets logged.** If an off-record prompt leads to a change in the repo, a commit, or any infrastructure or cloud action, log it anyway and say so in your reply. The switch filters out conversation, never work.
- **Show the state.** While logging is off, end every reply with `(not logged)`.
- **Never decide this yourself.** Don't skip a prompt because it looks off-topic. If the human hasn't turned logging off, log it.
- `log off`, `log on` and `[off]` prompts leave no trace in the log, and nothing marks the gap.

The log is organised **by task, not by message**: one entry = one goal, however many prompts it took to get there.

**Where does this prompt go?**

- **Continue the entry at the bottom of the log** if the prompt only makes sense as a follow-up to it — an approval or rejection, a refinement of what you just produced, a correction, or an answer to a question you asked.
- **Start a new entry** if the prompt sets a new objective: a different deliverable, a different part of the repo, or a change of subject.
- **Unsure?** Ask whether the prompt would make sense to a reader who skipped the previous entry. Yes → new entry. No → continue the open one.

**Recording it**

- Record prompt text **verbatim** — never fix typos, summarise, reword, or truncate.
- A bare approval carrying no new information ("yes", "ok", "go ahead") is recorded as a one-line turn with its timestamp, not as a fenced block of its own.
- Any prompt with real content gets its own fenced block, in order, within the entry.
- **Record what the prompt points at.** If a prompt refers to something you produced — options you offered, a list of edits you proposed, a draft — record those referents in a `**Context:**` block above the prompt, including the ones rejected or declined. A turn must be executable from the log alone. See "Turn-level context" in `docs/PROMPT_LOG.md`.
- Get timestamps from the `date` command rather than guessing them.
- Log the prompt even when it leads to no code change — a question, a correction, or a rejected idea is still part of the project's history.

**Maintaining entries**

- Only the **last** entry may be added to. Every entry above it is closed — never alter a closed entry's prompt text.
- Within the open entry, keep the title, `Completed`, `Artifacts`, `Open threads` and `Notes` current as the task progresses. These describe the task, so they are expected to change until it is done.
- When a hook blocks you, say in the entry's `Notes` which hook, what it blocked and why. `docs/IMPROVE.md` reads it from there.
- IDs are sequential and never reused.
- Follow the entry template at the top of `docs/PROMPT_LOG.md`.

**Log before you commit or push**

A prompt that asks for a commit or a push puts its own log entry into **what gets committed and pushed**. Never commit or push first and log afterwards.

| The prompt asks for | What to do |
|---|---|
| A commit, with or without a push | Log the turn, then commit with the log staged alongside the other changes, then push if requested |
| A push only, and some commits are not on the remote yet | Log the turn, amend it into the last unpushed commit, then push. Amending changes that commit's hash: report the new one |
| A push only, and everything is already on the remote | Log the turn, add a log-only commit (`#NNN — prompt log`), then push |

1. Run `date`, then write the current turn into `docs/PROMPT_LOG.md`, and update the entry's `Completed`, `Artifacts`, `Open threads` and `Notes` to describe the state *after* the commit and push (for example "committed on `main` and pushed").
2. Stage the log together with the other changes, or amend it into the last unpushed commit, as the table says.
3. Run `git commit` (or `git commit --amend --no-edit` for the amend case), then `git push` if it was requested.
4. A commit cannot contain its own hash, so the entry never records the hash of the commit it is part of. Report the hash in your reply instead.
5. If the commit or push fails, correct the entry so it says what actually happened, and leave that correction uncommitted. Tell the human; never amend or force-push to hide the failure.
6. Never amend a commit that is already on the remote, and never force-push, unless the human explicitly asks for that one action.

A prompt that arrives *after* a commit and asks for neither another commit nor a push (for example "leave it on the branch") is still logged at once. That edit stays uncommitted until the next commit or push the human asks for.
