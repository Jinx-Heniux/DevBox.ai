# Security: DevBox.ai

> Companion to [`INTENT.md`](./INTENT.md). This file records **what we protect, from whom, and the rules that follow**. Update it whenever a change adds an asset, an actor, a trust boundary or a control — in the same pull request.
>
> Status: initial threat model, written 2026-12-12 before any code exists (`PROMPT_LOG.md` #015). Controls are marked by the milestone that introduces them.

---

## 1. Why security is central

DevBox.ai does two things that are dangerous by nature:

1. **It runs code written by strangers.** Public demo instances execute provider-supplied container images on DevBox infrastructure (M2).
2. **It acts inside other people's cloud accounts.** Private instances are provisioned into users' AWS, Azure or GCP accounts (M3).

Either one, done carelessly, turns DevBox.ai into an attack platform. Security is therefore a hard constraint (`INTENT.md` → "Constraints"), not a later hardening pass.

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
| Anonymous visitor | Browses the catalog, starts demo sessions (M2) |
| Signed-in user | Manages own instances and cloud connections |
| **Malicious provider** | Registers an app or release with a harmful image or manifest |
| Compromised upstream | A legitimate app's image or dependency is backdoored |
| Attacker inside a demo instance | Has code execution in one container on the demo cluster |
| Insider / AI agent | Has repo access; may mis-handle secrets or infrastructure |

## 4. Trust boundaries

```text
browser ──(1)──► portal SPA + control-plane API ──(2)──► PostgreSQL
                         │
                         ├──(3)──► workers ──(4)──► demo cluster (untrusted workloads)
                         │                └──(5)──► user cloud accounts (federated)
                         └──(6)──► OAuth/OIDC identity provider
```

Every arrow crosses a boundary and must authenticate and validate. **Boundary 4 is the hardest**: workloads on the demo cluster are untrusted and must never reach the control plane, the database, the cloud metadata endpoint or each other.

## 5. Threats and controls

| # | Threat | Controls | From |
|---|---|---|---|
| T1 | Account takeover | OAuth/OIDC sign-in only (no passwords stored); server-side sessions in `HttpOnly`, `Secure`, `SameSite=Lax` cookies; session rotation on sign-in; rate-limited auth endpoints | M0 |
| T2 | Cross-tenant access (IDOR) | Every query on owned data is scoped by owner in the data-access layer, not in route handlers; tests that one user cannot read or modify another's resources | M0 |
| T3 | CSRF and XSS in the portal | CSRF protection on state-changing requests; Vue's escaping, no `v-html` on user content; Markdown rendered with a sanitiser; strict Content-Security-Policy | M0 |
| T4 | Malicious or misleading listing | Licence (SPDX, OSI-approved) and public repo required; report button; admin takedown; all listing changes audit-logged; listings shown as *community* until the provider proves maintainer rights on the source repository, and only maintainer-verified apps may power public demos (M1) | M0 |
| T5 | Malicious release image | Images pinned by digest, never by tag; vulnerability scan on every release; manifest schema validation; signature verification (e.g. cosign) required before a release may power a public demo (M2) | M1 |
| T6 | Container escape / lateral movement from a demo | Sandboxed runtime (gVisor or Kata); one namespace per instance; default-deny network policies; no access to cluster API or cloud metadata; non-root, read-only root filesystem, no privileged containers | M2 |
| T7 | Demo abuse (mining, spam, phishing) | CPU/memory/egress quotas; automatic expiry; per-visitor and global rate limits; no outbound internet access by default; hard monthly demo budget cap (no new demos once reached); abuse reporting and kill switch | M2 |
| T8 | Theft or misuse of cloud access | Federated, short-lived credentials (AWS role assumption with external ID, Azure workload identity federation, GCP workload identity federation); least-privilege role templates published for users to review; any unavoidable stored secret encrypted in a secrets manager; every use audit-logged; user can disconnect at any time | M3 |
| T9 | Provisioning beyond what the user approved | Plan shown to the user before apply; adapters limited to declared resource types; resources tagged with the instance ID; deletion removes everything tagged | M3 |
| T10 | Secrets leaking through code, logs or CI | No secrets in the repo; `.env` git-ignored, `.env.example` committed; secret scanning in CI; log redaction for tokens and credentials | M0 |
| T11 | Vulnerable dependencies | Lockfiles committed; automated dependency updates; dependency audit in CI | M0 |
| T12 | Prompt injection against an in-product AI assistant | Out of scope until question 35 is decided; if built, the assistant may never trigger infrastructure changes without explicit user confirmation | — |

## 6. Rules

These apply to every change, by a human or an agent.

1. **Never commit, print or log a secret**, token, private key or credential — including in tests, fixtures, docs and PR descriptions.
2. **Authorisation is checked on the server** for every request. The frontend hiding a button is not a control.
3. **Owned data is accessed only through owner-scoped queries.** A new endpoint on owned data ships with a cross-tenant test.
4. **Untrusted input is validated at the boundary** with Pydantic models; manifests are validated against a schema.
5. **Images are referenced by digest.** Tags are display information only.
6. **Every write to catalog, instances, cloud connections or roles produces an audit event**: who, what, when, from where.
7. **Infrastructure changes go through code** (IaC) and review. No unrecorded console changes.
8. **New dependencies are justified** in `TECH_STACK.md` and come from maintained, widely used projects.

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

- Collect the minimum: provider identity from the OAuth profile (id, handle, display name, email if granted).
- Users can delete their account; their private instances and cloud connections are removed first, their audit events are kept with personal fields removed.
- Retention periods for logs and audit events are set before launch.

## 9. Reporting vulnerabilities

Before the first public deployment: add a `SECURITY` policy to the repository with a private reporting channel (GitHub private vulnerability reporting) and a response commitment.
