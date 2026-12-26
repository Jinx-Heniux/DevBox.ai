# Spec: Architecture (§2)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §2 points here.

---

## 2. Architecture

### 2.1 Components

```text
                         ┌────────────────────────── DevBox control plane (EU region) ──────────────────────────┐
browser ──HTTPS──► SPA (static) + FastAPI /api/v1 ──► PostgreSQL                                               │
   │                     │        │                                                                          │
   │                     │        └──► job table ──► worker (M1: scans; M2: demos; M3: provisioning)          │
   │                     │                              │            │                     │                 │
   │                     └──► GitHub OAuth / API        │            │                     │                 │
   │                                                    ▼            ▼                     ▼                 │
   │                                       image registries   demo cluster (M2)    user cloud accounts (M3)  │
   │                                       (read-only pull)   untrusted workloads  via federated creds       │
   └──HTTPS──► demo instance on a separate domain (M2) ◄─────────┘                                            │
                                                                                                             ┘
```

| Component | First needed | Notes |
|---|---|---|
| Portal SPA (Vue 3 + TS) | M0 | Built to static files; served from the same origin as the API in every environment |
| Control-plane API (FastAPI) | M0 | Stateless; all state in Postgres |
| PostgreSQL | M0 | Only data store until M2 |
| Worker process | **M1** | Same codebase as the API (`backend/app/worker/`), separate process. Decided in D-13 (`DECISIONS.md`) |
| Job table (Postgres, `SKIP LOCKED`) | **M1** | Enough for scans in M1. Q31 decides whether M2 moves to ARQ/Celery/Temporal |
| Image scanner (Trivy) | M1 | Runs in the worker; pulls images, never runs them |
| Demo cluster | M2 | Kubernetes + gVisor in a separate account/project from the control plane |
| Cloud adapters | M3 | One per cloud, behind one interface (proposed change `004`) |
| OIDC token issuer | M3 | DevBox's own issuer, trusted by users' clouds for workload identity federation |

### 2.2 Trust boundaries

As in `SECURITY.md` §4, which now includes these two boundaries:

- **(7) worker → image registries.** Registries are untrusted. The worker pulls by digest only, with size and time limits, and never executes a pulled image.
- **(8) visitor browser → demo instance (M2).** Demo instances are served from a **separate registrable domain** (proposed change `003`, runtime design) so a malicious demo can never read or set portal cookies.

### 2.3 Repository layout delta

`TECH_STACK.md` §5 stays valid. Additions:

```text
backend/app/worker/            # job runner and job handlers (M1)
backend/app/manifest/          # devbox.yaml schema loading, validation, Compose generation (M1)
backend/app/cli.py             # admin bootstrap and operator commands (M0)
frontend/src/components/markdown/  # allowlisted Markdown → VNode renderer (M0)
frontend/public/fonts/         # self-hosted woff2 files (M0, D-2)
schemas/devbox.schema.json     # manifest schema v1 (M1)
examples/hello-echo/           # reference app: Dockerfile + devbox.yaml (M1)
SECURITY policy file (repo root, GitHub format)  # before M1 launch (SECURITY.md §9)
```
