# Spec: DevBox.ai

> **The current description of the product**: what DevBox.ai is, why it exists, and every requirement that is built or accepted for building. Read this file first, then only the spec files in [`specs/`](./specs/) that your change touches (the index in §0). [`TECH_STACK.md`](./TECH_STACK.md) says with what we build it, [`SECURITY.md`](./SECURITY.md) what we protect, [`DECISIONS.md`](./DECISIONS.md) why past decisions went the way they did, and [`STATUS.md`](./STATUS.md) what is built so far and which change is active. Visual rules come from the project `brand` skill (`.claude/skills/brand`).
>
> **How it changes.** Every change to the product has a folder under [`docs/changes/`](./changes/) with its own `INTENT.md` and `PLAN.md`. When a change is accepted, the requirements it adds or alters are written into this file or the spec file that holds them, in the same pull request as the code that implements them, so the spec and the code always agree. Proposed changes that are not accepted yet live only in their folder.
>
> Living document; last restructured 2026-12-22 (`PROMPT_LOG.md` #037); split into spec files 2026-12-26 (#045). Requirement IDs never change meaning and are never reused.

---

## 0. How to read this

This file holds the summary every change needs: what DevBox.ai is (§1.1), its core concepts (§1.3), milestones (§1.5), constraints (§1.7), success criteria (§1.8) and non-goals (§1.9). The detail lives in one file per area under [`specs/`](./specs/). Read this file, then the files your change touches; the change's `INTENT.md` names them under "Spec changes". Terms, ID prefixes, markers and abbreviations are explained in [`GLOSSARY.md`](./GLOSSARY.md); where it disagrees with the spec, the spec wins.

| Part | Sections | State |
|---|---|---|
| The product: purpose, problem, concepts, constraints, success criteria | §1 | Read first |
| Cross-cutting rules | §2 architecture · §3 security · §4 privacy · §5 UX standards · §6 visual design | Apply to every milestone |
| **M0 — Catalog and accounts** | §7 | Accepted, being built — change [`001`](./changes/001-m0-catalog-and-accounts/) |
| **M1 — Packaging and self-host (first public launch)** | §8 | Accepted for engineering, waiting on owner decisions (§16) and launch gates (§8.9) — change [`002`](./changes/002-m1-packaging-self-host/) |
| M2 – M4 | §9 – §11 | Not accepted yet; design direction lives in proposed changes `003` – `005` |
| Data model, API, frontend | §12 – §14 | Reference for M0 and M1 |
| Known tensions, open questions and decisions | §15, §16 | What still needs the owner |
| Traceability | §18 | Product promise → requirement |

### 0.1 Index of spec files

| § | File | Holds | Read it when the change… |
|---|---|---|---|
| §1.2, §1.4, §1.6 | [`specs/product.md`](./specs/product.md) | Problem, roles and users, affected systems | alters who the product serves or what it is for |
| §2 | [`specs/architecture.md`](./specs/architecture.md) | Components, trust boundaries, repository layout | adds a component, process or top-level folder, or crosses a trust boundary |
| §3 | [`specs/security-requirements.md`](./specs/security-requirements.md) | SEC-1 – SEC-17 | touches any area listed in [`SECURITY.md` §7](./SECURITY.md), including any owned-data query or new owned resource (SEC-8, SEC-9); also when it renders provider content or adds a response header |
| §4 | [`specs/privacy.md`](./specs/privacy.md) | PRIV-1 – PRIV-7 | stores, logs, exports or deletes personal data |
| §5 | [`specs/ux.md`](./specs/ux.md) | UX-1 – UX-15 | changes anything a user sees |
| §6 | [`specs/visual-design.md`](./specs/visual-design.md) | Type, colour, layout and surfaces, copy | changes anything a user sees |
| §7 | [`specs/m0-catalog-and-accounts.md`](./specs/m0-catalog-and-accounts.md) | M0: FR-1 – FR-22, NFR-1 – NFR-13, acceptance | belongs to change `001` |
| §8 | [`specs/m1-packaging-self-host.md`](./specs/m1-packaging-self-host.md) | M1: manifest, releases, verification, bundle, FR-30 – FR-58, NFR-30 – NFR-32, launch gates | belongs to change `002` |
| §9 – §11 | this file | M2 – M4 pointers to proposed changes | — |
| §12 | [`specs/data-model.md`](./specs/data-model.md) | Tables per milestone | adds or alters a table, column or migration; on owned data, also read §3 |
| §13 | [`specs/api.md`](./specs/api.md) | Endpoints per milestone | adds or alters an endpoint, field or error; on owned data, also read §3 |
| §14 | [`specs/frontend.md`](./specs/frontend.md) | Routes and frontend behaviour | adds or alters a route or page |
| §15, §16 | [`specs/open-items.md`](./specs/open-items.md) | Open conflicts, gaps, open questions and decisions | builds an [AD] or [P] row, answers a question or decision, or touches a listed conflict |
| §17 | this file | Build order pointer | — |
| §18 | [`specs/traceability.md`](./specs/traceability.md) | Product promise → requirement | adds, moves or removes a requirement |

**Rules for the spec files**

- Section numbers are shared across all spec files and never change; §1 is split between this file and `specs/product.md`, as the index shows, so a reference such as `SPEC.md` §6.4 is found through this index. A new section takes the next free number (§19 onwards) and gets a row here.
- Every requirement ID lives in exactly one file. A change updates the files it affects, and this index, in the same pull request as its code.
- `make spec-check` (part of `make check-quick` and CI) enforces the mechanical rules: every spec file is in this index, each requirement ID and section number is defined once, and relative links resolve.
- A file that grows past about 250 lines is split along its own subsections, with the index updated. A milestone gets its own `mN-<name>.md` when its change is accepted.

**Markers used in requirement tables**

- **[AD]** — depends on an answer the agent chose on the owner's delegation (part of Q29: the EU region and the €150 demo cap; see `DECISIONS.md`) that the owner has not reviewed yet (D-15). Q37 – Q41 were confirmed by the owner on 2026-12-27. If the owner changes one of those answers, every [AD] row needs another look.
- **[P]** — a design choice this spec proposes that the owner has not confirmed yet. Listed in §16. Per `AGENTS.md`, [AD] and [P] rows are not built until confirmed.
- Requirement IDs are grouped by milestone so they stay stable: M0 `FR-1`–`FR-29`, M1 `FR-30`–`FR-59`, M2 `FR-60`–`FR-79`, M3 `FR-80`–`FR-94`, M4 `FR-95`+. Cross-cutting rules use `SEC-n`, `PRIV-n`, `UX-n`. Success targets are `S1`–`S6` (§1.8), questions `Q-n`, owner decisions `D-n`, policy conflicts `C-n`; resolved ones are in `DECISIONS.md`.

---

## 1. The product

### 1.1 What DevBox.ai is

DevBox.ai is an **open-source application marketplace and deployment portal**: a single-page web application with a left sidebar where open-source applications are listed, tried and deployed.

Both sides of the marketplace are open to anyone, and neither is a kind of account: a person is the provider of the apps they register and the owner of the instances they deploy (roles and relationships in §1.4):

- **Providers** register an application, showcase it, manage its listing and releases, and offer **public demo instances** that anyone can try. A signed-in user becomes the provider of an app by registering it. The provider is ideally the app's maintainer; an app registered by anyone else is a **community listing** until a maintainer verifies or claims it (M1).
- **Users** search and browse the catalog, try an app through its public demo instance, and deploy **private instances** of their own, over which they have full control: start, stop, upgrade, configure, delete. Browsing, searching and downloading a self-host bundle need no account.

It works like the marketplace in a cloud portal — Microsoft Azure, AWS, Google Cloud — with one fundamental difference: **every application is open source and free.** DevBox.ai never charges for an app. Money is involved only when a user deploys a private instance onto a cloud platform, and then the user pays that cloud provider directly for the infrastructure.

| Cloud portal | DevBox.ai |
|---|---|
| Marketplace catalog | the app catalog — browse, search, filter |
| Product listing | an app's detail page: description, licence, source, releases |
| Vendor / publisher | **provider** |
| Customer | **user** |
| "Try it" / sandbox | **public demo instance** — DevBox-hosted, time-limited, shared by no one |
| "Create resource" | **deploy a private instance** |
| Resource blade / console | the instance page: status, endpoint, logs, lifecycle actions |
| Billing | **none from DevBox.** Infrastructure is billed by the user's own cloud provider |

What the analogy deliberately does **not** carry over: DevBox.ai sells nothing, takes no commission, and does not resell cloud capacity.

**1.2 Problem** is in [`specs/product.md`](./specs/product.md).

### 1.3 Core concepts

| Concept | Meaning |
|---|---|
| **App** | A listed open-source application: name, summary, description, category, tech tags, licence (SPDX), source repository, provider |
| **Release** | A deployable version of an app: an OCI container image pinned by digest, plus a **`devbox.yaml` manifest** declaring ports, environment variables, secrets, volumes, resources and health check (from M1, §8.2) |
| **Public demo instance** | A DevBox-hosted instance of a release, offered for anyone to try. Isolated, resource-capped, and automatically expired (from M2) |
| **Private instance** | An instance a user deploys and owns, with full management rights |
| **Deployment target** | Where a private instance runs: a **self-host bundle** the user runs themselves (M1), or **the user's own cloud account**, on a cloud the user chooses (M3) |

**Categories and tech tags.** Two ways to find an app. **Category** — "what does it do?" — exactly one per app, from a list owned by DevBox.ai and served by `GET /categories` (FR-14); the initial eight are seeded by migration: Developer Tools, Productivity, AI & Machine Learning, Data & Analytics, Content & Media, Communication & Collaboration, Security & Identity, Monitoring & Operations. Changes to the list are new migrations. **Tech tags** — "what is it built with?" — any number, lowercase common names (`go`, `postgres`, `react`).

**1.4 Roles and users** is in [`specs/product.md`](./specs/product.md).

### 1.5 Milestones

Milestones are an order, not a schedule. Each is usable on its own.

| Milestone | What ships | State |
|---|---|---|
| **M0 — Catalog and accounts** | Sidebar portal; browse, search and app detail; sign-in; providers register and manage app listings; reports; admin takedown; audit log. Runs locally and in a dev environment only | Accepted, being built (§7, change `001`) |
| **M1 — Packaging and self-host** · **first public launch** (Q37) | Releases with `devbox.yaml` and pinned image digests; manifest validation, licence check and vulnerability scan; maintainer verification and community listings; **"Deploy it yourself" bundle** (generated Compose file) — the first private-instance path; account export and deletion | Accepted for engineering (§8, change `002`) |
| M2 — Public demo instances | DevBox-hosted runtime on Kubernetes; per-instance isolation, quotas, automatic expiry, per-instance subdomain and TLS; signed images required; egress blocked by default; abuse controls; demo budget cap | Proposed (change `003`) |
| M3 — Private instances in the user's cloud | User connects a cloud account with federated, short-lived credentials and picks the cloud; DevBox provisions and manages the instance there; lifecycle actions in the portal | Proposed (change `004`) |
| M4 — Operate at scale | More cloud adapters, upgrades between releases, backups, logs and metrics per instance | Proposed (change `005`) |

M1 is the first public launch because a catalog alone does not deliver the core promise, while the self-host bundle gives users a real path to their own instance at no hosting cost to DevBox. The catalog is seeded before launch by the owner with community listings of well-known open-source apps.

**1.6 Affected systems** is in [`specs/product.md`](./specs/product.md).

### 1.7 Constraints

**Hard**

- **Only open-source apps.** Every listed app declares an OSI-approved licence and a public source repository.
- **DevBox.ai charges nothing.** No payments, commissions or resold capacity. Infrastructure costs are between a user and their cloud provider.
- **Security is a product requirement.** DevBox runs third-party code and may act inside users' cloud accounts. Isolation, least privilege, tenancy scoping and auditability are not optional. See `SECURITY.md` and §3.
- **Users stay in control.** A private instance belongs to its owner; deleting it, or disconnecting a cloud account, is always possible from the portal.
- **No long-lived cloud credentials where federation is available.** Cloud access uses short-lived, federated credentials scoped to what DevBox needs.
- **Portal is Vue + FastAPI.** The left-sidebar SPA layout is the portal's defining shape.
- **EU data protection.** Personal data is minimised, deletable on request, and documented. DevBox-run infrastructure that stores personal data — portal, database, backups, demo cluster — runs in an **EU region** [AD] (§4).
- **Provider images are untrusted.** A release is pinned by digest and vulnerability-scanned (M1); a release may power a public demo only if its image is also signature-verified, and demo instances have **no outbound internet access by default** (M2) (Q40).
- **Demo hosting has a hard monthly cap.** When the cap is reached, no new demos start until the next month; running demos finish at their normal expiry [AD].

**Guiding**

- **Ship in milestones.** Nothing is built for a later milestone except data-model decisions that would be expensive to change (§12).
- **Boring technology.** Prefer well-understood, widely-operated components over novel ones.
- **Everything as code.** Infrastructure, configuration and policies live in the repo and are reviewed like code.
- **Tests and documentation are part of done**, from the first commit.
- **Agent-friendly repo.** Conventional structure, explicit naming, instructions in `AGENTS.md`.

### 1.8 Success criteria

1. **Users get from discovery to a running instance.** Trying an app takes one click; deploying a private instance takes minutes, without writing infrastructure code.
2. **Providers choose to list here.** Registering an app and a release is straightforward enough that maintainers do it unprompted.
3. **It is safe to run.** No cross-tenant data access, no leaked credentials, abuse of demo instances contained by quotas and expiry, and incidents traceable through the audit log.
4. **It stays free.** No path in the product charges users; demo hosting costs stay within a known budget.
5. **It is maintainable by a small team with an AI agent.** Current docs, tests in CI, reviewed changes, reproducible infrastructure.

**Measurable targets** (Q41). Revisable; measured from the public launch (M1) unless stated:

| # | Target | Measure |
|---|---|---|
| S1 | Time to a running self-host instance | ≤ 10 minutes from "Deploy it yourself" to a healthy instance, on a machine that already runs Docker, for every reference example and seeded app |
| S2 | Time to a running demo (from M2) | ≤ 2 minutes from "Try it" to a reachable demo instance |
| S3 | Catalog size | ≥ 50 published apps within 6 months of launch |
| S4 | Providers choose to list | ≥ 10 maintainer-verified providers not invited by the owner within 6 months of launch |
| S5 | Safe to run | Zero open high or critical security findings at each milestone release; cross-tenant tests for every owned-data endpoint, always passing |
| S6 | Stays free | Demo hosting spend never exceeds the monthly cap (its amount is [AD], Q29); no charge to users anywhere in the product |

### 1.9 Non-goals

Payments or billing of any kind; proprietary or paid apps; reselling cloud capacity; hosting private instances on DevBox-owned infrastructure; becoming a general-purpose PaaS; offering users' private instances for others to use (D-17).

**Ideas, not committed:** an in-product AI deployment assistant (Q35); "bring your own repo" — an unlisted release from any public repository that ships `devbox.yaml` and a pinned image, for the self-host bundle or the user's own cloud, after M1 (#047); ratings and reviews; organisations and teams; screenshots (C-5).

---

## 9. M2 — Public demo instances

Not accepted yet. Design direction, requirement sketch FR-60 – FR-67, runtime design and the instance state machine: proposed change [`003-m2-public-demos`](./changes/003-m2-public-demos/INTENT.md). Blocked by Q5, Q29 and Q31.

## 10. M3 — Private instances in the user's cloud

Not accepted yet. Requirement sketch FR-80 – FR-86, proposed first target, adapter interface and security additions: proposed change [`004-m3-private-cloud-instances`](./changes/004-m3-private-cloud-instances/INTENT.md). Blocked by Q32, Q33, D-6 and D-7.

## 11. M4 — Operate at scale

Not accepted yet. Outline: proposed change [`005-m4-operate-at-scale`](./changes/005-m4-operate-at-scale/INTENT.md).

---

## 17. Build order

Moved to the plan of each change: M0 steps 2–10 in [`changes/001-m0-catalog-and-accounts/PLAN.md`](./changes/001-m0-catalog-and-accounts/PLAN.md), M1 steps 11–18 in [`changes/002-m1-packaging-self-host/PLAN.md`](./changes/002-m1-packaging-self-host/PLAN.md).
