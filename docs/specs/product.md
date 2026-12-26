# Spec: Product background (§1.2, §1.4, §1.6)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §1.2 points here.

---

## 1. The product — background

### 1.2 Problem

1. **Finding good open-source software is scattered.** Apps live across GitHub, GitLab, personal sites and awesome-lists, with inconsistent descriptions and no way to compare or try them side by side.
2. **Trying an app costs too much.** Evaluating an open-source app usually means cloning it, reading its README, and getting its dependencies running — just to discover whether it is worth it.
3. **Running it properly requires ops skill.** Deploying to a cloud means containers, networking, TLS, secrets, storage and upgrades. Many people who would benefit from self-hosting never get there.
4. **Providers lack a showcase.** Open-source authors have no common place to present an app with a working demo and a one-click path for others to deploy it.
5. **Commercial marketplaces are built around selling.** Cloud marketplaces are designed to bill, and their catalogs mix free and paid offerings with vendor lock-in.

DevBox.ai closes the gap from *"I found an interesting open-source app"* to *"I have my own instance running, under my control"*.

### 1.4 Roles and users

- **User** — browses, tries demos, deploys and manages private instances. **The first audience is technical self-hosters** who already run Docker on a machine or server they control [AD]; users without ops skills (Problem 3) are served from M3, when DevBox deploys into their own cloud account.
- **Provider** — any signed-in user who registers an app. A listing starts as a **community listing**; it becomes **maintainer-verified** once the provider proves maintainer rights on its source repository (M1, GitHub first). A verified maintainer can claim a community listing of their app. Only maintainer-verified apps may publish releases that power public demos [AD].
- **Admin / moderator** — reviews reports, takes down apps or instances that break the rules. Initially the project owner.
- **The project owner** — product owner and reviewer of every change.

### 1.6 Affected systems

Portal frontend (Vue SPA, TypeScript) · control-plane API (FastAPI) · PostgreSQL · workers for background jobs (release scanning from M1; provisioning, expiry and reconciliation from M2) · identity through GitHub OAuth · demo runtime on a DevBox-hosted Kubernetes cluster (M2) · one cloud adapter per supported cloud (M3) · secrets management · provider-built container images referenced by digest · CI on GitHub Actions. Architecture in §2; technologies and versions in `TECH_STACK.md`.
