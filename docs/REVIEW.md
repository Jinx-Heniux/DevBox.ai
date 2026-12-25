# Review policy

Every change is reviewed against this policy before it merges. The reviewer reports its findings and doesn't change any code. The `reviewer` subagent (`.claude/agents/reviewer.md`) applies this policy; the owner's review still decides.

## What to read

`docs/SPEC.md` first, then the change folder the change belongs to (`docs/changes/<NNN-name>/`: its `INTENT.md` and `PLAN.md`), named in the PR description or in `docs/STATUS.md` as the active change. For a whole-project review, the active change. Then `docs/STANDARDS.md`, for how the code should be written.

## Passes

Make a separate pass over every change for each of these:

- **Bugs:** the code does what it's meant to, including when something goes wrong.
- **Security:** no secrets or personal data are exposed, and nobody can do what they shouldn't.
- **Matches the spec and the plan:** the change does what `docs/SPEC.md` and its change folder's `PLAN.md` say, with nothing missing. If it adds or alters a requirement, `docs/SPEC.md` is updated in the same change, and the change's `INTENT.md` lists the requirement under "Spec changes".
- **Follows the coding standards:** the code meets `docs/STANDARDS.md`. A departure that also falls under "Important" below (for example a secret, an unscoped query on owned data, a skipped test, or unspecced code) is Important; any other departure is a nit.
- **Nothing outside the spec:** flag any code that `docs/SPEC.md` does not describe. That means user-visible behaviour, an API endpoint or field, stored data (a table, column or migration), a security control, or a new dependency that neither `docs/SPEC.md` nor the change's `INTENT.md` accounts for. Helpers, tests, test fixtures, developer scripts, build and CI configuration are not flagged when they serve a specified requirement. The fix is one of two: remove the code, or update `docs/SPEC.md` with the owner's approval. Also flag the reverse — `docs/SPEC.md` or `docs/STATUS.md` claiming as built something the code does not do.

## Important

An Important finding must be fixed before the change merges. A finding is Important if the change breaks behavior that should work, leaks data, breaks a rule in AGENTS.md, or adds code that `docs/SPEC.md` does not describe.

## Nits

A nit is a small point, such as style or naming, that doesn't block the merge. Report at most five per review.

## After the review

Once the findings are fixed, follow [`IMPROVE.md`](./IMPROVE.md) before the change is handed to the owner, so that what this review found is less likely to happen again.
