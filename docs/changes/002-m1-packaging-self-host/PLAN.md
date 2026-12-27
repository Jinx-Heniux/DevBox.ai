# Plan: change 002 — M1, packaging and self-host · first public launch

> Companion to this change's [`INTENT.md`](./INTENT.md) (why) and [`SPEC.md`](../../SPEC.md) (what and how). This file says **in what order we build it, what can go wrong, and how we prove it works**. Progress is tracked in [`STATUS.md`](../../STATUS.md), not here.
>
> Status: **Draft, 2026-12-15** (`PROMPT_LOG.md` #027). Split on 2026-12-22 (#037) from the joint M0 + M1 plan formerly at `docs/PLAN.md`; the M0 half is [`../001-m0-catalog-and-accounts/PLAN.md`](../001-m0-catalog-and-accounts/PLAN.md). Phase, step, risk (R*n*) and end-to-end test (E*n*) numbers are shared by both plans and never reused.

## Scope

This plan covers **M1 (packaging, self-host, first public launch)**: phases 5–7, build steps 11–18. It starts when M0 is done (change 001, phase 4 exit). M2–M4 are design direction only and blocked by open questions (Q5, Q29, Q31–Q33) and decisions (D-6, D-7; D-5 decided 2026-12-27); they get their own plan once those are answered.

**One step = one pull request**, sized for one review sitting. Steps marked † touch a `SECURITY.md` §7 area and need a security note and owner sign-off. The review-load risk R15 and the toolchain risk R16 in change 001 apply here too.

**What waits on the owner.** Per `AGENTS.md`, rows marked [AD] or [P] and the open defaults in `SPEC.md` §16 are not built until confirmed. M1 depends on D-8 – D-12 and the EU region in D-15 (Q37 – Q41 confirmed 2026-12-27); each phase below names the decisions it needs before it starts.

---

## 1. Files that change

Paths follow `TECH_STACK.md` §5 and `SPEC.md` §2.3. Files first created in M0 are listed in change 001; rows below marked "Change" extend them.

### 1.1 Repository root

| Path | Change | Phase | Requirements |
|---|---|---|---|
| `compose.yaml` | Change — worker container added | 5 | NFR-30 |
| `.env.example` | Change — new variables with dummy values; grows each phase | 5 → 7 | NFR-8 |
| `.github/workflows/selfhost-s1.yml` | New — builds `hello-echo`, generates its bundle, runs it, waits for healthy | 6 | FR-55, S1 |
| `SECURITY` policy file (GitHub format) | New — private vulnerability reporting | 7 | FR-57 |
| `schemas/devbox.schema.json` | New — manifest schema v1 | 5 | SEC-14, §8.2 |
| `examples/hello-echo/` | New — `Dockerfile`, app source, `devbox.yaml` | 5 | FR-55 |
| `deploy/` | New — infrastructure as code for the public deployment (tool decided with Q29) | 7 | NFR-31, PRIV-2 |

### 1.2 Backend (`backend/`)

| Path | Change | Phase | Requirements |
|---|---|---|---|
| `app/db/` | Change — models per table in `SPEC.md` §12.2 | 5, 6 | NFR-7 |
| `migrations/` | Change — one migration per step that changes schema | 5, 6 | NFR-7 |
| `migrations/versions/*_roles_and_grants.py` | Change — worker role limited to `jobs`, `releases`, `release_images`, insert on `license_checks` and read on `apps` (`id`, `repo_url`, `license`) | 5 | §12.1, NFR-30 |
| `app/routers/releases.py`, `manifests.py`, `bundles.py`, `verify.py`, `account.py` | New | 5, 6 | §13.2 |
| `app/schemas/` | Change — Pydantic models for every new endpoint | 5, 6 | NFR-6 |
| `app/services/` | Change — owner-scoped data access: `releases`, `verification`, `bundles`, `accounts` | 5, 6 | SEC-8, NFR-1 |
| `app/manifest/` | New — schema load, validator with JSON-pointer errors, digest and registry checks, Compose and `.env.template` generator | 5, 6 | SEC-13, SEC-14, FR-31, FR-50, FR-51 |
| `app/worker/` | New — job claim loop (`SKIP LOCKED`), timeouts, scan handler (Trivy), weekly rescan scheduler; licence-check handler (step 14, FR-48) | 5 | FR-32, FR-36, NFR-30 |
| `Dockerfile.worker` | New — worker image with Trivy, scratch volume | 5 | NFR-30, T14 |
| `app/github.py` | Change — repository permission call, token revocation | 6 | FR-42, SEC-15 |
| `tests/` | Change — see §4 Proof | 5 → 7 | NFR-9 |

### 1.3 Frontend (`frontend/`)

| Path | Change | Phase | Requirements |
|---|---|---|---|
| `src/router/` | Change — routes from `SPEC.md` §14.1 for the M1 pages | 5, 6 | UX-2 |
| `src/pages/` | New — ReleaseNew, Releases tab, Deploy, Verify, admin Releases (phase 5–6); Account, Privacy, Terms (phase 6) | 5, 6 | FR-30 – FR-56 |
| `src/lib/secrets.ts` | New — browser-side secret generation and `.env` download | 6 | FR-52 |
| `tests/` | Change — Vitest unit tests | 5, 6 | NFR-9 |
| `e2e/` | Change — Playwright specs E11 – E19 | 5 → 7 | UX-1, NFR-9 |

### 1.4 Documentation (updated in the same pull request as the change)

| File | When |
|---|---|
| `docs/STATUS.md` | End of every step |
| `docs/TECH_STACK.md` | When each Proposed dependency is installed (`jsonschema`, Trivy) |
| `docs/SECURITY.md` | Phase 5 (worker role, scanner container); phase 6 (verification, the licence check's call to the GitHub API (FR-48), account deletion); phase 7 (`deploy/`, hosting provider as a new boundary) |
| `docs/SPEC.md` | Only if a requirement turns out wrong or silent — after asking the owner |
| `docs/PROMPT_LOG.md` | Every prompt |

---

## 2. Order of work

Phases run in sequence, after M0's phase 4. Inside a phase, steps run in the listed order unless noted. A phase is finished when every step's pull request is approved by the owner and CI is green on `main`.

### Phase 5 — Releases and scanning (steps 11–13)

**Needs from the owner before starting:** D-8 (community releases need admin approval), D-10 (scan policy). Without D-8 and D-10, step 13 cannot start; steps 11–12 can.

| Step | PR | Contents |
|---|---|---|
| 11 † | Manifest | `schemas/devbox.schema.json` v1 with every rule in §8.2; validator returning JSON-pointer errors; `POST /manifests/validate`; `examples/hello-echo` with `Dockerfile` and `devbox.yaml` |
| 12 † | Worker and scanning | `jobs` table; worker role with its own grants; claim loop with `SKIP LOCKED`, 15-minute timeout, retries, scratch disk wipe; registry digest resolution with the 4 GiB limit; Trivy scan handler; worker container in `compose.yaml` |
| 13 † | Releases | `releases`, `release_images`, `release_download_counts`; create (repository and community), state machine, withdraw, admin approval queue, weekly rescans with provider notice; Releases tab; New release page with live validation; release rate limit |

### Phase 6 — Trust, self-host and data rights (steps 14–16)

**Needs from the owner before starting:** D-9 ("My instances" hidden until M2), D-12 (account deletion leaves unowned listings), D-11 retention (needed for the deletion and purge job).

| Step | PR | Contents |
|---|---|---|
| 14 † | Verification and claiming | Step-up OAuth with `purpose=verify`; GitHub repository permission check, token revoked; `maintainer_verifications`; claim transfer; duplicate repository id refusal; re-check on release creation; "Maintainer-verified" badge; licence cross-check job and its warnings for providers and admins (FR-48) |
| 15 | Self-host bundle | `GET /releases/{id}/bundle` generating `compose.yaml` and `.env.template` per FR-51; Deploy page with browser-generated secrets and `.env` download; download counter with no personal data; bundle rate limit; `selfhost-s1.yml` CI job |
| 16 † | Account data rights | `GET /me/export`; `DELETE /me` with a 10-minute fresh session and type-to-confirm; anonymisation; context purge; retention job for sessions and `audit_event_context`; Account, Privacy and Terms pages (Terms content waits for Q34) |

### Phase 7 — Public launch (steps 17–18)

**Needs from the owner before starting:** every launch gate in `SPEC.md` §8.9 — hosting provider in an EU region (Q29), terms and moderation policy (Q34), DevBox.ai's licence (Q36), retention confirmed (D-11), catalog seeded.

| Step | PR | Contents |
|---|---|---|
| 17 † | Infrastructure as code | `deploy/` for one API process group behind TLS, worker, Postgres with daily encrypted backups, EU region; `SECURITY` policy file. The agent shows the plan output and **applies nothing without the owner's explicit yes**, per action (`AGENTS.md`) |
| 18 † | M1 review and launch | `security-review` against T1–T5, T10, T11, T13, T14 with no open high or critical findings (S5); acceptance §8.8 run; launch gates checked off in `STATUS.md` |

**Exit — M1 launched.** S1 measured on `hello-echo` and every seeded app.

---

## 3. Risks

R2 – R9, R15 and R16 are in change 001; R15 (review load) and R16 (toolchain) apply to this change as well.

| # | Risk | Effect | Likelihood | Mitigation |
|---|---|---|---|---|
| R1 | **Unconfirmed decisions change.** Q37–Q41 were chosen by the agent (C-13) and confirmed by the owner on 2026-12-27; D-6 – D-12 and the rest of D-15 (EU region, €150 cap) are open | M1 phases rework or stall | Medium | Gate each phase on the decisions it needs (§2); M0 depends on none of them beyond a column default. Ask for D-8, D-10, D-15 while M0 is being built, not when phase 5 starts |
| R10 | **Worker or scanner compromise** by a crafted image (T14) | Database tampering | Medium | Separate container, worker role limited to the tables and columns in NFR-30, no API credentials, time and size limits, scratch wipe, images never run; a test proves the worker role cannot read `users` or `sessions` |
| R11 | **Generated secrets leak** through server logs or the DB (FR-52) | Breaks "secrets never pass through DevBox" | Low | Secrets generated only in the browser; M1 acceptance item 6 greps logs and DB after a bundle run, automated as an e2e test |
| R12 | **S1 CI job is slow or flaky** (image pulls, Docker in CI) | Blocked PRs | Medium | Run it only on changes to `app/manifest/`, `examples/` or the workflow, plus nightly; small `hello-echo` image; generous health-wait timeout separate from the 10-minute S1 budget |
| R13 | **Community releases point a well-known name at a malicious image** (C-7) | Users run malware through a trusted-looking bundle | Medium | Admin approval (D-8), "packaged by community member" label in the UI and the Compose header; this is a human judgement, so the owner's review load is a known cost |
| R14 | **Launch gates have no owner** (§8.9: hosting, terms, licence, retention) | M1 code done but launch blocked | High | List them in `STATUS.md` from phase 5; they are product work for the owner, raised early |

---

## 4. Proof

A step is done when its tests below exist and pass in CI, together with every quality gate in `TECH_STACK.md` §7 (lint, format, types, audit, gitleaks, `alembic check` and the upgrade → downgrade −1 → upgrade round trip, client drift check, coverage ≥ 85 % on `services/` and `auth/`). No test is skipped, weakened or deleted to make CI pass.

Backend tests run with pytest and httpx against a real Postgres. Pure-function tests (no database) are listed as **unit**; tests through the HTTP API with a database are listed as **API**. Frontend unit tests run with Vitest and Vue Test Utils. End-to-end tests run with Playwright against the composed stack, with axe checked on every page in both themes.

### 4.1 Unit and API tests — M0

In change 001, §4.1. The number is kept so section references stay the same in both plans.

### 4.2 Unit and API tests — M1

| Area | Test | Kind | Requirements |
|---|---|---|---|
| Manifest schema | Valid example passes; unknown keys rejected; `privileged`, `network_mode`, `pid`, `ipc`, host mounts, `devices` and non-allowlisted `cap_add` rejected; image without digest rejected; registry outside the allowlist rejected; limits on services, env vars, secrets and size; exactly one entrypoint; entrypoint uid non-zero; `license` must equal the listing's SPDX id; each error carries the right JSON pointer | unit | SEC-13, SEC-14, FR-31, §8.2 |
| Validate endpoint | `POST /manifests/validate` returns 422 with pointers; signed-in only | API | FR-31 |
| Jobs | Two workers never claim the same job; timeout releases the job and records the error; retries bounded | API (DB) | NFR-30 |
| Worker role | Worker role can read/update `jobs`, write scan results to `releases` and `release_images`, insert into `license_checks` and read `apps.id`, `repo_url`, `license` — nothing else: reading `users`, `sessions` or other `apps` columns fails, and updating or deleting `license_checks` rows fails | API (DB) | NFR-30, T14, FR-48 |
| Scanning | Digest must exist; image over 4 GiB refused; scan summary stored; fixable critical → `rejected`; otherwise `ready` (verified) or `awaiting_approval` (community). Trivy and the registry are faked in unit tests; one real scan of `hello-echo` runs in the S1 job | unit, API | FR-32, FR-33 |
| Release states | Every transition in FR-35; version SemVer and unique per app; withdrawn releases keep a notice and reason | unit, API | FR-30, FR-35 |
| Approval | Admin queue lists only `awaiting_approval`; approve/reject with reason; non-admins 403 | API | FR-34 |
| Rescans | Weekly job rescans ready releases; new fixable critical adds a warning and a provider notice, does not withdraw | API | FR-36 |
| Verification | Push, maintain or admin permission verifies; read-only does not; repository id recorded; token revoked after the call and never stored; second listing for the same repo id refused; permission lost at release time returns the listing to community and refuses the release | API (fake GitHub) | FR-42 – FR-46, SEC-15 |
| Licence check | Job queued on publish, on release creation and on a `license` or `repo_url` edit of a published listing; `match`, `mismatch` and `undetected` (no licence, `NOASSERTION`) recorded; a detected id not on the SPDX list becomes `undetected`; a call failing after retries (including rate limit) writes no row; publishing and releases never blocked; latest row is the current result | API (worker, fake GitHub) | FR-48 |
| Licence check visibility | `license_check` present on `AppDetail`, `GET /me/apps` and `GET /admin/releases` for the provider and admins; absent for visitors and for user B | API | FR-48, SEC-9 |
| Claim | Listing transfers to the verifier; previous provider loses edit rights and sees a notice; authorship kept on their community releases; audited | API | FR-44 |
| Bundle | Generated Compose has digests only, `no-new-privileges`, `cap_drop: [ALL]` plus allowlisted adds, read-only and tmpfs where declared, named volumes only, health checks, ports bound to `127.0.0.1`, the header comment; `.env.template` lists every variable and secret with its description and no values; only ready releases | unit, API | FR-50, FR-51, T13 |
| Downloads | Counter increments per release and day; no IP or user stored; works signed out; rate limit 60/min per IP | API | FR-54, FR-58 |
| Secrets in browser | `secrets.ts` uses `crypto.getRandomValues`, honours bytes and encoding, builds `.env` locally; no network call carries the values | unit (Vitest) | FR-52 |
| Export | `GET /me/export` contains profile, apps, releases, reports filed and own audit events, and nothing about other users | API | FR-40, PRIV-6 |
| Delete account | Requires a session < 10 min; sessions and drafts deleted; published listings become unowned; context rows deleted; user anonymised and GitHub id removed; audit events kept with the anonymous actor | API | FR-41, PRIV-3 |
| Retention | Purge job deletes expired sessions and context rows older than the confirmed period | API | PRIV-5 |
| **Cross-tenant** | Every new owned-data endpoint (`POST /apps/{slug}/releases`, `GET` on non-ready releases, withdraw, verify start, export, delete account) and the `license_check` field (FR-48) tested as user B | API | SEC-9, §8.8 (5) |

### 4.3 End-to-end tests (Playwright, composed stack)

Every spec runs axe on each page it visits, in light and dark themes, and fails on serious or critical violations (UX-1). Sign-in uses the test-only fake GitHub (R4). E1 – E10 (M0) are in change 001.

| # | Spec | Covers | Phase |
|---|---|---|---|
| E11 | **Manifest editor:** a manifest requesting `privileged` and an image without a digest shows errors next to the offending lines | FR-31, §8.8 (3) | 5 |
| E12 | **Verified release:** verified provider creates a release from a tag; status steps update by polling and survive a reload; release becomes ready; Releases tab shows the scan summary | FR-30, FR-32, FR-37, UX-10, §8.8 (1) | 5 |
| E13 | **Community release:** waits in the admin queue, is approved, and shows "packaged by community member" on the Releases tab, the deploy page and in the downloaded Compose header | FR-34, FR-51, §8.8 (2) | 5 |
| E14 | **Claim:** a maintainer verifies a community listing; it shows Maintainer-verified; the previous provider sees the notice and no edit actions; audit shows the transfer | FR-42 – FR-44, §8.8 (4) | 6 |
| E15 | **Deploy it yourself:** signed out, open the deploy page, download `compose.yaml`, `.env.template` and a browser-built `.env`; the network log shows no request carrying the generated secret values | FR-50 – FR-54 | 6 |
| E16 | **Account:** export downloads JSON; delete account with type-to-confirm; the user's drafts are gone and published listings show as unowned | FR-40, FR-41, UX-5, §8.8 (5) | 6 |
| E17 | **No secret leaks:** after E15 and a bundle run, grep the API and worker logs and dump the database for the generated secret values; none found | FR-52, §8.8 (6), T10 | 6 |
| E18 | **S1 self-host (CI job `selfhost-s1.yml`):** build `hello-echo`, create its release, download the bundle, `docker compose up -d`, wait for healthy, request `http://localhost:<port>`, then `docker compose down -v`; fails if the whole run exceeds 10 minutes | FR-55, S1, §8.8 (1) | 6 |
| E19 | **M1 acceptance run:** E11–E18 in sequence, plus E18 repeated for every seeded app before launch | §8.8 | 7 |

### 4.4 Proof that is not a test

- **Security review** at phase 7 (`security-review` skill plus manual review against the threats listed for step 18), with zero open high or critical findings (S5).
- **Acceptance run** E19 recorded in the closing PR of M1, with the CI run link.
- **Infrastructure plan output** for step 17 shown to the owner before any apply.
