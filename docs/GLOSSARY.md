# Glossary

> What the words, IDs, abbreviations and symbols in DevBox.ai's documentation mean. This file **explains**; it does not decide. Requirements live in [`SPEC.md`](./SPEC.md) and its spec files in [`specs/`](./specs/); where this file and the spec disagree, the spec wins and this file is corrected. Each entry names where the term is defined or used most, so you can read the source.
>
> **Keep it current.** A change that introduces a new ID prefix, marker, symbol or product term adds it here in the same pull request. Created 2026-12-27 (`PROMPT_LOG.md` #048).

**Contents:** [1. Symbols and markers](#1-symbols-and-markers) · [2. IDs and numbering](#2-ids-and-numbering) · [3. Product terms](#3-product-terms) · [4. How the project works](#4-how-the-project-works) · [5. Abbreviations](#5-abbreviations)

---

## 1. Symbols and markers

| Symbol | Meaning | Example | Where |
|---|---|---|---|
| **§** | "Section". `§7` is section 7 of the spec. Section numbers are shared across `SPEC.md` and all spec files and never change, so `SPEC.md` §6.4 is found through the index in `SPEC.md` §0.1 even though it lives in `specs/visual-design.md`. In other files, `§` means a section of *that* file (`SECURITY.md` §7, `TECH_STACK.md` §7) | `SPEC.md` §8.4 | `SPEC.md` §0.1 |
| **†** | In a build plan's step table: the step touches an area listed in `SECURITY.md` §7, so its pull request needs a **security note** and the owner's sign-off | `\| 7 † \| Sign-in \|` | `changes/001-…/PLAN.md` §2 |
| **[AD]** | "Agent decision": the requirement depends on an answer the agent chose on the owner's delegation that the owner has not reviewed yet. Not built until confirmed. Since 2026-12-27 it marks only the EU region and the €150 demo cap (part of Q29, D-15) | PRIV-2 … EU region. [AD] | `SPEC.md` §0 |
| **[P]** | "Proposed": a design choice the spec proposes that the owner has not confirmed. Listed in `specs/open-items.md` §16; not built until confirmed | FR-33 scan policy [P] | `SPEC.md` §0 |
| **✅ / ❌ / ⏸** | In the prompt log: an option or item that was **chosen / declined / deferred** | `D-8 … ⏸ awaiting owner` | `PROMPT_LOG.md` "Turn-level context" |
| **→** | A state change, or "leads to / maps to" | `draft → published` | `specs/data-model.md` |
| **⇄** | A state change that can go both ways | `published ⇄ unpublished` | `specs/data-model.md` |
| **·** | A list separator inside one table cell or line | `id · slug · name` | throughout |
| **–** (en dash) | A range of IDs or sections, both ends included | FR-30 – FR-37, §9 – §11 | throughout |
| **`…`** (code font) | A literal value: a file, table, column, command, route or setting, written exactly as in the code | `apps.provider_id`, `make check` | throughout |
| **Bold** in a requirement | The part of the rule that matters most, or the term being defined | "**Secrets never pass through DevBox.**" | throughout |

---

## 2. IDs and numbering

IDs are **never reused and never given a new meaning**. Each requirement ID lives in exactly one spec file (`SPEC.md` §0.1, checked by `make spec-check`).

### 2.1 Requirements

| ID | Stands for | Ranges | Defined in |
|---|---|---|---|
| **FR-n** | Functional requirement: what the product does | By milestone, so IDs stay stable: M0 FR-1 – FR-29, M1 FR-30 – FR-59, M2 FR-60 – FR-79, M3 FR-80 – FR-94, M4 FR-95 onwards. Gaps (FR-23 – FR-29, FR-38, …) are free numbers within a milestone | `specs/m0-…`, `specs/m1-…`; M2–M3 sketches in changes `003`, `004` |
| **NFR-n** | Non-functional requirement: how well, how safely, how fast (performance, tests, logging, deployment) | M0 NFR-1 – NFR-13, M1 NFR-30 – NFR-32 | `specs/m0-…` §7, `specs/m1-…` §8 |
| **SEC-n** | Security requirement, cross-cutting (all milestones) | SEC-1 – SEC-17 | `specs/security-requirements.md` (§3) |
| **PRIV-n** | Privacy requirement, cross-cutting | PRIV-1 – PRIV-7 | `specs/privacy.md` (§4) |
| **UX-n** | UX standard, cross-cutting; adopted as the project's UX standard (D-4) | UX-1 – UX-15 | `specs/ux.md` (§5) |
| **S1 – S6** | Success target: measurable goals from the public launch (M1), e.g. S1 "≤ 10 minutes to a running self-host instance" | S1 – S6 | `SPEC.md` §1.8 |

### 2.2 Questions, decisions and conflicts

| ID | Stands for | Where |
|---|---|---|
| **Q-n** (written Qn, e.g. Q38) | A product or technical **question**. Numbering started in the founding intent and is shared between open and answered questions. Open: `specs/open-items.md` §16.2; answered: `DECISIONS.md` §1 | Q37 "Which milestone is the first public launch?" |
| **D-n** | An **owner decision**: a choice with a proposed default that only the owner can make. Open: `specs/open-items.md` §16.1; decided: `DECISIONS.md` §2 | D-5 "Require sign-in to start a demo" |
| **C-n** | A **conflict**: a tension between two requirements or between a requirement and a policy (brand, `SECURITY.md`, data protection). Open: `specs/open-items.md` §15 or the proposed change it concerns; resolved: `DECISIONS.md` §3 | C-10 "one-click try vs abuse control" |

### 2.3 Security model

| ID | Stands for | Where |
|---|---|---|
| **T1 – T15** | **Threat** in the threat model, each with its controls and the milestone that introduces them | `SECURITY.md` §5 (T4 "Malicious or misleading listing") |
| **Boundary (1) – (8)** | **Trust boundary**: an arrow in the boundary diagram where data crosses from one trust level to another and must be authenticated and validated | `SECURITY.md` §4, `specs/architecture.md` §2.2 |
| **Rule 1 – 9** | One of the **security rules** every change follows ("rule 5: images are referenced by digest") | `SECURITY.md` §6 |

### 2.4 Plans, tests and reviews

| ID | Stands for | Where |
|---|---|---|
| **M0 – M4** | **Milestone**: M0 catalog and accounts, M1 packaging and self-host (first public launch), M2 public demos, M3 private instances in the user's cloud, M4 operate at scale. An order, not a schedule | `SPEC.md` §1.5 |
| **Change NNN** (`001`, `002`, …) | A **change folder** `docs/changes/<NNN-name>/`, numbered in order. `000-founding` is the frozen founding intent | `AGENTS.md` "Changes" |
| **Step n** | A **build step** in a change's plan; one step = one pull request. Numbered 2 – 18 across M0 and M1 (step 1, the preconditions, finished in #028) | `changes/001-…/PLAN.md` §2 |
| **Phase n** | A group of build steps with an exit condition. Phases 1 – 4 are M0, 5 – 7 are M1 | `PLAN.md` §2 of changes `001`, `002` |
| **R1 – R16** (no hyphen) | A **risk** in a build plan, with likelihood and mitigation. R2 – R9, R15, R16 in change `001`; R1, R10 – R14 in change `002` | `PLAN.md` §3 |
| **R-1 – R-10** (with hyphen) | A **review finding** from the whole-project reviews of 2026-12-21 (#035, #036). Not the same as the risks above | `STATUS.md` "Review findings" |
| **E1 – E19** | An **end-to-end test spec** (Playwright). E1 – E10 in change `001`, E11 – E19 in change `002` | `PLAN.md` §4 ("Proof") |
| **L1 – L11** | Findings of the agent's self-review of the spec (#018) | `PROMPT_LOG.md` #018, `STATUS.md` |
| **Mockup A – D** | The Home page mockups in `docs/mockups/`: A search first, B catalog first, C how it works, D a mix of A and C (chosen) | `STATUS.md`, FR-21 |

### 2.5 History and pull requests

| ID | Stands for | Where |
|---|---|---|
| **#NNN** (e.g. #047) | A **prompt-log entry**: one task, however many prompts it took. Sequential, never reused. Commit subjects start with it (`#047 — …`), enforced by lefthook and CI | `PROMPT_LOG.md` |
| **Turn n** | One prompt within a prompt-log entry, with its timestamp | `PROMPT_LOG.md` |
| **PR #N** | A **GitHub pull request** number. Different numbering from #NNN: "#045, merged, PR #14" means prompt-log entry 45, merged as pull request 14 | `STATUS.md` |

---

## 3. Product terms

| Term | Meaning | Where |
|---|---|---|
| **Admin / moderator** | A **role**: reviews reports, takes down and restores apps, approves community releases (M1, [P] D-8), reads the audit log. Granted only by an operator command, never through the API. Being an admin does not make someone the provider of another user's app | `specs/product.md` §1.4, FR-19 |
| **App** | An open-source application in the catalog. In code, the API and the database (`apps` table, `/apps`) "app" also names the catalog entry; see **listing** for the difference | `SPEC.md` §1.3 |
| **Audit event / audit log** | A record of every write: who, what, when, from where. Append-only: the application cannot change or delete it. Personal details (IP, user agent) live in a separate, deletable table, `audit_event_context` | FR-13, SEC-10, PRIV-3 |
| **Budget cap (demo)** | The hard monthly limit on what DevBox spends hosting demos; when reached, no new demos start until next month. €150/month proposed, not confirmed (D-15) | `SPEC.md` §1.7, change `003` FR-65 |
| **Bundle / self-host bundle / "Deploy it yourself"** | A generated Docker Compose file (`compose.yaml`) plus `.env.template` that lets a user run an app's release on their own machine. The first private-instance path (M1). Secrets are generated in the user's browser and never reach DevBox | §8.5, FR-50 – FR-55 |
| **Catalog / marketplace** | All published listings, browsable at `/apps` ("Marketplace" in the sidebar) | FR-2 – FR-5 |
| **Category** | "What does it do?" Exactly one per app, from a list owned by DevBox.ai (eight at the start) | `SPEC.md` §1.3 |
| **Claim** | A maintainer who verifies a listing someone else registered takes it over; the previous provider loses all rights but keeps credit for releases they packaged | FR-44 |
| **Community** | Contributed by someone who **has not shown they maintain the app**: a fan, a contributor, the project owner seeding the catalog, or an impersonator. A neutral label, not a judgement of quality | Q38 |
| **Community listing** | A listing whose provider has not proved maintainer rights on its repository. Every new listing starts as one (`listing_kind = community`). UI text: "Community listing. Added by @handle, who has not shown they maintain this app." | FR-8, FR-18, §6.4 |
| **Community-packaged release** (community release) | A release whose `devbox.yaml` was pasted into the portal by a provider who is not a verified maintainer. Needs a passing scan **and** admin approval (approval proposed, not yet confirmed: [P], D-8), and is labelled "packaged by community member @handle" everywhere, including the Compose file | §8.3, FR-34, D-8 |
| **Deployment target** | Where a private instance runs: a self-host bundle on the user's machine (M1), or the user's own cloud account (M3) | `SPEC.md` §1.3 |
| **`devbox.yaml` / manifest** | The file that declares how to run an app: services, images by digest, ports, env vars, secrets, volumes, resources, health checks. Validated against `schemas/devbox.schema.json` (schema `devbox/v1`); unknown keys are rejected | §8.2, SEC-14 |
| **Digest** | An image's content hash (`sha256:…`). DevBox always references images by digest, never by tag alone, so an image cannot change under a release | SEC-13, rule 5 |
| **Egress** | Outbound network traffic from an instance. Demos have none by default; a provider may request specific hosts, which an admin approves | `SPEC.md` §1.7, change `003` FR-67 |
| **Kill switch** | An admin control that stops one demo, all demos of an app, or all demos (M2) | change `003` FR-66 |
| **Licence check (FR-48)** | The worker compares a listing's declared SPDX licence with the one GitHub detects for the repository, records the result in `license_checks`, and warns the provider and admins on a mismatch. Runs on publish, on release creation and when the licence or repository changes. Never blocks | FR-48 |
| **Listing** | DevBox.ai's **catalog entry about an app**: name, summary, description, category, tags, licence, repository link, status and badge, entered by a provider. Distinct from the software itself: DevBox can take down, verify or transfer a listing, but the app lives on in its repository | §7, FR-8 – FR-12 |
| **Listing kind** | `community` or `maintainer_verified` (`apps.listing_kind`) | `specs/data-model.md` §12.1 |
| **Listing status** | `draft` (only the provider sees it; can be deleted) → `published` (in the catalog) ⇄ `unpublished` (hidden by the provider); any non-draft → `taken_down` (by an admin, with a reason) → `unpublished` (admin restore) | FR-10 – FR-12, §12.1 |
| **Maintainer** | Someone with **push, maintain or admin** rights on an app's source repository. Contributing code alone does not make someone a maintainer | `specs/product.md` §1.4, FR-42 |
| **Maintainer verification** | Proof that a provider's GitHub account has maintainer rights on the listing's repository: a no-scope "step-up" GitHub sign-in, one API call, the token revoked immediately. Re-checked at every release. GitHub only in M1 | FR-42 – FR-47 |
| **Maintainer-verified listing** | A listing whose provider passed maintainer verification. Badge "Maintainer-verified". Allows releases from a git tag without admin approval and, in M2, powering demos. Prefer "maintainer-verified" to plain "verified": DevBox verifies who runs the listing, not that the app is safe | FR-18, FR-43 |
| **Owner (of an instance)** | A **relationship**: the user who deployed a private instance, with full control over it. Not to be confused with the **project owner** (§4) | `specs/product.md` §1.4 |
| **Private instance** | An instance a user deploys and owns, with full control: start, stop, upgrade, configure, delete. Never hosted on DevBox's infrastructure | `SPEC.md` §1.3, §1.9 |
| **Provider** | A **relationship**, not a role: the signed-in user who registered (or claimed) an app's listing. Can edit, publish, unpublish and release it. Ideally the app's maintainer | `specs/product.md` §1.4 |
| **Public demo instance (demo)** | A short-lived, isolated, resource-capped instance hosted by DevBox for anyone signed in to try an app (M2). Deleted automatically at expiry | `SPEC.md` §1.3, change `003` |
| **Release** | A deployable version of an app: container images pinned by digest plus a `devbox.yaml` manifest (M1). States: `validating → scanning → ready` (or `awaiting_approval → ready`, or `rejected`); a ready release can be `withdrawn` | §8.3, FR-30 – FR-37 |
| **Report** | A signed-in user flags a published listing (not open source, impersonation, malicious, broken links, other) for admins | FR-16, FR-17 |
| **Role** | A permission level for an account as a whole: **visitor**, **signed-in user**, **admin**. Everything else (provider, maintainer, instance owner) is a **relationship** to one resource | `specs/product.md` §1.4 |
| **Seeded catalog** | Community listings and community-packaged releases of well-known apps, added by the project owner before launch so the catalog isn't empty | §8.9 |
| **Signed-in user** | A role: anyone signed in with GitHub. Can register apps, report, verify, start demos (M2), deploy instances (M3) | `specs/product.md` §1.4 |
| **Slug** | A listing's short URL name (`/apps/<slug>`): lowercase, 3–40 characters, fixed after first publish | FR-9 |
| **Step-up sign-in** | A fresh GitHub sign-in made only to prove something for one operation (maintainer verification), separate from the normal session | FR-42 |
| **Takedown / restore** | An admin removes a non-draft listing from the catalog, with a required reason the provider can see; only an admin can restore it, to `unpublished` | FR-12 |
| **Tech tag** | "What is it built with?" Any number per app, lowercase common names (`go`, `postgres`) | `SPEC.md` §1.3 |
| **Unowned listing** | A listing with no provider, left when its provider deletes their account; managed by admins [P] | FR-41, D-12 |
| **User** | The person on the "consumer" side of the marketplace: browses, tries demos, deploys private instances. A persona, not a role | `SPEC.md` §1.1 |
| **Visitor** | A role: anyone not signed in. Can browse, search and download bundles; cannot start demos (D-5) | `specs/product.md` §1.4 |
| **Worker** | A separate background process (same codebase as the API) that runs jobs from a Postgres `jobs` table: image scans and licence checks in M1, demos and provisioning later. Has its own limited database role | NFR-30, D-13 |

---

## 4. How the project works

| Term | Meaning | Where |
|---|---|---|
| **Acceptance** | The numbered checks that prove a milestone is done (`SPEC.md` §7.4 for M0, §8.8 for M1), run on a fresh clone | `specs/m0-…`, `specs/m1-…` |
| **Active change** | The change folder currently being built, named in `STATUS.md`. Agents read only the active change's folder | `AGENTS.md` |
| **Agent** | The AI coding agent (Claude Code) that implements the project under `AGENTS.md`. The human owner directs and reviews | `AGENTS.md` |
| **AI-native SDLC** | The way this project is built: intent → spec → code, with an AI agent as implementer and a human as owner and reviewer of every change | `AGENTS.md` "Way of working" |
| **Change / change folder** | `docs/changes/<NNN-name>/` holding one change's `INTENT.md` (why, and which requirement IDs it adds, changes or removes) and `PLAN.md` (order of work, risks, tests). Status `proposed` → `active` → `done` | `AGENTS.md` "Changes" |
| **Cross-tenant test** | A test proving user B cannot read, list, change or delete user A's resource. Required for every endpoint on owned data | SEC-9 |
| **Delegated answer** | An answer the agent chose because the owner delegated the question (#016); marked [AD] until the owner confirms it | `DECISIONS.md` §1.2 |
| **Drift check** | A gate that fails when two things that must match no longer do: the generated API client against the backend's OpenAPI schema, or models against migrations (`alembic check`) | `TECH_STACK.md` §7 |
| **Founding intent** | `docs/changes/000-founding/INTENT.md`: the frozen original statement of the product. History, not instructions | `AGENTS.md` |
| **Harness** | Everything that steers the agent: `AGENTS.md`, `REVIEW.md`, `STANDARDS.md`, `SECURITY.md`, the quality gates and the hooks. Improved after every review | `IMPROVE.md` |
| **Hook** | A script that runs automatically: Claude Code hooks in `.claude/hooks/` (e.g. refuse force-push, ask before infrastructure commands, the **turn gate** that blocks ending a turn on a failing `make check-quick` or an unlogged prompt) and git hooks from `lefthook.yml` (format, lint, types, gitleaks on every commit) | `AGENTS.md`, `TECH_STACK.md` §8 |
| **Important / nit** | Review severities. **Important** must be fixed before merge (broken behaviour, a data leak, a broken `AGENTS.md` rule, unspecced code); a **nit** is a small point that doesn't block, at most five per review | `REVIEW.md` |
| **Launch gate** | A condition that must be met before the first public launch (M1): hosting provider, terms, DevBox.ai's licence, retention, seeded catalog | §8.9 |
| **Mistakes ledger** | The table in `IMPROVE.md` §9 recording each kind of mistake, how often it happened and its fix | `IMPROVE.md` §9 |
| **Off the record** | A prompt starting with `[off]`, or a stretch between `log off` and `log on`, which is not logged. Work is always logged | `AGENTS.md` |
| **Operator command** | A command run on the server by a person with access, not through the API (e.g. granting admin) | FR-19 |
| **Owner / project owner** | The human product owner: director, reviewer and decision-maker. Approves every change and every infrastructure action; the agent never merges | `AGENTS.md` |
| **Owner-scoped** | Data access that takes the acting user and returns only what that user owns, enforced in service functions, never in route handlers | SEC-8 |
| **Prompt log** | `docs/PROMPT_LOG.md`: every prompt the owner gave the agent, verbatim, one entry per task (`#NNN`) | `AGENTS.md` |
| **Context block** | A `**Context:**` note above a logged prompt recording what it points at (options offered, items listed), so the turn can be understood from the log alone | `PROMPT_LOG.md` |
| **Quality gates** | The checks every change must pass: lint, format, complexity ≤ 10, type checks, secret scan, tests with coverage, API client drift, spec check, end-to-end tests. `make check` runs them all; `make check-quick` skips end-to-end | `TECH_STACK.md` §7 |
| **Security note** | A section in a pull request description listing threats considered, controls added and tests, required for any change in a `SECURITY.md` §7 area, with the owner's sign-off | `SECURITY.md` §7 |
| **Spec / spec file** | `SPEC.md` (summary and index) plus one file per area in `docs/specs/`. Holds every built or accepted requirement and wins over any other document | `SPEC.md` §0 |
| **Spike** | A short experiment to answer a technical question before building (e.g. whether PrimeVue works under a strict CSP, #028) | `STATUS.md` |
| **Subagent** | A project helper agent with a narrow job: `reviewer` (read-only review against `REVIEW.md`) and `ui-check` (the running app in a browser) | `.claude/agents/` |
| **Superseded** | An answer or design from an earlier framing of the project that no longer applies; kept for history | `DECISIONS.md` §1.3 |

---

## 5. Abbreviations

| Abbreviation | Expansion and meaning here |
|---|---|
| **AA** | WCAG conformance level AA, the accessibility level DevBox meets (UX-1) |
| **AGPL** | GNU Affero General Public License, an open-source licence whose network clause requires offering source to users of a modified version |
| **API** | Application programming interface; here the control-plane REST API under `/api/v1` (§13) |
| **ASGI** | Asynchronous Server Gateway Interface, the Python standard Uvicorn uses to serve FastAPI |
| **CI** | Continuous integration: GitHub Actions running the quality gates on every pull request |
| **CLI** | Command-line interface (e.g. `app.cli admin grant`) |
| **CSP** | Content-Security-Policy, the response header limiting what the browser may load (SEC-6) |
| **CSRF** | Cross-site request forgery; prevented by a per-session token on every write (SEC-3) |
| **e2e** | End-to-end tests (Playwright) against the running stack |
| **EU** | European Union; DevBox-run infrastructure with personal data runs in an EU region (PRIV-2) |
| **GDPR** | The EU General Data Protection Regulation |
| **GIN** | Generalized inverted index, the Postgres index behind full-text search on `apps` |
| **HSM / KMS** | Hardware security module / key management service, where M3's most sensitive keys would be kept |
| **IaC** | Infrastructure as code: infrastructure defined in reviewed files, never changed by hand |
| **IDOR** | Insecure direct object reference: reaching another user's data by changing an ID (T2) |
| **JSONB** | Postgres's binary JSON column type |
| **OAuth / OIDC** | The sign-in protocols (OAuth 2.0, OpenID Connect); DevBox signs in with GitHub and requests no scopes |
| **OCI image** | A container image in the Open Container Initiative format (what Docker builds) |
| **ORM** | Object-relational mapper (SQLAlchemy) |
| **OSI** | Open Source Initiative; every listed app must have an OSI-approved licence |
| **p95** | 95th percentile: 95 % of requests are at least this fast (NFR-11) |
| **PK / FK** | Primary key / foreign key in a table |
| **PKCE** | Proof Key for Code Exchange, an OAuth protection against stolen authorisation codes (SEC-4) |
| **PR** | Pull request |
| **SemVer** | Semantic Versioning (`MAJOR.MINOR.PATCH`), required for release versions (FR-30) |
| **SHA / SHA-256** | A hash function; image digests and git commits are identified by their hash |
| **SPA** | Single-page application: the Vue portal |
| **SPDX** | Software Package Data Exchange; its licence identifiers (`MIT`, `AGPL-3.0-only`) name each app's licence |
| **TLS** | Transport Layer Security (HTTPS) |
| **TTL** | Time to live: how long a demo runs before it is deleted |
| **UUID** | Universally unique identifier, used as row IDs |
| **VNode** | A Vue virtual DOM node; Markdown is rendered to VNodes instead of HTML strings (SEC-7) |
| **WCAG** | Web Content Accessibility Guidelines (version 2.2 here) |
| **XSS** | Cross-site scripting: injecting script into a page (T3) |
