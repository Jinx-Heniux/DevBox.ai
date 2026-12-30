# Intent: change 001 — M0, catalog and accounts

> **Status: active** — building. Steps 2–6 merged; step 7 (sign-in) in progress: 7a backend, then 7b frontend. Progress in [`STATUS.md`](../../STATUS.md); order of work in [`PLAN.md`](./PLAN.md).
>
> Written 2026-12-22 (`PROMPT_LOG.md` #037) from the M0 parts of the founding intent ([`000-founding/INTENT.md`](../000-founding/INTENT.md), "Milestones") and `SPEC.md` §7. This change predates the per-change folders; nothing in it is new.

## Intent

Give DevBox.ai its foundation: a catalog that anyone can browse and search, accounts through GitHub sign-in, providers who register and manage their own listings, and the moderation and audit controls that make it safe to open those listings to anyone.

## Problem

Without a catalog there is nothing to try or deploy. Every later milestone — releases, the self-host bundle, demos, cloud deployment — hangs off an app listing, a signed-in provider and an audit trail. Those have to exist, and be safe, first.

## Proposed outcome

A visitor can browse and search the catalog; a signed-in provider can register, edit, publish and unpublish an app listing; an admin can take a listing down; and every write is in the audit log.

**Done when** all of that is covered by automated tests running in CI, and the nine acceptance items in `SPEC.md` §7.4 pass on a fresh clone following only `README.md`.

**Not in this change:** releases, manifests, bundles, maintainer verification, account deletion and export (change 002, M1); demos, private instances and cloud connections (later changes); a public deployment. M0 runs locally and in a dev environment only.

## Affected users and systems

- **Visitors** browse and search; **providers** (any signed-in user) manage listings; **admins** (initially the owner) moderate.
- New: portal frontend, control-plane API, PostgreSQL schema with migrations, GitHub OAuth sign-in, CI with every quality gate.

## Constraints

As in `SPEC.md`: only open-source apps, security as a product requirement (`SECURITY.md`), EU data protection, no secrets in the repo. In particular, M0 builds nothing for a later milestone except data-model decisions that would be expensive to change (`SPEC.md` §12).

## Spec changes

This change introduces, rather than amends, these requirements in `SPEC.md`:

- **Added:** FR-1 – FR-22 and NFR-1 – NFR-13 (§7); SEC-1 – SEC-12 and SEC-15 – SEC-17 as far as M0 uses them (§3); PRIV-1, PRIV-3, PRIV-4 (§4); UX-1 – UX-9 and UX-11 – UX-15 (§5); the M0 tables (§12.1), endpoints (§13.1) and routes (§14.1).
- **Changed:** in step 7a (#049), on the owner's decisions: SEC-4 gains a browser binding for the OAuth state (D-20, `security-requirements.md` §3); PRIV-1 lists the avatar URL and the hashed IP in rate-limit counters (D-21, `privacy.md` §4); the callback's failure redirect and the 503 when sign-in is not configured (D-19, `api.md` §13.1); the sign-in failed copy (D-19, `visual-design.md` §6.4). In step 7b (#051): the sidebar's signed-out and signed-in copy, taken from mockup D where it had one (`visual-design.md` §6.4), and sign-out returning to Home (`frontend.md` §14.2); both await the owner's review.
- **Removed:** none.
- **Spec files:** `docs/specs/m0-catalog-and-accounts.md` (§7), `security-requirements.md` (§3), `privacy.md` (§4), `ux.md` (§5), `visual-design.md` (§6), `data-model.md` (§12), `api.md` (§13), `frontend.md` (§14); index in `SPEC.md` §0.1.

## Open questions

None block M0. FR-8 (new apps are community listings) rests on Q38, which the owner confirmed on 2026-12-27 (`PROMPT_LOG.md` #047); its [AD] marker was removed.
