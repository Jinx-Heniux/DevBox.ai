# Intent: change 004 — M3, private instances in the user's cloud

> **Status: proposed** — design direction, not build-ready, and not part of [`SPEC.md`](../../SPEC.md) yet. No `PLAN.md` until the blockers below are answered.
>
> Written 2026-12-22 (`PROMPT_LOG.md` #037) from the previous `SPEC.md` §10, §13.3 and §15 (C-8, C-9), drafted 2026-12-13 (#017). The founding intent is [`000-founding/INTENT.md`](../000-founding/INTENT.md).

## Intent

Let a user connect their own cloud account, pick the cloud, and have DevBox provision and manage a private instance there — with lifecycle actions in the portal and without the user writing infrastructure code.

## Problem

Running an app properly in a cloud needs ops skill — containers, networking, TLS, secrets, storage, upgrades (`SPEC.md` §1.2, Problem 3). The M1 bundle serves technical self-hosters; this change serves users without those skills.

## Proposed outcome

Deploying a private instance into the user's own cloud takes minutes, with a plain-language plan and cost estimate shown before anything is applied. The user stays in control: delete and disconnect are always possible.

### Requirement sketch

| ID | Requirement |
|---|---|
| FR-80 | A user connects a cloud account by deploying a DevBox-published, least-privilege trust template (role or federated identity) in their own account; the portal shows the template's full content before they deploy it. |
| FR-81 | Credentials are federated and short-lived: AWS role assumption with an external ID unique per connection; Azure and GCP workload identity federation trusting DevBox's OIDC issuer. No long-lived keys are accepted where federation exists. |
| FR-82 | Before any apply, the portal shows a plan in plain language — resources, region, estimated monthly cost **in the cloud provider's currency, labelled as an estimate billed by that provider** — and applies only after the user confirms (T9). |
| FR-83 | Every resource DevBox creates is tagged `devbox:instance-id` and `devbox:managed=true`; delete removes everything with the instance's tag and reports anything it could not remove. |
| FR-84 | Lifecycle actions: start, stop, restart, upgrade (M4), delete; logs view. Each action is audited with the cloud request ids. |
| FR-85 | **Disconnect is always available**, even with running instances. The portal warns, lists instances and resources still running in that account, and gives the commands or console links to remove them, because DevBox can no longer act there (C-8). |
| FR-86 | Instance secrets are generated inside the user's cloud (on first boot, or in the cloud's secret service) and never pass through DevBox. |

### Proposed first target [P, D-6]

A single VM in the user's account running the same Compose bundle M1 produces, plus a Caddy reverse proxy for TLS. It reuses the M1 artifact, behaves the same on every cloud, and keeps each adapter small. Managed container services (ECS, Container Apps, Cloud Run) can follow as further adapters.

### Adapter interface

`validate_connection` · `plan(instance_spec) → Plan` · `apply(plan)` · `status(instance)` · `start` · `stop` · `destroy(instance)` · `list_managed()` · `estimate_cost(plan)`. Adapters run only in the worker, with credentials obtained per job and never persisted.

### Security additions

DevBox's OIDC signing key and AWS identity are the most sensitive secrets in the system: stored in a managed KMS/HSM, never exportable, rotation procedure documented and tested. `SECURITY.md` must gain these assets and the issuer trust boundary in the change that introduces them.

### Data and API sketch

Tables reserved in `SPEC.md` §12.3: `instances` (with `kind` `private`), `deployment_targets`, `provision_plans`, `cloud_resources`. Endpoints: `POST /instances`, `GET /instances`, `GET /instances/{id}`, `POST /instances/{id}/start|stop|restart`, `DELETE /instances/{id}`, `GET /instances/{id}/logs`; `POST /deployment-targets`, `GET /deployment-targets`, `DELETE /deployment-targets/{id}`; `POST /instances/{id}/plan`, `POST /plans/{id}/confirm`. Instance states as in change 003.

## Affected users and systems

Users without ops skills, deploying into their own AWS, Azure or GCP account. New: one cloud adapter per supported cloud, DevBox's own OIDC token issuer, a secrets manager, an infrastructure-as-code tool run by the worker.

## Constraints

As in `SPEC.md` §1.7: users stay in control; no long-lived cloud credentials where federation exists; DevBox charges nothing (UX-15: "Billed by your cloud provider, not by DevBox.ai").

## Spec changes

When accepted, this change would add FR-80 – FR-86, build the M3 tables (§12.3), add the instance, deployment-target and plan endpoints to §13 and the matching pages to §14.1, and change `SPEC.md` §6.4 copy (step 3 "from M3").

## Open questions

- **Blocked by:** Q32 (IaC tool), Q33 (first cloud adapter), the secrets manager choice, D-6 (first target) and D-7 (takedown and private instances).
- **C-8 — "Disconnecting a cloud account is always possible" vs `SECURITY.md` T9 "deletion removes everything tagged".** After a disconnect DevBox cannot delete anything, so resources keep running and costing the user money. Proposed: disconnect is never blocked; the portal lists what is still running and how to remove it (FR-85). Cost: a user can end up with orphaned, billed resources. The alternative — refusing to disconnect until instances are deleted — breaks a hard constraint.
- **C-9 — Takedown vs user control.** What happens to private instances already running in users' clouds when an admin takes an app down is not defined. Proposed (D-7): DevBox never stops or deletes a user's private instance because of a takedown; it notifies the owner and disables upgrades and redeploys. Demos (DevBox's own infrastructure) are killed immediately. Cost: if a takedown is for malware, users keep running it unless they act.
