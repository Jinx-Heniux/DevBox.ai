# Review policy

Every change is reviewed against this policy before it merges. The reviewer reports its findings and doesn't change any code. The `reviewer` subagent (`.claude/agents/reviewer.md`) applies this policy; the owner's review still decides.

## What to read

`docs/SPEC.md` first, then the change folder the change belongs to (`docs/changes/<NNN-name>/`: its `INTENT.md` and `PLAN.md`), named in the PR description or in `docs/STATUS.md` as the active change. For a whole-project review, the active change. Then the spec files in `docs/specs/` that the change's `INTENT.md` names or that its diff touches or should touch (the index in `SPEC.md` §0.1 says which area each covers); for a whole-project review, all of them. Then `docs/STANDARDS.md`, for how the code should be written.

## Passes

Make a separate pass over every change for each of these:

- **Bugs:** the code does what it's meant to, including when something goes wrong.
- **Security:** no secrets or personal data are exposed, and nobody can do what they shouldn't.
  - **OAuth and OIDC flows bind `state` to the browser.** Every flow that sends the user to an outside provider and back (sign-in now, maintainer verification in M1) must check that the callback comes from the browser that started it, for example with a short-lived `HttpOnly` cookie matched against `state`, and must have a test that a callback from another browser is refused. Missing either is Important. Why: without it an attacker's callback link signs the victim in to the attacker's account (login CSRF, found in #049, D-20).
- **Matches the spec and the plan:** the change does what the spec (`docs/SPEC.md` and the spec files it touches) and its change folder's `PLAN.md` say, with nothing missing. If it adds or alters a requirement, the spec file that holds it is updated in the same change, and the change's `INTENT.md` lists the requirement and the file under "Spec changes". Flag a spec file missing from the index in `SPEC.md` §0.1, a requirement ID defined in more than one spec file, and a section number reused or changed.
  - **The change folder keeps up with the branch.** List every requirement ID and every decision (D-n) the branch adds or changes. Each one must be reflected in the change's `PLAN.md` (files, grants, tests, acceptance) and in its `INTENT.md` "Spec changes"; flag a plan that still describes the state before it, for example a declined library still named. Then check that every test `PLAN.md` asks for, including one per risk (R-n) and one per audited action (a forced `audit.record` failure that leaves nothing persisted, FR-13), exists in the branch. Why: requirements added without the plan, and planned tests left out, slipped past the implementer in #047, #048 and #049.
- **Follows the coding standards:** the code meets `docs/STANDARDS.md`. A departure that also falls under "Important" below (for example a secret, an unscoped query on owned data, a skipped test, or unspecced code) is Important; any other departure is a nit.
- **Nothing outside the spec:** flag any code that the spec (`docs/SPEC.md` and its spec files) does not describe. That means user-visible behaviour, an API endpoint or field, stored data (a table, column or migration), a security control, or a new dependency that neither the spec nor the change's `INTENT.md` accounts for. Helpers, tests, test fixtures, developer scripts, build and CI configuration are not flagged when they serve a specified requirement. The fix is one of two: remove the code, or update the spec file that should hold it with the owner's approval. Also flag the reverse — the spec or `docs/STATUS.md` claiming as built something the code does not do.

## Hooks that parse shell commands

A change to a hook that decides from a command's text whether it may run (`.claude/hooks/bash_guard.py`, `.claude/hooks/readonly_bash.py`, or any new hook like them) gets one more pass after the five above: an **adversarial pass**. It asks one question: which command does the hook allow that it should refuse?

- **Try every way past the check:** comments, including a `#` in the middle of a word; quotes and escapes; anything bash expands after the check (`$'...'`, `${x}`, `$@`, `$(...)`, backticks, braces, globs); separators that are quoted or unusual (`;`, `&&`, `||`, `|`, `&`, newlines); abbreviated long options and clustered short options; and an error inside the hook, which must deny the command, not let it through.
- **Report each bypass as Important**, with the exact command and what it does that the hook should have refused.
- **Confirm before fixing.** The implementer runs each reported command against the hook before fixing it, and every fix ships with a case in `.claude/hooks/test_hooks.py` that fails without it.
- **Repeat until a pass finds nothing new.** If a pass finds a bypass, run another pass after the fix.
- **State what is not covered.** The PR's security note (`SECURITY.md` §7) lists what the hook knowingly lets through.

## Important

An Important finding must be fixed before the change merges. A finding is Important if the change breaks behavior that should work, leaks data, breaks a rule in AGENTS.md, or adds code that the spec (`docs/SPEC.md` and its spec files) does not describe.

## Nits

A nit is a small point, such as style or naming, that doesn't block the merge. Report at most five per review.

## After the review

Once the findings are fixed, follow [`IMPROVE.md`](./IMPROVE.md) before the change is handed to the owner, so that what this review found is less likely to happen again.
