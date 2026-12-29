# Spec: Security requirements (§3)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §3 points here.

---

## 3. Security requirements (all milestones)

These turn `SECURITY.md` into checkable requirements. A pull request touching any area in `SECURITY.md` §7 carries a security note.

| ID | Requirement | Threat / rule | From |
|---|---|---|---|
| SEC-1 | Sign-in only through OAuth/OIDC. No passwords are stored, ever. | T1 | M0 |
| SEC-2 | Session ID: 256 random bits, stored as SHA-256 hash; cookie `__Host-devbox_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`. Rotated on sign-in; 14-day absolute and 24-hour idle expiry; deleted on sign-out. On localhost the `__Host-` prefix and `Secure` are dropped. | T1, NFR-2 | M0 |
| SEC-3 | CSRF: every `POST`, `PATCH`, `PUT`, `DELETE` requires `X-CSRF-Token` equal to the session's token (constant-time compare), and an `Origin` header matching the portal origin. | T3, NFR-3 | M0 |
| SEC-4 | OAuth `state` is 256 random bits, single-use, stored server-side, 10-minute expiry; PKCE is used where the provider supports it. The state is bound to the browser that started the sign-in: it is also set in a short-lived `HttpOnly`, `SameSite=Lax` cookie (`__Host-` and `Secure` on https), and the callback refuses a state that does not match that cookie, so a callback link made by someone else cannot sign a victim in to another account (login CSRF, D-20). The post-sign-in redirect accepts only relative paths inside the SPA. | T1 | M0 |
| SEC-5 | Rate limits: sign-in start and callback 10/min per IP; writes 60/min per user; reports 5/hour per user. Limits are stored in Postgres so they hold across API processes. | T1, T4, NFR-4 | M0 |
| SEC-6 | Response headers on every response: the CSP below, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`, `Permissions-Policy` denying camera, microphone, geolocation; HSTS (1 year, `includeSubDomains`) outside localhost. | T3, NFR-5 | M0 |
| SEC-7 | No `v-html` anywhere (ESLint `vue/no-v-html` set to error). User Markdown is parsed with raw HTML disabled and rendered to VNodes through an allowlist: paragraphs, headings 2–4, lists, emphasis, inline code, code blocks, blockquotes, tables, and links with `https:` or `mailto:` only. Images in Markdown render as a link, not an `<img>` (C-5). | T3 | M0 |
| SEC-8 | Every query on owned data goes through a service function that takes the acting user and scopes by owner. Route handlers never query owned tables directly; a test enforces this by import rules. | T2, rule 3 | M0 |
| SEC-9 | Every endpoint on owned data ships with a cross-tenant test: user B cannot read, list, modify or delete user A's resource, and gets 404 where existence would leak, 403 otherwise. | T2, rule 3 | M0 |
| SEC-10 | Every write to catalog, releases, instances, cloud connections, reports, sessions or roles produces an audit event in the same database transaction as the write. | rule 6, FR-13 | M0 |
| SEC-11 | Logs are structured JSON. A redaction filter removes values of keys matching `token`, `secret`, `password`, `authorization`, `cookie`, `code`, `state`, and anything shaped like a GitHub token. Request bodies are not logged. | T10, rule 1 | M0 |
| SEC-12 | CI runs secret scanning (gitleaks) on every push, `pip-audit` and `npm audit --audit-level=high`, and fails on findings. | T10, T11 | M0 |
| SEC-13 | Images are referenced by digest (`sha256:…`) everywhere they are stored or generated. Tags are display text. | T5, rule 5 | M1 |
| SEC-14 | Manifests are validated against `schemas/devbox.schema.json` before anything else reads them; unknown fields are rejected. | T5, rule 4 | M1 |
| SEC-15 | GitHub access tokens are held in memory for one request and revoked right after use. They are never written to the database, logs or job payloads. | T8, rule 1 | M0 |
| SEC-16 | Admin actions require a session younger than 12 hours (re-sign-in otherwise). | T1 | M0 |
| SEC-17 | **Fake GitHub for tests only** (D-16). CI and local tests sign in against a fake GitHub OAuth and API server, never real GitHub, so no real accounts or secrets are needed in CI. The GitHub OAuth and API base URLs are configuration; the app refuses to start when `ENVIRONMENT=production` and either URL is not `https://github.com` / `https://api.github.com`. A test proves the refusal. The fake server lives under `frontend/e2e/` and `backend/tests/` and is never packaged into a production image. | T1 | M0 |

**Content-Security-Policy** (production; development adds the Vite dev server):

```text
default-src 'self'; script-src 'self';
style-src 'self' 'sha256-Fd0QD0FqL+7/xbtxgLdOiaqgrzQ+aCPAt30l0g1PmgI='
  'sha256-UmtTyyLNQnYAvy909krSz5Ex3J0XukTxr54qJ6RJ2PA='
  'sha256-47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=';
img-src 'self' data:;
font-src 'self'; connect-src 'self'; form-action 'self' https://github.com;
frame-ancestors 'none'; base-uri 'none'; object-src 'none'
```

**Styles (D-1, revised 2026-12-15, #028).** The PrimeVue CSP spike showed that PrimeVue injects `<style>` elements at runtime even in unstyled mode (versions 4.5.5 and 5.0.6). Instead of `'unsafe-inline'`, `style-src` allows **exactly three hashes**: PrimeVue's two built-in styles (`base`, `virtualscroller`) and an empty `<style>` element (the third hash is SHA-256 of the empty string). With them, the spike page (DataTable, Dialog, Toast, ConfirmDialog, Stepper, Select, Tabs, Message, form inputs) ran with zero violations. PrimeVue is pinned to exactly **4.5.5**, the last MIT release: 5.x moved to a proprietary PrimeUI licence with a licence key and adds an inline-styled licence element. The hashes belong to that version — the e2e suite fails on any CSP violation (E1, change `001` plan), so an upgrade or a newly used component that changes them fails CI, and the list is updated in the same change. Scripts stay strict; inline `style` attributes stay blocked.
