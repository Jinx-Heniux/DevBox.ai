# Spec: Privacy requirements (§4)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §4 points here.

---

## 4. Privacy requirements (EU data protection)

| ID | Requirement | From |
|---|---|---|
| PRIV-1 | Personal data collected: GitHub numeric id, handle, display name, avatar URL (stored, never rendered: FR-6, PRIV-4); session IP and user agent; audit-event IP; a SHA-256 hash of the client IP in rate-limit counters, deleted within 2 hours (SEC-5, D-21). Nothing else. Email is not requested (no OAuth scopes). | M0 |
| PRIV-2 | All DevBox-run infrastructure storing personal data — portal, database, backups, logs, demo cluster — runs in an EU region. [AD] | M1 (first public deployment) |
| PRIV-3 | Audit events stay append-only and contain no direct personal data; IP, user agent and the actor's handle at the time live in `audit_event_context`, which is deleted after the retention period and when the actor's account is deleted. | M0 (schema), M1 (deletion) |
| PRIV-4 | The portal makes no requests to third parties from a visitor's browser: fonts, icons and avatars are served from the portal's own origin, and there is no analytics. | M0 |
| PRIV-5 | Retention [P]: sessions deleted at expiry; `audit_event_context` 90 days; application logs 30 days; database backups 30 days. Must be confirmed before M1 launch (`SECURITY.md` §8). | M1 |
| PRIV-6 | A signed-in user can download their data (profile, apps, releases, reports filed, their audit events) as JSON, and delete their account (FR-40, FR-41). | M1 |
| PRIV-7 | A privacy notice page lists what is collected, why, retention, processors (hosting provider, GitHub), and how to request deletion. | M1 |

No cookie banner is needed while the only cookie is the strictly necessary session cookie and there is no analytics. Adding analytics later changes that.
