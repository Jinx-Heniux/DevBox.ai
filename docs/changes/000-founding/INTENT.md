# Intent: DevBox.ai

> **Change 000 — founding intent. Status: done, frozen 2026-12-22** (`PROMPT_LOG.md` #037). Kept as history: this is the intent the project was founded on, moved here from `docs/INTENT.md`. Do not edit it. The current description of the product is [`docs/SPEC.md`](../../SPEC.md); later changes each have their own folder under `docs/changes/`. File names and section references below are as they were when the file was frozen.
>
> _Original status line:_ Draft — living document. Update this file when the intent changes, not when the code changes (that's `STATUS.md`).
>
> Follows Anthropic's intent template — *Intent · Problem · Proposed outcome · Affected users and systems · Constraints · Open questions* — in that order, with two local changes: **Success criteria** is added before the questions, and **Open questions** is renamed **Questions and answers** because resolved questions stay in the document rather than being deleted.
>
> **Re-founded 2026-12-12** (`PROMPT_LOG.md` #015). DevBox.ai is a real product, not a learning project. Earlier framings — a shelf of learning "boxes" (#001–#013), then a learning marketplace (#014) — are superseded; their surviving decisions are listed under "Questions and answers".
>
> **Refined 2026-12-13** (`PROMPT_LOG.md` #016) through an interview. The owner delegated the answers to the agent; questions 37–41 and the partial answer to 29 are **agent decisions awaiting owner review**.

## Intent

Build **DevBox.ai**, an **open-source application marketplace and deployment portal**: a single-page web application with a left sidebar where open-source applications are listed, tried and deployed.

- **Providers** — app developers and maintainers — register their applications, showcase them, manage their listings and releases, and offer **public demo instances** that anyone can try.
- **Users** search and browse the catalog, try an app through its public demo instance, and deploy **private instances** of their own, over which they have full control: start, stop, upgrade, configure, delete.

It works like the marketplace in a cloud portal — Microsoft Azure, AWS, Google Cloud — with one fundamental difference: **every application is open source and free.** DevBox.ai never charges for an app. Money is involved only when a user deploys a private instance onto a cloud platform, and then the user pays that cloud provider directly for the infrastructure.

### The marketplace analogy

| Cloud portal | DevBox.ai |
|---|---|
| Marketplace catalog | the app catalog — browse, search, filter |
| Product listing | an app's detail page: description, screenshots, licence, source, releases |
| Vendor / publisher | **provider** |
| Customer | **user** |
| "Try it" / sandbox | **public demo instance** — DevBox-hosted, time-limited, shared by no one |
| "Create resource" | **deploy a private instance** |
| Resource blade / console | the instance page: status, endpoint, logs, lifecycle actions |
| Billing | **none from DevBox.** Infrastructure is billed by the user's own cloud provider |

What the analogy deliberately does **not** carry over: DevBox.ai sells nothing, takes no commission, and does not resell cloud capacity.

## Problem

1. **Finding good open-source software is scattered.** Apps live across GitHub, GitLab, personal sites and awesome-lists, with inconsistent descriptions and no way to compare or try them side by side.
2. **Trying an app costs too much.** Evaluating an open-source app usually means cloning it, reading its README, and getting its dependencies running — just to discover whether it is worth it.
3. **Running it properly requires ops skill.** Deploying to a cloud means containers, networking, TLS, secrets, storage and upgrades. Many people who would benefit from self-hosting never get there.
4. **Providers lack a showcase.** Open-source authors have no common place to present an app with a working demo and a one-click path for others to deploy it.
5. **Commercial marketplaces are built around selling.** Cloud marketplaces are designed to bill, and their catalogs mix free and paid offerings with vendor lock-in.

DevBox.ai closes the gap from *"I found an interesting open-source app"* to *"I have my own instance running, under my control"*.

## Proposed outcome

### Core concepts

| Concept | Meaning |
|---|---|
| **App** | A listed open-source application: name, summary, description, category, tech tags, licence (SPDX), source repository, provider |
| **Release** | A deployable version of an app: an OCI container image pinned by digest, plus a **`devbox.yaml` manifest** declaring ports, environment variables, secrets, volumes, resources and health check (from M1) |
| **Public demo instance** | A DevBox-hosted instance of a release, offered by the provider for anyone to try. Isolated, resource-capped, and automatically expired |
| **Private instance** | An instance a user deploys and owns, with full management rights |
| **Deployment target** | Where a private instance runs: a **self-host bundle** the user runs themselves, or **the user's own cloud account**, on a cloud the user chooses |

### Roles

- **User** — browses, tries demos, deploys and manages private instances.
- **Provider** — any signed-in user who registers an app. Manages their own apps, releases and public demos. A listing starts as a **community listing**; it becomes **maintainer-verified** once the provider proves maintainer rights on its source repository (from M1). A verified maintainer can claim a community listing of their app. Only maintainer-verified apps may publish releases that power public demos (question 38).
- **Admin / moderator** — reviews reports, takes down apps or instances that break the rules.

### Milestones

Phases are an order, not a schedule. Requirements and design for every milestone live in `SPEC.md`; progress in `STATUS.md`.

| Milestone | What ships |
|---|---|
| **M0 — Catalog and accounts** | Sidebar portal; browse, search and app detail; sign-in; providers register and manage app listings; admin takedown; audit log |
| **M1 — Packaging and self-host** · **first public launch** | Releases with `devbox.yaml` and pinned image digests; manifest validation, licence check and vulnerability scan; maintainer verification and community listings; **"Deploy it yourself" bundle** (generated Compose file) — the first private-instance path |
| **M2 — Public demo instances** | DevBox-hosted runtime on Kubernetes; per-instance isolation, quotas, automatic expiry, per-instance subdomain and TLS; signed images required; egress blocked by default; abuse controls; demo budget cap |
| **M3 — Private instances in the user's cloud** | User connects a cloud account with federated, short-lived credentials and picks the cloud; DevBox provisions and manages the instance there; lifecycle actions in the portal |
| **M4 — Operate at scale** | More cloud adapters, upgrades between releases, backups, logs and metrics per instance |

**M0 is done when** a visitor can browse and search the catalog, a signed-in provider can register, edit, publish and unpublish an app listing, an admin can take a listing down, and every write is in the audit log — all covered by automated tests running in CI. M0 is not launched publicly; it runs locally and in a dev environment.

**The first public launch is M1** (question 37): a catalog alone does not meet success criterion 1, while M1 gives users a real path to their own instance at no hosting cost to DevBox. The catalog is seeded before launch by the project owner with community listings of well-known open-source apps.

### Categories and tech tags

Two ways to find an app:

- **Category — "what does it do?"** Exactly one per app, from a list owned by DevBox.ai.
- **Tech tags — "what is it built with?"** Any number, lowercase common names (`go`, `postgres`, `react`).

Initial categories, revisable:

| ID | Category |
|---|---|
| `dev-tools` | Developer Tools |
| `productivity` | Productivity |
| `ai-ml` | AI & Machine Learning |
| `data` | Data & Analytics |
| `content` | Content & Media |
| `collaboration` | Communication & Collaboration |
| `security` | Security & Identity |
| `ops` | Monitoring & Operations |

### The SPA and its sidebar

The sidebar is the portal's navigation, as in a cloud console:

```text
DevBox.ai
──────────────────
Home
Marketplace
Categories ▸
──────────────────
My instances        ← M1/M2
──────────────────
Provider
  My apps
  Register an app
──────────────────
Admin               ← admins only
```

Every page has a URL that reflects what is on screen, so links are shareable and reload-safe.

### Engineering practice

DevBox.ai is built through an **AI-native SDLC**: an AI agent is the primary implementer; the human is the product owner, director, reviewer and decision-maker. This is kept as an **engineering practice**, not a learning goal:

- Intent before spec, spec before code.
- Work scoped into changes a human can review in one sitting.
- `AGENTS.md` holds the agent's standing instructions and guardrails; `STATUS.md` is the shared record of what is built; `PROMPT_LOG.md` records every instruction given.
- **No change merges without human review and approval.** The human must be able to explain what a change does and why it is safe.

### Future product ideas — not committed

- **In-product deployment assistant.** An AI feature that helps users configure and troubleshoot deployments (e.g. explaining a failed provision, suggesting manifest values). Distinct from the agent that builds DevBox.ai, and with its own risks: prompt injection through app manifests and READMEs, and an LLM able to trigger infrastructure changes. See question 35.
- Ratings and reviews, provider verification badges, organisations and teams.

## Affected users and systems

**Users**

- **Users** — developers, self-hosters, small teams and curious visitors looking for open-source software to try and run. **The first audience is technical self-hosters** who already run Docker on a machine or server they control (question 39); users without ops skills (Problem 3) are served from M3, when DevBox deploys into their own cloud account.
- **Providers** — open-source maintainers who want a showcase, a working demo and an easy deploy path for their app. Maintainer verification starts with GitHub-hosted repositories (repository push or admin rights via GitHub sign-in); other forges follow later.
- **Admins / moderators** — initially the project owner.
- **The project owner** — product owner and reviewer of every change.

**Systems**

- **Portal frontend** — Vue SPA, TypeScript.
- **Control-plane API** — FastAPI: catalog, accounts, releases, instances.
- **Workers** — background jobs: release image scanning (from M1, on a Postgres job table); provisioning, expiry and reconciliation (from M2).
- **Database** — PostgreSQL.
- **Identity** — OAuth/OIDC sign-in (GitHub first).
- **Demo runtime** — DevBox-hosted Kubernetes cluster for public demo instances (M2).
- **Cloud adapters** — one per supported cloud, provisioning into the user's own account (M3).
- **Secrets management** — for platform secrets and any stored credentials.
- **Container images** — built and hosted by providers; referenced by digest.
- **CI** — GitHub Actions from the first commit.
- **AI agent** — builds the repo under `AGENTS.md`. Tool recorded in `TECH_STACK.md`.
- **Local dev environment** — WSL2 on Windows with Docker.

## Constraints

**Hard**

- **Only open-source apps.** Every listed app declares an OSI-approved licence and a public source repository.
- **DevBox.ai charges nothing.** No payments, commissions or resold capacity. Infrastructure costs are between a user and their cloud provider.
- **Security is a product requirement.** DevBox runs third-party code and may act inside users' cloud accounts. Isolation, least privilege, tenancy scoping and auditability are not optional. See `SECURITY.md`.
- **Users stay in control.** A private instance belongs to its owner; deleting it, or disconnecting a cloud account, is always possible from the portal.
- **No long-lived cloud credentials where federation is available.** Cloud access uses short-lived, federated credentials scoped to what DevBox needs.
- **Portal is Vue + FastAPI.** The left-sidebar SPA layout is the portal's defining shape.
- **EU data protection.** Personal data is minimised, deletable on request, and documented. DevBox-run infrastructure that stores personal data — portal, database, backups, demo cluster — runs in an **EU region** (question 29).
- **Provider images are untrusted.** A release is pinned by digest and vulnerability-scanned (M1); a release may power a public demo only if its image is also signature-verified, and demo instances have **no outbound internet access by default** (M2, question 40).
- **Demo hosting has a hard monthly cap.** When the cap is reached, no new demos start until the next month; running demos finish at their normal expiry (question 29).

**Soft / guiding**

- **Ship in milestones.** Each milestone is usable on its own; nothing is built for a later milestone except data-model decisions that would be expensive to change.
- **Boring technology.** Prefer well-understood, widely-operated components over novel ones.
- **Everything as code.** Infrastructure, configuration and policies live in the repo and are reviewed like code.
- **Tests are part of done**, from the first commit.
- **Documentation is part of done.** `STATUS.md`, `TECH_STACK.md` and `SECURITY.md` are updated with the change that affects them.
- **Agent-friendly repo.** Conventional structure, explicit naming, instructions in `AGENTS.md`.

## Success criteria

1. **Users get from discovery to a running instance.** Trying an app takes one click; deploying a private instance takes minutes, without writing infrastructure code.
2. **Providers choose to list here.** Registering an app and a release is straightforward enough that maintainers do it unprompted.
3. **It is safe to run.** No cross-tenant data access, no leaked credentials, abuse of demo instances contained by quotas and expiry, and incidents traceable through the audit log.
4. **It stays free.** No path in the product charges users; demo hosting costs stay within a known budget.
5. **It is maintainable by a small team with an AI agent.** Current docs, tests in CI, reviewed changes, reproducible infrastructure.

**Measurable targets** (question 41). Revisable; measured from the public launch (M1) unless stated:

| # | Target | Measure |
|---|---|---|
| S1 | Time to a running self-host instance | ≤ 10 minutes from "Deploy it yourself" to a healthy instance, on a machine that already runs Docker, for every reference example and seeded app |
| S2 | Time to a running demo (from M2) | ≤ 2 minutes from "Try it" to a reachable demo instance |
| S3 | Catalog size | ≥ 50 published apps within 6 months of launch |
| S4 | Providers choose to list | ≥ 10 maintainer-verified providers not invited by the owner within 6 months of launch |
| S5 | Safe to run | Zero open high or critical security findings at each milestone release; cross-tenant tests for every owned-data endpoint, always passing |
| S6 | Stays free | Demo hosting spend never exceeds the monthly cap; no charge to users anywhere in the product |

**Explicit non-goals.** Payments or billing of any kind; proprietary or paid apps; reselling cloud capacity; hosting private instances on DevBox-owned infrastructure; becoming a general-purpose PaaS.

## Questions and answers

Resolve as they become blocking; record the answers here. Numbering is stable — a resolved question keeps its number and stays visible.

### Resolved

**4. Python environment manager — `uv`.** _(2026-12-10, still valid)_ One tool for Python versions, environments and packages; lockfiles by default.

**11. Review ritual.** _(resolved 2026-12-12)_ Every change goes through a pull request reviewed and approved by the project owner. The agent's PR description states what changed, why, the risks, and the test evidence. Changes touching security-sensitive areas also get a security review (see `AGENTS.md`).

**17. Taxonomy — categories plus tech tags.** _(2026-12-12, list revised for the product)_ One category per app for "what does it do", free-form tags for "what is it built with".

**21. Where does an app's code live?** _(resolved 2026-12-12)_ In the provider's own repository. DevBox.ai stores a reference to it and pins release images by digest. This repo contains only reference example apps under `examples/`.

**22. How does an app describe itself?** _(resolved 2026-12-12)_ Listing metadata is entered in the portal (M0). Deployability is declared by a **`devbox.yaml` manifest** in the app's repository, attached to each release (M1).

**24. Who hosts and pays for public demo instances?** _(2026-12-12)_ **DevBox-hosted**, with strict quotas and automatic expiry. Provider-hosted demos at a registered URL were declined. DevBox therefore carries demo hosting cost; see question 29.

**25. First deployment target for private instances?** _(2026-12-12)_ **A self-host bundle first** (M1) — a generated Compose file the user runs on their own machine or server, at zero cost to DevBox — **then the user's own cloud account** (M3). Hosting private instances on DevBox-owned infrastructure was declined.

**26. Which cloud first?** _(2026-12-12)_ **Decided by users.** The user picks the cloud when connecting an account. The platform is designed around per-cloud adapters; which adapter is built first follows user demand (question 33).

**27. Frontend language and UI components — TypeScript and a component library.** _(2026-12-12)_ Supersedes questions 1 and 2. A product UI — forms, tables, wizards, consoles — benefits from both; the earlier reasons against them were about learning. The library is open (question 30).

**28. Security documentation — a dedicated `docs/SECURITY.md`.** _(2026-12-12)_ Threat model, security rules and review triggers, kept current alongside the code.

**19. AI-native SDLC — kept, as an engineering practice.** _(2026-12-10, reframed 2026-12-12)_ The prompt log, `AGENTS.md` and human-directed, agent-implemented workflow stay. They are justified by traceability and quality, not by learning.

**3. State management — Pinia from M0.** _(revised 2026-12-12)_ The signed-in session is needed from M0, so Pinia arrives with it.

**9. Testing — from the first commit.** _(revised 2026-12-12)_ Backend, frontend and end-to-end tests run in CI from the start.

The following were answered on 2026-12-13 (#016) by the agent, on the owner's delegation, and await owner review.

**37. Which milestone is the first public launch?** _(2026-12-13)_ **M1** — catalog plus the "Deploy it yourself" bundle. Launching at M0 (catalog only) was declined because it does not deliver the core promise; waiting for M2 (demos) was declined because it adds hosting cost and the hardest security work before any user feedback. The M0 scope is unchanged.

**38. Who may list an app?** _(2026-12-13)_ **Anyone, as a community listing; maintainers verify and claim.** Verification starts with GitHub repository push or admin rights. Only maintainer-verified apps can power public demos. "Anyone lists, unmarked" was declined (impersonation); "verified maintainers only" was declined (empty catalog at launch, non-GitHub apps excluded). Verification lands in M1, before launch; M0 is unaffected.

**39. Who is the first audience?** _(2026-12-13)_ **Technical self-hosters** with Docker, matching the M1 bundle. Users without ops skills are served from M3.

**40. How far are provider images trusted?** _(2026-12-13)_ **Pinned by digest and scanned for every release (M1); signature verification additionally required to power a demo (M2); demo egress blocked by default.** Accepting any image on isolation alone was declined as too weak for DevBox-hosted demos; DevBox building images from source was declined as too costly for now.

**41. What are the measurable success targets?** _(2026-12-13)_ S1–S6 under "Success criteria".

**30. Which Vue component library?** _(resolved by the owner 2026-12-13, #021)_ **PrimeVue in unstyled mode**, themed from the brand tokens, subject to a spike confirming it works under a strict CSP. Vuetify, Element Plus and Naive UI were declined (`TECH_STACK.md` §2). _Revised by the owner 2026-12-15 (#028):_ the spike showed PrimeVue injects styles at runtime and that 5.x is no longer open source, so the version is pinned to **4.5.5** (MIT) and the CSP allows its styles by exact hash.

### Superseded (2026-12-12)

Answers from the learning framings that no longer apply: **1** (JavaScript, replaced by 27), **2** (hand-written CSS without a library, replaced by 27 — brand tokens remain), **6**, **7**, **8**, **13**, **14** (box design), **10** (task size, folded into 11), **12** (deployment as a learning box — hosting DevBox itself is now question 29), **15** (simulated roles — real accounts from M0), **16** (launch links only — replaced by public demo instances), **18** (Hello / Echo as a portal app — it becomes a reference example under `examples/`), **20** (first foreign app), **23** (reachability checks — replaced by instance health checks).

### Still open

**5. API style.** REST with OpenAPI, versioned under `/api/v1`, is assumed. Do instance status updates need server-sent events or WebSockets in the portal (M2)?

**29. Where does DevBox.ai itself run, and what is the demo hosting budget?** _Partly answered 2026-12-13 (#016, agent decision awaiting owner review):_ an **EU region**; demos stop starting when a hard monthly cap is reached; a **starting cap of €150/month** is proposed for the owner to confirm before M2. **Still open:** which hosting provider, decided before the first public deployment (M1).

**31. Job runner for provisioning workflows.** A Redis-backed queue (ARQ or Celery) versus a durable workflow engine (Temporal). Decide before M2.

**32. Infrastructure-as-code tool for cloud adapters.** OpenTofu versus Pulumi. Decide before M3.

**33. Which cloud adapter ships first?** Follows user demand (question 26).

**34. Moderation policy and terms of service.** What may be listed, how reports are handled, takedown timelines, and the terms users and providers accept.

**35. In-product AI deployment assistant.** Worth building? Under what guardrails?

**36. DevBox.ai's own licence.** As an open-source portal, which licence — MIT, Apache-2.0, or AGPL-3.0?
