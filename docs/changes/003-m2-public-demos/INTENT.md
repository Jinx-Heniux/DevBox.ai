# Intent: change 003 — M2, public demo instances

> **Status: proposed** — design direction, not build-ready, and not part of [`SPEC.md`](../../SPEC.md) yet. No `PLAN.md` until the blockers below are answered.
>
> Written 2026-12-22 (`PROMPT_LOG.md` #037) from the previous `SPEC.md` §9, §13.3 and §15 (C-10 – C-12), drafted 2026-12-13 (#017). The founding intent is [`000-founding/INTENT.md`](../000-founding/INTENT.md).

## Intent

Let anyone try an app with one click: a **public demo instance**, hosted by DevBox, isolated, resource-capped and deleted automatically after a short time.

## Problem

Trying an open-source app usually means cloning it and getting its dependencies running just to find out whether it is worth it (`SPEC.md` §1.2, Problem 2). The M1 bundle still asks for a machine with Docker. A demo removes that step, and gives providers a working showcase (Problem 4).

## Proposed outcome

≤ 2 minutes from "Try it" to a reachable demo instance (S2), with hosting spend that never exceeds the monthly cap (S6).

### Model

A demo is "shared by no one" and must be reachable in ≤ 2 minutes. This reads as **one short-lived instance per visitor request**, not one long-running shared instance per app. "Offered by the provider for anyone to try" could also mean one shared instance per app; per-visitor costs far more per try. **To confirm before this change is specified.**

### Requirement sketch

| ID | Requirement |
|---|---|
| FR-60 | A ready release of a **maintainer-verified** app whose images are **signature-verified** may be enabled for demos by its provider (Q38, Q40). |
| FR-61 | Signature verification uses Sigstore cosign keyless signatures; the certificate identity must be a GitHub Actions workflow in the app's verified repository (ties image trust to maintainer verification). |
| FR-62 | "Try it" starts a demo instance; the page shows provisioning steps (UX-10) and opens the instance when healthy. |
| FR-63 | Each demo has a TTL (manifest `demo.ttl_minutes`, max 60, default 30), visible as a countdown; it is deleted at expiry with all its data. |
| FR-64 | Limits [P]: 1 concurrent demo per user; 5 per user per day; a per-app and a global concurrency cap set by admins. |
| FR-65 | **Budget cap:** the worker keeps an estimated spend ledger per calendar month in EUR. When the estimate reaches the cap, no new demos start until the 1st of next month; running demos finish at their normal expiry. The cap is €150/month as proposed, pending owner confirmation. [AD] |
| FR-66 | Kill switches for admins: one demo, all demos of an app, all demos globally. Each is audited. |
| FR-67 | Demo instances have no outbound internet by default; the provider may list hostnames in `demo.egress`, which take effect only after admin approval, through an egress proxy that allows only those hosts. Egress blocked by default rests on Q40 (confirmed); the allowlist is a proposal (C-11). |

### Runtime design

- Kubernetes cluster in a **separate cloud account/project** from the control plane, EU region.
- One namespace per demo; `RuntimeClass` gVisor; Pod Security Admission `restricted`; non-root, read-only root filesystem, no privilege escalation, no service-account token mounted.
- `NetworkPolicy` default-deny in both directions; ingress only from the ingress controller; egress only to cluster DNS and the egress proxy. Cloud metadata endpoint blocked at node level.
- `ResourceQuota` and `LimitRange` per namespace from the manifest, capped by platform maxima.
- Demo hostnames on a **separate registrable domain** (`<random-id>.<demo-domain>`, ideally on the Public Suffix List), wildcard TLS via cert-manager DNS-01. Never a subdomain of the portal's domain (`SPEC.md` §2.2, boundary 8).
- The worker is the only component with cluster credentials, scoped to namespaces it labels; the API never talks to the cluster.
- Images are pulled by digest after signature verification at admission (policy controller), so a release that is not signed cannot run even if the worker is tricked.

### Instance state machine (shared with change 004)

```text
requested → provisioning → running ⇄ stopping / stopped / starting
any non-terminal state → deleting → deleted
provisioning | starting | stopping → failed → (retry) | deleting
public demos: expires_at reached → deleting
```

### Data and API sketch

Tables reserved in `SPEC.md` §12.3: `instances` (with `kind` `public_demo`), `demo_budget_months`. Endpoints: `POST /instances`, `GET /instances/{id}`, `DELETE /instances/{id}`, `POST /admin/demos/kill`.

## Affected users and systems

Visitors and signed-in users who try apps; providers who enable demos; admins who approve egress and use kill switches. New: a DevBox-hosted Kubernetes cluster, an egress proxy, an admission policy controller, cosign verification, a demo domain with wildcard TLS. `SECURITY.md` gains the demo cluster as an asset and its boundaries in the change that builds it.

## Constraints

As in `SPEC.md` §1.7: provider images are untrusted; signature-verified images only; no outbound internet by default; a hard monthly hosting cap; EU region.

## Spec changes

When accepted, this change would add FR-60 – FR-67, build the `instances` and `demo_budget_months` tables (§12.3), add the instance and demo-admin endpoints to §13, and add "My instances" and the demo pages to §14.1. It would also change `SPEC.md` §6.4 copy (step 2 "Available now") and FR-21.

## Open questions

- **Blocked by:** Q29 (hosting provider and confirmed budget), Q31 (job runner), Q5 (status transport; polling proposed in UX-10), and the demo model above. D-5 (who may start a demo) was decided on 2026-12-27: sign-in required (`DECISIONS.md`).
- **C-10 — "One-click try" and anonymous demos vs abuse control and GDPR.** `SECURITY.md` lists anonymous visitors starting demos, and S2 promises one click. Per-visitor limits for anonymous users need IP tracking (personal data) and are easy to evade; anonymous demos are a phishing and mining vector. Proposed (D-5): sign-in required to start a demo; one click after that. Cost: a sign-in step for first-time visitors, departing from `SECURITY.md` §3 as written. **Resolved 2026-12-27 (`PROMPT_LOG.md` #047):** sign-in required (D-5); `SECURITY.md` §3 updated; recorded in `DECISIONS.md` §3.
- **C-11 — Demo egress blocked by default vs apps that need the internet** (OAuth, email, package or model downloads). Many apps will not work as demos. Proposed: provider-declared, admin-approved egress allowlist through a proxy (FR-67). Cost: admin review load; some apps will never be demo-able; S2 applies only to apps that work without egress.
- **C-12 — €150/month demo cap vs a managed Kubernetes cluster's fixed cost.** A cluster's control plane, nodes, load balancer and egress proxy have a baseline monthly cost before any demo runs; depending on the provider, it can use most of the cap. Needs real costing once the provider is chosen (Q29); the cap may allow only a handful of concurrent demos.
