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

Access rests on **three roles**, which apply across the whole product, and **three relationships**, each between one user and one resource. A permission comes from a role, a relationship, or both, and from nothing else. "Provider" and "user" are not roles: any signed-in user can be the provider of one app and the owner of another app's instance at once.

**Roles**

| Role | Who | Can |
|---|---|---|
| **Visitor** | Anyone who is not signed in | Browse and search the catalog and read app pages (FR-2 – FR-5, FR-21, FR-22); download a self-host bundle (M1, FR-54). Starting a public demo needs sign-in (D-5, M2) |
| **Signed-in user** | Anyone who has signed in with GitHub (FR-6) | Everything a visitor can, plus: register an app, which makes them its provider (FR-8); report a listing (FR-16); verify a listing they provide, or claim someone else's listing of a repository they maintain (M1, FR-42, FR-44); start a public demo (M2, D-5); deploy and manage private instances (M3). Becoming a provider needs no separate sign-up or approval |
| **Admin / moderator** | Granted and revoked only by an operator command (FR-19); initially the project owner | Everything a signed-in user can, plus moderation: see apps that are not published (FR-5), review reports (FR-17), take down and restore any non-draft app (FR-12), approve community releases (M1, FR-34, D-8) [P], read the audit log (FR-20); manage unowned listings (FR-41) [P]; from M2, stop demo instances that break the rules (proposed, change `003`). Being an admin does not make someone the provider of another user's app or the owner of another user's instance |

**Relationships**

| Relationship | Held by | Recorded as | Grants |
|---|---|---|---|
| **Provider** of an app | The signed-in user who registered the app, or who later claimed it (FR-44) | `apps.provider_id` | Edit, publish and unpublish the app, and delete it while it is a draft (FR-10, FR-11); see it while it is not published (FR-5); see a takedown's reason (FR-12); create releases (M1, FR-30). An app whose provider deleted their account has no provider and is managed by admins (FR-41) [P] |
| **Verified maintainer** of an app | A provider who has proved push, maintain or admin rights on the app's GitHub repository (M1, FR-42 – FR-47) | `apps.listing_kind` = `maintainer_verified`, and a row in `maintainer_verifications` | The listing shows "Maintainer-verified" instead of "Community listing" (FR-18); releases built from a git tag need no admin approval (§8.3); claiming a community listing of the same repository (FR-44); only maintainer-verified apps may publish releases that power public demos (Q38). Checked again at every release; lost rights return the listing to community (FR-46) |
| **Owner** of an instance | The signed-in user who deployed it | `instances.owner_id` (reserved, §12.3) | Full control of the instance: start, stop, upgrade, configure, delete (M3) |

The server checks relationships, scoped by owner in the data-access layer (SEC-8, SEC-9).

**Who the people are.** "User" and "provider" remain the names for the two sides of the marketplace (§1.1):

- **Users** browse, try demos, and deploy and manage private instances. **The first audience is technical self-hosters** who already run Docker on a machine or server they control (Q39); users without ops skills (Problem 3) are served from M3, when DevBox deploys into their own cloud account.
- **Providers** are ideally an app's **maintainers** — people with push, maintain or admin rights on its source repository; contributing code alone does not make someone a maintainer. Anyone else may register an app too — a contributor, a fan, the project owner seeding the catalog — and it stays a **community listing** until a maintainer verifies it or claims it.
- **The project owner** — product owner and reviewer of every change.

### 1.6 Affected systems

Portal frontend (Vue SPA, TypeScript) · control-plane API (FastAPI) · PostgreSQL · workers for background jobs (release scanning from M1; provisioning, expiry and reconciliation from M2) · identity through GitHub OAuth · demo runtime on a DevBox-hosted Kubernetes cluster (M2) · one cloud adapter per supported cloud (M3) · secrets management · provider-built container images referenced by digest · CI on GitHub Actions. Architecture in §2; technologies and versions in `TECH_STACK.md`.
