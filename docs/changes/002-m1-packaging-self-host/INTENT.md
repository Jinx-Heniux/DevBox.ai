# Intent: change 002 — M1, packaging and self-host · first public launch

> **Status: proposed** — spec drafted (`SPEC.md` §8), awaiting owner review of D-8 – D-12 and of the EU region in D-15 (Q37 – Q41 confirmed 2026-12-27). Starts when change 001 (M0) is done. Order of work in [`PLAN.md`](./PLAN.md).
>
> Written 2026-12-22 (`PROMPT_LOG.md` #037) from the M1 parts of the founding intent ([`000-founding/INTENT.md`](../000-founding/INTENT.md), "Milestones", questions 37–40) and `SPEC.md` §8. This change predates the per-change folders; nothing in it was new until FR-48, the licence cross-check, was added on 2026-12-27 (#047).

## Intent

Give users their first real path from a listing to an instance they own: providers publish **releases** (an image pinned by digest plus a `devbox.yaml` manifest), DevBox validates and scans them, maintainers verify and claim their listings, and anyone can download a generated **"Deploy it yourself" Compose bundle**. Then launch DevBox.ai publicly.

## Problem

A catalog alone does not deliver the core promise — getting from *"I found an interesting open-source app"* to *"I have my own instance running"*. The self-host bundle delivers that at no hosting cost to DevBox, which is why M1, not M0 or M2, is the first public launch (Q37, confirmed by the owner 2026-12-27).

## Proposed outcome

A technical self-hoster finds an app, downloads a generated Compose bundle, and has a healthy instance in ≤ 10 minutes on a machine that already runs Docker (S1). Providers publish releases; maintainers verify and claim listings; users can export and delete their account data. DevBox becomes publicly reachable in an EU region.

**Done when** the six acceptance items in `SPEC.md` §8.8 pass and every launch gate in §8.9 is met.

**Not in this change:** DevBox running any provider image; signature verification and demos (M2); instances managed by DevBox and cloud connections (M3); private registries; the "My instances" page (hidden until M2, D-9).

## Affected users and systems

- **Technical self-hosters** with Docker are the first audience (Q39). **Providers** publish releases; **maintainers** verify through GitHub repository permissions (Q38). **Admins** approve community-packaged releases (D-8).
- New: manifest schema and validator, a Postgres job table and worker with Trivy scanning (D-13), bundle generation, account export and deletion, the first public deployment (`deploy/`).

## Constraints

As in `SPEC.md`. In particular: provider images are untrusted — pinned by digest and scanned for every release (Q40); secrets for a bundle are generated in the user's browser and never pass through DevBox (FR-52); the public deployment is applied only with the owner's explicit approval, per action (`AGENTS.md`).

## Spec changes

This change introduces, rather than amends, these requirements in `SPEC.md`:

- **Added:** FR-30 – FR-37, FR-40 – FR-48 (FR-48, the licence cross-check, added 2026-12-27 in `PROMPT_LOG.md` #047), FR-50 – FR-58 and NFR-30 – NFR-32 (§8); SEC-13, SEC-14 (§3); PRIV-2, PRIV-5 – PRIV-7 (§4); UX-10 (§5); the `devbox.yaml` schema v1 (§8.2), the M1 tables (§12.2, including `license_checks`), endpoints (§13.2, including the `license_check` field) and routes (§14.1, including where the licence warning shows).
- **Changed:** FR-18 (verified apps show "Maintainer-verified"); NFR-30 (the worker may also insert rows into `license_checks` and read three `apps` columns, FR-48); §8.8 gains item 7 (FR-48).
- **Removed:** none.

## Open questions

- **Owner decisions before work starts** (`SPEC.md` §16): D-8 community releases need admin approval, D-9 "My instances" hidden until M2, D-10 scan policy, D-11 retention periods, D-12 account deletion leaves unowned listings, D-15 confirm the EU region (Q37 – Q41 confirmed 2026-12-27).
- **Launch gates** (`SPEC.md` §8.9): hosting provider (Q29), terms and moderation policy (Q34), DevBox.ai's own licence (Q36).
