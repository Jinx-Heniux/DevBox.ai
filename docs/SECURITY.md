# Security: DevBox.ai

> Companion to [`SPEC.md`](./SPEC.md). This file records **what we protect, from whom, and the rules that follow**. Update it whenever a change adds an asset, an actor, a trust boundary or a control — in the same pull request.
>
> Status: initial threat model, written 2026-12-12 before any code exists (`PROMPT_LOG.md` #015); aligned with `SPEC.md` on 2026-12-13 (#020) where no owner decision was pending.  Application database role and T15 added 2026-12-16 (#029, M0 step 4); SPA served by the API, npm supply-chain controls and the Markdown renderer added 2026-12-16 (#031, M0 steps 5–6). Link check on provider URLs outside Markdown added 2026-12-21 (#035). Actors aligned with the roles in `SPEC.md` §1.4 and D-5 on 2026-12-27 (#047). GitHub sign-in, sessions, CSRF, rate limits and the test-only fake GitHub added 2026-12-28 (#049, M0 step 7). Controls are marked by the milestone that introduces them. Detailed requirements are `SEC-n` and `PRIV-n` in `SPEC.md` §3–§4 (`docs/specs/security-requirements.md`, `docs/specs/privacy.md`).

---

## 1. Why security is central

DevBox.ai does two things that are dangerous by nature:

1. **It runs code written by strangers.** Public demo instances execute provider-supplied container images on DevBox infrastructure (M2).
2. **It acts inside other people's cloud accounts.** Private instances are provisioned into users' AWS, Azure or GCP accounts (M3).

Either one, done carelessly, turns DevBox.ai into an attack platform. Security is therefore a hard constraint (`SPEC.md` §1.7), not a later hardening pass.

## 2. Assets

| Asset | Why it matters |
|---|---|
| User accounts and sessions | Takeover gives control over a user's instances and cloud connections |
| **Cloud connections** (federated trust, any stored credentials) | The most sensitive asset: access to infrastructure the user pays for |
| Catalog integrity | A tampered listing or release can push malicious images to many users |
| DevBox infrastructure (API, database, demo cluster) | Compromise affects every user; demo cluster abuse costs money |
| Instance data | Data users put into their private instances |
| Audit log | Needed to investigate any of the above |
| Personal data | Names, emails, IPs — subject to GDPR |

## 3. Actors

| Actor | Capability |
|---|---|
| Anonymous visitor | Browses and searches the catalog; downloads self-host bundles (M1). Cannot start demos: sign-in is required (D-5) |
| Signed-in user | Registers and manages own app listings (the provider of those apps), reports listings, verifies listings (M1), starts demos (M2), manages own instances and cloud connections (M3). What a user may do with an app or instance follows from their relationship to it (`SPEC.md` §1.4) |
| Admin / moderator | Granted only by an operator command (FR-19); handles reports, takes down and restores apps, approves community releases (M1), reads the audit log. A stolen admin session is the highest-value account takeover |
| **Malicious provider** | Registers an app or release with a harmful image or manifest |
| Compromised upstream | A legitimate app's image or dependency is backdoored |
| Attacker inside a demo instance | Has code execution in one container on the demo cluster |
| Insider / AI agent | Has repo access; may mis-handle secrets or infrastructure |

## 4. Trust boundaries

```text
browser ──(1)──► portal SPA + control-plane API ──(2)──► PostgreSQL
                         │
                         ├──(3)──► workers ──(4)──► demo cluster (untrusted workloads)
                         │                ├──(5)──► user cloud accounts (federated)
                         │                └──(7)──► image registries (untrusted, pull only)
                         └──(6)──► OAuth/OIDC identity provider

browser ──(8)──► demo instance, on a separate registrable domain (M2)
```

Every arrow crosses a boundary and must authenticate and validate. **Boundary 4 is the hardest**: workloads on the demo cluster are untrusted and must never reach the control plane, the database, the cloud metadata endpoint or each other.

- **Boundary 2 (from M0).** The API connects as the application role `devbox_app` (created by the migrations), never with schema rights: per-table least privilege, no `UPDATE`, `DELETE` or `TRUNCATE` on `audit_events`, no access to `alembic_version`. Migrations run as the database owner. In deployed environments the API's login role is only a member of `devbox_app`; locally the role is a connection default, so an injected `RESET ROLE` still lands on it.
- **Boundary 1 (from M0).** Outside local development the API process also serves the built SPA (`frontend/dist`), so the HTML, scripts, styles and fonts get the same security headers and CSP as the API, and the browser only ever talks to one origin. Unknown paths fall back to `index.html` except under `/api/`, `/docs` and `/openapi.json`; static file paths cannot leave `dist`. In development Vite serves the SPA and proxies `/api`.
- **Boundary 6 (from M0).** The API calls GitHub for sign-in: the code exchange, one profile call, and the token revocation, all from `backend/app/github.py`, with a 10-second timeout and no redirects followed. GitHub's answers are validated (Pydantic) before use; only id, login, name and avatar URL are kept (PRIV-1), and the email GitHub may send is dropped. The base URLs are configuration so tests can use a fake GitHub (SEC-17); `ENVIRONMENT=production` refuses to start unless they are `https://github.com` and `https://api.github.com`, the portal origin is `https`, and the OAuth credentials are set (`app/config.py`, tested in `tests/test_config.py`). The fake GitHub lives only in `backend/tests/` (and `frontend/e2e/` from step 7b) and is never packaged.
- **Boundary 7 (from M1).** Registries and the images in them are untrusted. Workers pull by digest only, with size and time limits, and never run a pulled image.
- **Boundary 8 (from M2).** Demo instances are served from a separate registrable domain, never a subdomain of the portal, so a demo cannot read or set portal cookies.

## 5. Threats and controls

| # | Threat | Controls | From |
|---|---|---|---|
| T1 | Account takeover | OAuth/OIDC sign-in only (no passwords stored, no scopes requested); OAuth `state` of 256 bits, single-use (deleted when used, committed before GitHub is called), 10-minute expiry, stored as a SHA-256 hash, bound to the browser that started the sign-in by a 10-minute `HttpOnly`, `SameSite=Lax` cookie the callback must match (login CSRF, D-20), with PKCE S256; the post-sign-in redirect accepts only relative SPA paths (no `//`, `\\`, control characters or `/api`); server-side sessions with a 256-bit id stored only as its SHA-256 hash, in an `HttpOnly`, `SameSite=Lax`, `Path=/` cookie that is `__Host-` and `Secure` on https; rotation on sign-in; 24-hour idle and 14-day absolute expiry, enforced on the server; sign-out deletes the row; rate-limited auth endpoints (10/min per IP, IP stored hashed and deleted within 2 hours, PRIV-1; known limit until the first deployment: the peer address is used and proxy headers are not trusted, so behind a reverse proxy all visitors would share one bucket, and IPv6 clients are counted per address, not per /64); GitHub access tokens used for one request, then revoked, never stored or logged (tests scan the database and logs after a sign-in); production refuses a non-GitHub OAuth server (SEC-17) | M0 |
| T2 | Cross-tenant access (IDOR) | Every query on owned data is scoped by owner in the data-access layer, not in route handlers; tests that one user cannot read or modify another's resources | M0 |
| T3 | CSRF and XSS in the portal | CSRF token on state-changing requests (per session, compared in constant time) plus an exact `Origin` match, both in one dependency (`require_writer`) that a test proves every `POST`/`PUT`/`PATCH`/`DELETE` route uses (`tests/test_write_routes.py`); the CSRF check runs before the write rate limit, so a forged request cannot use up a user's budget; Vue's escaping, no `v-html` anywhere; Markdown parsed with raw HTML off and rendered straight to VNodes through an allowlist (`frontend/src/components/markdown/render.ts`: only `https:` and `mailto:` links, images become links, headings h2–h4, no attributes copied from the source); provider URLs outside Markdown (`repo_url`, `homepage_url`) pass the same check in `ExternalLink` and render as plain text unless they are `https:` (`frontend/src/lib/urls.ts`, #035), tested against a fixture of known XSS payloads in unit and e2e tests; ESLint also forbids `innerHTML`/`outerHTML`; strict Content-Security-Policy: `style-src 'self'` plus three exact hashes for PrimeVue's runtime styles, no `'unsafe-inline'`, and an e2e test failing on any CSP violation (exact policy in `SPEC.md` §3; spike #028) | M0 |
| T4 | Malicious or misleading listing | Licence (SPDX, OSI-approved) and public repo required; report button, rate-limited per user; admin takedown; all listing changes audit-logged; listings shown as *community* until the provider proves maintainer rights on the source repository, and only maintainer-verified apps may power public demos (M1) | M0 |
| T5 | Malicious release image | Images pinned by digest, never by tag; vulnerability scan on every release; manifest schema validation; signature verification (e.g. cosign) required before a release may power a public demo (M2) | M1 |
| T6 | Container escape / lateral movement from a demo | Sandboxed runtime (gVisor or Kata); one namespace per instance; default-deny network policies; no access to cluster API or cloud metadata; non-root, read-only root filesystem, no privileged containers | M2 |
| T7 | Demo abuse (mining, spam, phishing) | CPU/memory/egress quotas; automatic expiry; per-visitor and global rate limits; no outbound internet access by default; hard monthly demo budget cap (no new demos once reached); abuse reporting and kill switch | M2 |
| T8 | Theft or misuse of cloud access | Federated, short-lived credentials (AWS role assumption with external ID, Azure workload identity federation, GCP workload identity federation); least-privilege role templates published for users to review; any unavoidable stored secret encrypted in a secrets manager; every use audit-logged; user can disconnect at any time | M3 |
| T9 | Provisioning beyond what the user approved | Plan shown to the user before apply; adapters limited to declared resource types; resources tagged with the instance ID; deletion removes everything tagged | M3 |
| T10 | Secrets leaking through code, logs or CI | No secrets in the repo; `.env` git-ignored, `.env.example` committed; secret scanning in CI, in `make check` and on every commit (lefthook `pre-commit` scans the staged changes, #041); the coding agent is denied reading or editing `.env` / `.env.*` by a Claude Code hook (`.claude/hooks/protect_env.py`); log redaction for tokens and credentials (sensitive keys and GitHub-token shapes); query strings and request bodies never logged; request ids generated server-side; HTTP client libraries that log full URLs limited to warnings | M0 |
| T11 | Vulnerable or tampered dependencies | Lockfiles committed; automated dependency updates; dependency audit in CI; CI actions and container images pinned to a full commit SHA or digest, never a moving tag; CI token read-only (`permissions: contents: read`) and checkout without persisted credentials; npm resolves only versions published at least 14 days ago and runs no dependency install scripts (`frontend/.npmrc`: `min-release-age=14`, `ignore-scripts=true`), exact versions saved; `npm audit --audit-level=high` in CI | M0 |
| T12 | Prompt injection against an in-product AI assistant | Out of scope until question 35 (`SPEC.md` §16.2) is decided; if built, the assistant may never trigger infrastructure changes without explicit user confirmation | — |
| T13 | Harmful or unsafe self-host bundle (the user runs a provider's images on their own machine) | Only releases that passed validation and scanning get a bundle; images by digest; generated Compose drops all capabilities except an allowlist, sets `no-new-privileges`, uses named volumes only and binds ports to `127.0.0.1`; manifests may not request privileged mode, host networking, host mounts or devices; the bundle names who packaged it; secret values are generated in the user's browser and never reach DevBox | M1 |
| T14 | Compromise through the image scanner (a crafted image attacks the worker that pulls and scans it) | Scanner runs in its own container with a limited database role and no access to user or session data; per-job time and size limits; scratch disk wiped after each job; pulled images are never run | M1 |
| T15 | Tampering with or erasing the audit trail through the application (SQL injection, a bug, a compromised API process) | `audit_events` is append-only for the application role (insert and select grants only, a test proves `UPDATE`/`DELETE`/`TRUNCATE` are refused); events are written in the same transaction as the change they describe; personal data kept out of `audit_events` in a separately deletable `audit_event_context` (PRIV-3); search input never reaches tsquery syntax (only letters and digits are passed through) | M0 |

## 6. Rules

These apply to every change, by a human or an agent.

1. **Never commit, print or log a secret**, token, private key or credential — including in tests, fixtures, docs and PR descriptions.
2. **Authorisation is checked on the server** for every request. The frontend hiding a button is not a control.
3. **Owned data is accessed only through owner-scoped queries.** A new endpoint on owned data ships with a cross-tenant test.
4. **Untrusted input is validated at the boundary** with Pydantic models; manifests are validated against a schema.
5. **Images are referenced by digest.** Tags are display information only.
6. **Every write to catalog, releases, instances, cloud connections, reports, sessions or roles produces an audit event**, in the same transaction as the write: who, what, when, from where.
7. **Infrastructure changes go through code** (IaC) and review. No unrecorded console changes. For the coding agent, a Claude Code hook (`.claude/hooks/bash_guard.py`, #041) always asks the owner before infrastructure, cloud or data-deleting commands, and refuses force-push, push to `main`, merging and skipping git hooks. It is a backstop for mistakes, not a sandbox.
8. **New dependencies are justified** in `TECH_STACK.md` and come from maintained, widely used projects.
9. **Third-party access tokens obtained for one operation** (for example GitHub maintainer verification) are held in memory for that request, revoked afterwards, and never stored, logged or put in a job payload.

## 7. Changes that need a security review

A pull request touching any of these needs an explicit security note in its description — threats considered, controls added, tests — and the owner's sign-off:

- authentication, sessions, roles or permissions
- any owned-data query or new owned resource
- cloud connections, credentials or secrets handling
- the demo runtime, network policies or sandboxing
- release ingestion, manifest parsing or image handling
- CI configuration, deployment pipelines or infrastructure code
- the audit log

## 8. Data protection

- Collect the minimum: GitHub sign-in requests no OAuth scopes; DevBox stores the GitHub id, handle and display name. No email is collected in M0 or M1 (decided 2026-12-13, #021).
- Visitors' browsers make no requests to third parties: fonts are self-hosted, provider avatars are shown as initials rather than loaded from GitHub, and there is no analytics.
- Users can delete their account; their private instances and cloud connections are removed first, their audit events are kept with personal fields removed.
- Retention periods for logs and audit events are set before launch.

## 9. Reporting vulnerabilities

Before the first public deployment: add a `SECURITY` policy to the repository with a private reporting channel (GitHub private vulnerability reporting) and a response commitment.
