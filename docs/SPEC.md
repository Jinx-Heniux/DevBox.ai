# Spec: DevBox.ai — requirements and design

> Companion to [`INTENT.md`](./INTENT.md) (why), [`TECH_STACK.md`](./TECH_STACK.md) (with what) and [`SECURITY.md`](./SECURITY.md) (what we protect). This file says **what we build and how**. Visual rules come from the project `brand` skill (`.claude/skills/brand`).
>
> Status: **Draft, 2026-12-13** (`PROMPT_LOG.md` #017). Supersedes the M0-only draft of 2026-12-12 (#015); M0 requirement IDs FR-1 – FR-15 and NFR-1 – NFR-12 keep their numbers and meaning, with the changes listed in §1.3. **Partly reviewed:** the M0-blocking decisions D-1 – D-4, D-13 and D-14 were decided by the owner on 2026-12-13 (#021); the rest of §16 is open. The Home page (FR-21, FR-22, §6.4, §14.1) follows mockup D, chosen by the owner on 2026-12-14 (#024, #025). The PrimeVue CSP spike ran on 2026-12-15 (#028); D-1 was revised to PrimeVue 4.5.5 with a style-hash allowlist (§3). M0 may start.

---

## 0. How to read this

| Part | Sections | Readiness |
|---|---|---|
| Summary and concerns | §1, §15, §16 | Read first. §15 lists the policy conflicts this spec cannot fully resolve |
| Cross-cutting rules | §2 architecture · §3 security · §4 privacy · §5 UX standards · §6 visual design | Apply to every milestone |
| **M0 — Catalog and accounts** | §7 | **Build-ready**; the M0 decisions are made (§16) and the PrimeVue CSP spike is done (§3) |
| **M1 — Packaging and self-host (first public launch)** | §8 | **Build-ready** for engineering; launch also needs the gates in §8.9 |
| M2 — Public demo instances | §9 | Design direction. Not build-ready; blocked by Q29, Q31 |
| M3 — Private instances in the user's cloud | §10 | Design direction. Not build-ready; blocked by Q32, Q33 |
| M4 — Operate at scale | §11 | Outline only |
| Data model, API, frontend, build order, traceability | §12 – §14, §17, §18 | Reference |

**Markers used in requirement tables**

- **[AD]** — depends on an answer the agent chose in #016 on the owner's delegation (Q37 – Q41, partial Q29). These are still awaiting owner review (`INTENT.md` → "Questions and answers"). If the owner changes one of those answers, every [AD] row needs another look.
- **[P]** — a design choice this spec proposes where `INTENT.md` and `SECURITY.md` are silent. Listed again in §16 for a decision.
- Requirement IDs are grouped by milestone so they stay stable: M0 `FR-1`–`FR-29`, M1 `FR-30`–`FR-59`, M2 `FR-60`–`FR-79`, M3 `FR-80`–`FR-94`, M4 `FR-95`+. Cross-cutting rules use `SEC-n`, `PRIV-n`, `UX-n`.

---

## 1. Summary

### 1.1 Skills and policies applied

| Asked for | What exists in the repo | How it was applied |
|---|---|---|
| Brand guidelines | `brand` skill | Loaded and applied to §6. Every brand colour pairing was measured against WCAG 2.2 AA (results in §6.2) |
| Security policies | `docs/SECURITY.md` (no skill) | §3 maps every threat T1 – T12 and rule 1 – 8 to requirements; §17 traces them |
| UX standards | **None found** — no skill, no document | §5 writes a UX standard from NFR-10, the existing M0 behaviour rules and WCAG 2.2 AA. **The owner should confirm it or supply the real one** (§15, C-1) |

The built-in `security-review` skill reviews code changes on a branch. There is no code yet, so it was not run; it applies to every pull request from M0 step 3 onward (§17).

### 1.2 Shape of the product, by milestone

```text
M0  catalog + accounts            local / dev only
M1  releases + self-host bundle   ← first public launch [AD]
M2  DevBox-hosted public demos    Kubernetes, sandboxed, budget-capped
M3  deploy into the user's cloud  federated credentials, per-cloud adapters
M4  upgrades, backups, metrics, more clouds
```

### 1.3 Changes to the previous M0 draft

| Change | Why |
|---|---|
| New apps are **community listings** (`listing_kind`), verification fields reserved | Q38 [AD]; avoids an M1 migration of meaning |
| **Report a listing** added to M0 (FR-16, FR-17) | `SECURITY.md` T4 lists the report button as an M0 control; the old draft had it out of scope |
| Markdown rendered **without `v-html`** (FR-5, SEC-7) | `SECURITY.md` T3 says "no `v-html` on user content" and also "Markdown rendered with a sanitiser"; only a VNode renderer satisfies both |
| GitHub sign-in asks for **no OAuth scopes**; email not collected (FR-6) | `SECURITY.md` §8 "collect the minimum"; nothing in M0 or M1 needs email |
| Provider avatars shown as **initials**, not loaded from GitHub (FR-6, PRIV-4), decided D-14 | Loading `avatars.githubusercontent.com` sends every visitor's IP to GitHub |
| Fonts **self-hosted** instead of loaded from Google's servers (§6.1), decided D-2 | EU data-protection constraint; supersedes the 2026-12-11 decision (C-2) |
| Audit storage split into an append-only event table and a deletable context table (FR-13, PRIV-3) | Reconciles "append-only" with "personal fields removed on account deletion" (§15.2) |
| Admin bootstrap command (FR-19) | The old draft never said how the first admin is created |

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
| Worker process | **M1** | Same codebase as the API (`backend/app/worker/`), separate process. See C-6 |
| Job table (Postgres, `SKIP LOCKED`) | **M1** | Enough for scans in M1. Q31 decides whether M2 moves to ARQ/Celery/Temporal |
| Image scanner (Trivy) | M1 | Runs in the worker; pulls images, never runs them |
| Demo cluster | M2 | Kubernetes + gVisor in a separate account/project from the control plane |
| Cloud adapters | M3 | One per cloud, behind one interface (§10.3) |
| OIDC token issuer | M3 | DevBox's own issuer, trusted by users' clouds for workload identity federation |

### 2.2 Trust boundaries

As in `SECURITY.md` §4, which now includes these two boundaries:

- **(7) worker → image registries.** Registries are untrusted. The worker pulls by digest only, with size and time limits, and never executes a pulled image.
- **(8) visitor browser → demo instance (M2).** Demo instances are served from a **separate registrable domain** (§9.3) so a malicious demo can never read or set portal cookies.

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

---

## 3. Security requirements (all milestones)

These turn `SECURITY.md` into checkable requirements. A pull request touching any area in `SECURITY.md` §7 carries a security note.

| ID | Requirement | Threat / rule | From |
|---|---|---|---|
| SEC-1 | Sign-in only through OAuth/OIDC. No passwords are stored, ever. | T1 | M0 |
| SEC-2 | Session ID: 256 random bits, stored as SHA-256 hash; cookie `__Host-devbox_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`. Rotated on sign-in; 14-day absolute and 24-hour idle expiry; deleted on sign-out. On localhost the `__Host-` prefix and `Secure` are dropped. | T1, NFR-2 | M0 |
| SEC-3 | CSRF: every `POST`, `PATCH`, `PUT`, `DELETE` requires `X-CSRF-Token` equal to the session's token (constant-time compare), and an `Origin` header matching the portal origin. | T3, NFR-3 | M0 |
| SEC-4 | OAuth `state` is 256 random bits, single-use, stored server-side, 10-minute expiry; PKCE is used where the provider supports it. The post-sign-in redirect accepts only relative paths inside the SPA. | T1 | M0 |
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

**Styles (D-1, revised 2026-12-15, #028).** The PrimeVue CSP spike showed that PrimeVue injects `<style>` elements at runtime even in unstyled mode (versions 4.5.5 and 5.0.6). Instead of `'unsafe-inline'`, `style-src` allows **exactly three hashes**: PrimeVue's two built-in styles (`base`, `virtualscroller`) and an empty `<style>` element (the third hash is SHA-256 of the empty string). With them, the spike page (DataTable, Dialog, Toast, ConfirmDialog, Stepper, Select, Tabs, Message, form inputs) ran with zero violations. PrimeVue is pinned to exactly **4.5.5**, the last MIT release: 5.x moved to a proprietary PrimeUI licence with a licence key and adds an inline-styled licence element. The hashes belong to that version — the e2e suite fails on any CSP violation (`PLAN.md` E1), so an upgrade or a newly used component that changes them fails CI, and the list is updated in the same change. Scripts stay strict; inline `style` attributes stay blocked.

---

## 4. Privacy requirements (EU data protection)

| ID | Requirement | From |
|---|---|---|
| PRIV-1 | Personal data collected: GitHub numeric id, handle, display name; session IP and user agent; audit-event IP. Nothing else. Email is not requested (no OAuth scopes). | M0 |
| PRIV-2 | All DevBox-run infrastructure storing personal data — portal, database, backups, logs, demo cluster — runs in an EU region. [AD] | M1 (first public deployment) |
| PRIV-3 | Audit events stay append-only and contain no direct personal data; IP, user agent and the actor's handle at the time live in `audit_event_context`, which is deleted after the retention period and when the actor's account is deleted. | M0 (schema), M1 (deletion) |
| PRIV-4 | The portal makes no requests to third parties from a visitor's browser: fonts, icons and avatars are served from the portal's own origin, and there is no analytics. | M0 |
| PRIV-5 | Retention [P]: sessions deleted at expiry; `audit_event_context` 90 days; application logs 30 days; database backups 30 days. Must be confirmed before M1 launch (`SECURITY.md` §8). | M1 |
| PRIV-6 | A signed-in user can download their data (profile, apps, releases, reports filed, their audit events) as JSON, and delete their account (FR-40, FR-41). | M1 |
| PRIV-7 | A privacy notice page lists what is collected, why, retention, processors (hosting provider, GitHub), and how to request deletion. | M1 |

No cookie banner is needed while the only cookie is the strictly necessary session cookie and there is no analytics. Adding analytics later changes that.

---

## 5. UX standards (all milestones)

This is the project's UX standard, adopted by the owner on 2026-12-13 (D-4, #021). It applies to every UI change.

| ID | Standard |
|---|---|
| UX-1 | **WCAG 2.2 level AA** in both light and dark themes, checked with axe in Playwright on every page (zero serious or critical violations). |
| UX-2 | **Every view has a URL.** Filters, pagination, tabs and selected items live in the path or query string; reload and back/forward restore the same view. |
| UX-3 | **Every data view has loading, empty and error states.** Loading shows skeletons after 300 ms (no flash for fast responses). Errors say what failed and offer **Try again**. |
| UX-4 | **Forms:** labels always visible (no placeholder-only labels); client-side checks for fast feedback; server 422 errors shown next to the field they belong to; on submit failure, focus moves to an error summary at the top that links to each field; what the user typed is never lost. |
| UX-5 | **Destructive actions** (delete, unpublish, take down, disconnect, delete account) open a confirmation dialog that names the object and the consequence. Irreversible ones also ask the user to type the object's name. |
| UX-6 | **Keyboard:** everything reachable in a logical order; a "Skip to content" link; visible focus ring 2 px `--focus` with 2 px offset, at least 3:1 against its background; dialogs trap focus and return it on close. |
| UX-7 | **Responsive:** no horizontal scroll from 360 px; sidebar collapses into a top bar with a menu button below 768 px; touch targets at least 24 × 24 px (WCAG 2.5.8), 44 × 44 px for primary actions. |
| UX-8 | **Status is never colour alone.** Every badge has a text label; icons have accessible names. |
| UX-9 | **Motion:** no animation over 200 ms; honour `prefers-reduced-motion` by removing transitions. |
| UX-10 | **Long-running work** (scans in M1, demos in M2, provisioning in M3) shows its current step from the server, survives a page reload, and never depends on the tab staying open. Status is polled every 3 s while a page is visible (Q5: SSE not needed until polling proves insufficient). |
| UX-11 | **Leaving DevBox:** links to source repositories, homepages and instances open in a new tab, are marked with an external-link icon and "(opens in a new tab)" for screen readers, and use `rel="noopener noreferrer"`. |
| UX-12 | **Feedback:** success is a short toast that disappears after 5 s and is announced through an `aria-live="polite"` region; errors stay inline until resolved. |
| UX-13 | **Time and numbers:** dates as absolute values in the user's locale with a relative hint ("12 Dec 2026 · 3 days ago"); identifiers, versions, digests and counts in `--font-mono`; money always with its currency (brand rule). |
| UX-14 | **Performance:** marketplace page Largest Contentful Paint under 2.5 s on a mid-range phone profile; any click gives visible feedback within 100 ms. |
| UX-15 | **Honest free product:** no upsell, no dark patterns. Where cloud costs exist (M3) the portal says who bills the user ("Billed by your cloud provider, not by DevBox.ai"). |

---

## 6. Visual design (brand)

All values live as custom properties in `frontend/src/styles/tokens.css`; the component library is themed from them. Components never use a raw hex value (lint rule: `stylelint` `color-no-hex` outside `tokens.css`).

### 6.1 Type

| Token | Font | Fallback | Used for |
|---|---|---|---|
| `--font-sans` | Instrument Sans 400, 500, 600 | `system-ui, sans-serif` | Headings and body |
| `--font-serif` | Instrument Serif 400 italic | `Georgia, serif` | The tagline and quotes only |
| `--font-mono` | JetBrains Mono 400 | `ui-monospace, monospace` | Slugs, tags, licence ids, versions, digests, timestamps, numbers in tables |

**Loading (decided, D-2):** the three families are the brand's Google Fonts families, but the `woff2` files are **self-hosted** from `frontend/public/fonts/` with `font-display: swap`, not loaded from `fonts.googleapis.com`. The fonts are under the SIL Open Font License, which allows this. Reason: loading from Google's servers sends each visitor's IP address to Google (a German regional court, Munich 2022, found this unlawful without consent) and would need CSP exceptions. See C-2.

Type scale (rem, 16 px base): 0.875 small · 1 body · 1.25 h3 · 1.5 h2 · 2 h1. Line height 1.5 for body, 1.2 for headings.

### 6.2 Colour

Contrast was measured for every brand pairing (WCAG 2.x relative luminance):

| Brand pairing as written | Ratio | AA small text (4.5) | AA large text / UI (3.0) |
|---|---|---|---|
| Midnight on Sea Green | 6.40 | pass | pass |
| Midnight on Marigold | 7.46 | pass | pass |
| Midnight on Coral | 5.13 | pass | pass |
| **White on Cerulean `#118AB2`** | **3.96** | **fail** | pass |
| **White on Raspberry `#EF476F`** | **3.62** | **fail** | pass |
| Sea Green / Marigold / Coral as text on white | 1.89 / 1.62 / 2.35 | fail | fail |
| White panel on light page `#F0F4F5` | 1.11 | — | — (decorative) |
| Black panel on dark page `#04232E` | 1.29 | — | — (decorative) |

Tokens (ratios against the panel colour of the same theme):

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#F0F4F5` | `#04232E` | Page background |
| `--panel` | `#FFFFFF` | `#000000` | Sidebar, main area, cards |
| `--ink` | `#073B4C` Midnight (12.1) | `#CDD8DB` Sea Mist (14.4) | Body text |
| `--ink-muted` | `#4A6B76` (5.7) | `#8FA3A9` (8.0) | Secondary text, labels |
| `--primary` | `#06D6A0` | `#06D6A0` | Primary button fill, active nav tint |
| `--on-primary` | `#073B4C` (6.4) | `#073B4C` (6.4) | Text on primary |
| `--secondary` / `--tertiary` | `#FFC145` / `#F78C6B` | same | Fills with Midnight text |
| `--primary-text` | `#037658` (5.6) | `#06D6A0` (11.1) | Sea Green used as text |
| `--secondary-text` | `#8A5C00` (5.8) | `#FFC145` (13.0) | Marigold used as text |
| `--tertiary-text` | `#B9330A` (5.9) | `#F78C6B` (8.9) | Coral used as text |
| `--info` | `#0C617D` (7.0) | `#27BAEA` (9.3) | Links, info text and fills under 24 px |
| `--info-fill-large` | `#118AB2` | `#118AB2` | Brand Cerulean, only behind white text ≥ 24 px or ≥ 18.66 px bold |
| `--alert` | `#C8113D` (5.8) | `#F4809C` (8.4) | Error text and error fills under 24 px |
| `--alert-fill-large` | `#EF476F` | `#EF476F` | Brand Raspberry, only behind white text ≥ 24 px or ≥ 18.66 px bold |
| `--control-border` | `#6B858E` (3.9) | `#6B858E` (5.4) | Borders of inputs, selects, checkboxes, table header underline — see C-4 |
| `--focus` | `#0C617D` | `#27BAEA` | Focus ring |

Dark mode follows `prefers-color-scheme`; no toggle in M0.

**Series and stages** (brand rule): Sea Green, Marigold, Coral; Cerulean fourth, Raspberry fifth. Used for scan severity summaries and instance lifecycle stages.

**Badges** (text label always present, UX-8):

| Badge | Fill | Text |
|---|---|---|
| `published` | Sea Green | Midnight |
| `draft` | Marigold | Midnight |
| `unpublished` | Sea Mist `#CDD8DB` | Midnight |
| `taken_down` | `--alert` `#C8113D` | white |
| Community listing | `--bg` on panel, with `--control-border` outline | `--ink` |
| Maintainer-verified (M1) | `--info` `#0C617D` + check icon | white |
| Scan: passed / warnings / rejected (M1) | Sea Green / Marigold / `#C8113D` | Midnight / Midnight / white |

### 6.3 Layout and surfaces

- CSS grid `264px 1fr`, 16 px gap and padding on `--bg`.
- Sidebar: sticky `--panel` card, 12 px radius. Wordmark "DevBox.ai" and tagline *Open-source apps, ready to run* in `--font-serif`. Groups (Browse · My instances · Provider · Admin) are separated by 24 px space and a small `--ink-muted` group heading — **not** by horizontal rules (brand: no single-line borders). The active item has a `--primary` tint at 16 % opacity with `--ink` text and a 600 weight, so it is not colour-only.
- Main: `--panel` card, 12 px radius, 32 px padding (16 px below 768 px).
- Panels and cards: rounded, no outline, no shadow, no one-edge borders, no gradients. In Windows forced-colours mode panels get a `1px solid transparent` outline so the system draws their edges (invisible otherwise) — C-4.
- Tables: rows separated by alternating `--bg` / `--panel` backgrounds instead of row lines; only the header row has the `--control-border` underline (a control boundary, not a panel edge — C-4).
- Dialogs: centred `--panel` card on a scrim of Midnight at 60 % opacity; no drop shadow.
- Spacing scale: 4, 8, 12, 16, 24, 32, 48.

### 6.4 Copy

Plain business English, short labels, no jargon, no exclamation marks. Actions are verbs ("Publish", "Download bundle"). No marketing slogans.

| Place | Text |
|---|---|
| Home heading | DevBox.ai |
| Home body | Find open-source apps, try them, and run your own copy. Free to use. |
| Home search | Label (visually hidden): Search apps · Placeholder: For example: analytics, wiki, git · Button: Search |
| Home app count | *n* published apps |
| Home steps heading | How it works |
| Step 1 | **Find an app** — Search the catalog and read what each app does, its licence and where its source code lives. |
| Step 2 | **Try a demo** — Start a short-lived demo of the app before you install anything. |
| Step 3, M0 | **Run your own copy** — Download a bundle for your own machine, or deploy to your own cloud account. You keep full control. |
| Step 3, M1 – M2 | **Run your own copy** — Download a bundle and run it on your own machine. Deploying to your own cloud account is planned. You keep full control. |
| Step 3, from M3 | **Run your own copy** — Download a bundle for your own machine, or deploy to your own cloud account. You keep full control. |
| Step status | Available now · Planned |
| Home categories | Browse by category · All categories |
| Home recent apps | Recently published · See all apps |
| Home, no apps yet | No apps have been published yet. |
| Provider panel | **Maintain an open-source app?** — List it so people can find it. You need a GitHub account and a public source repository. · Button: Register an app |
| Categories page | Heading: Categories · Each item: *title*, *blurb*, *n* apps |
| Empty search | No apps match these filters. · Clear filters |
| Sign in | Sign in with GitHub |
| Register | Register an app |
| Draft notice | This app is a draft. Only you can see it. |
| Community notice | Community listing. Added by @handle, who has not shown they maintain this app. |
| Verified notice (M1) | Listed by a maintainer of the source repository. |
| Takedown notice | An administrator took this app down. Reason: *reason* |
| Report | Report this listing |
| Not found | There is no app called `slug`. · Back to marketplace |
| Load error | Could not load apps. · Try again |
| Bundle intro (M1) | Run this app on a machine with Docker. You need about 10 minutes. |
| Cost note (M3) | Your cloud provider bills you for these resources. DevBox.ai charges nothing. |
| Demo cap reached (M2) | Demos are paused until 1 January because this month's hosting budget is used up. You can still deploy it yourself. |

---

## 7. M0 — Catalog and accounts

**Goal:** a visitor can browse and search the catalog; a signed-in provider can register, edit, publish and unpublish a listing; an admin can take it down; every write is audited. Runs locally and in a dev environment only. Not launched publicly.

### 7.1 Scope

**In:** sidebar portal; browse, search, filter, app detail; GitHub sign-in and sign-out; provider listing management; reports; admin takedown, restore and report queue; audit log; Postgres with migrations; CI with every gate; `README.md` from clone to running stack.

**Out:** releases, manifests, bundles, verification (M1); account deletion and data export (M1, before launch); demos (M2); private instances and cloud connections (M3); ratings, screenshots upload, organisations, further sign-in providers, email notifications, a public deployment.

### 7.2 Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | Every page shows the left sidebar: Home, Marketplace, Categories; when signed in, Provider (My apps, Register an app); Admin for admins. "My instances" is not shown until M2 (D-9). |
| FR-2 | `/apps` lists **published** apps as cards: name, summary, category, tech tags, provider handle, and the listing badge (community / verified). |
| FR-3 | Search by text (`q`) over name, summary, description and tags; filter by category and by tech tag; filters combine with AND and are reflected in the URL. |
| FR-4 | Results are paginated (default 24, max 100 per page) and sorted by most recently published (default) or by name. |
| FR-5 | `/apps/:slug` shows: name, summary, description (Markdown rendered per SEC-7), category, tags, licence (SPDX id, linked to the SPDX page), source repository link, homepage link, provider handle, listing badge, last updated. Apps that are not published return 404 to everyone except their provider and admins. |
| FR-6 | **Sign in with GitHub**, requesting no OAuth scopes. First sign-in creates a user from the public profile: GitHub id, handle, display name, avatar URL (stored, not rendered — avatars display as initials, PRIV-4). The access token is discarded after the profile call (SEC-15). Handle and display name are refreshed at each sign-in. |
| FR-7 | Sign-out ends the server-side session and clears the cookie. |
| FR-8 | Any signed-in user can register an app: slug, name (≤ 80), summary (≤ 140), description (Markdown, ≤ 20 000), category, up to 10 tech tags, licence (SPDX id from the OSI-approved list, bundled as data and updated by a script), source repository URL (`https`, public), optional homepage URL (`https`). New apps are **drafts** and **community listings**. [AD] |
| FR-9 | Slugs are unique, lowercase, 3–40 characters, `[a-z0-9-]`, not starting or ending with `-`, no `--`, and not reserved (`new`, `admin`, `api`, `me`, `apps`, `provider`, `auth`, `docs`, `health`, `instances`, `releases`, `demo`, `devbox`, …). A slug cannot change after first publish. |
| FR-10 | A provider sees all their own apps at `/provider/apps` with status `draft`, `published`, `unpublished` or `taken_down`. |
| FR-11 | A provider can edit, publish and unpublish their own apps, and delete an app only while it is a draft. A provider cannot modify another provider's app. Publishing requires every field FR-8 marks as required. |
| FR-12 | An admin can take down any non-draft app with a required reason (10–500 chars); the provider sees the status and reason. Only an admin can restore, which returns the app to `unpublished`. |
| FR-13 | Every write records an audit event (SEC-10): actor, action, target type and id, timestamp, request id, changed fields (old and new values, excluding description bodies — a hash is stored instead). IP and user agent go to `audit_event_context` (PRIV-3). Actions: `user.sign_in`, `user.sign_out`, `app.create`, `app.update`, `app.publish`, `app.unpublish`, `app.delete`, `app.takedown`, `app.restore`, `report.create`, `report.resolve`, `admin.grant`, `admin.revoke`. |
| FR-14 | Categories come from `GET /api/v1/categories`; the frontend has no hard-coded list. Each category includes `app_count`, the number of **published** apps in it (drafts, unpublished and taken-down apps are never counted, so the count leaks nothing). |
| FR-15 | OpenAPI docs at `/docs` in development only; disabled when `ENVIRONMENT=production`. |
| FR-16 | **Report a listing.** A signed-in user can report a published app with a reason (`not_open_source`, `impersonation`, `malicious`, `broken_links`, `other`) and optional details (≤ 1 000). One open report per user per app. The reporter sees "Thanks, an administrator will review this." |
| FR-17 | Admins see open reports at `/admin/reports`, newest first, and resolve each as `dismissed` or `actioned` (with a link to the takedown). |
| FR-18 | Every card and detail page shows "Community listing" with the notice text from §6.4. (In M1, verified apps show "Maintainer-verified" instead.) |
| FR-19 | Admin rights are granted and revoked only by an operator command (`uv run python -m app.cli admin grant <github-handle>`), never through the API. The command writes an `admin.grant` audit event with actor `system`. Running it against anything other than a local or dev database needs the owner's approval (`AGENTS.md`). |
| FR-20 | `GET /api/v1/admin/audit` lists audit events with filters (`target_type`, `target_id`, `actor_id`, `action`, date range), paginated; the admin page shows them in a table. |
| FR-21 | **Home page** (`/`, mockup D: `docs/mockups/home-d-mix-a-c.html`). Sections in this order, copy from §6.4: (1) heading, body, a large centred search box that opens `/apps?q=…`, and the published-app count (`total` from `GET /apps`); (2) **How it works**: three steps in the brand series colours Sea Green, Marigold, Coral, each with a text status (UX-8) that follows the milestone — step 1 "Available now" from M0; step 3 "Planned" in M0 and "Available now" from M1, with its copy naming cloud deployment as planned until M3; step 2 "Planned" until M2; (3) **Browse by category**: every category as a tile with its `app_count`, linking to `/categories/:id`, plus "All categories" → `/categories`; (4) **Recently published**: the three most recently published apps as cards (FR-2, FR-18), plus "See all apps" → `/apps`; (5) the **provider panel** with "Register an app" → `/provider/apps/new`, shown to everyone — signed-out visitors go through sign-in (FR-6, `next=` the form) and land on the form. Sections 1, 3 and 4 have loading, empty and error states (UX-3); with no published apps, section 4 shows "No apps have been published yet." |
| FR-22 | **Categories page** (`/categories`): every category with title, blurb and `app_count`, in `sort_order`, each linking to `/categories/:id`. The sidebar's Categories item (FR-1) links here. |

### 7.3 Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Authorisation on the server for every request; owned-data access only through owner-scoped service functions (SEC-8). |
| NFR-2 | Sessions per SEC-2. |
| NFR-3 | CSRF per SEC-3. |
| NFR-4 | Rate limits per SEC-5. |
| NFR-5 | Security headers per SEC-6. |
| NFR-6 | Every request and response body declared with Pydantic models; frontend types generated from the OpenAPI schema; a CI step fails if the generated client is out of date. |
| NFR-7 | Every schema change is an Alembic migration; CI checks that models and migrations agree (`alembic check`) and that `upgrade` then `downgrade -1` then `upgrade` succeeds. |
| NFR-8 | No secrets in the repo; configuration via environment; `.env.example` documents every variable with a dummy value. |
| NFR-9 | Tests: every endpoint has API tests including permission and cross-tenant cases (SEC-9); key UI flows covered by Playwright; all gates in `TECH_STACK.md` §7 pass in CI. Backend line coverage ≥ 85 % on `services/` and `auth/`. |
| NFR-10 | Accessibility and responsiveness per UX-1, UX-6, UX-7. |
| NFR-11 | `GET /apps` responds in under 300 ms at p95 with 10 000 apps (local benchmark script committed). |
| NFR-12 | Local stack starts with `docker compose up -d` plus one command per side; no paid services. |
| NFR-13 | Structured JSON logs with a request id on every line, returned as `X-Request-Id` (SEC-11). |

### 7.4 Acceptance

M0 is done when, on a fresh clone, following only `README.md`:

1. Postgres, backend and frontend start; migrations apply; seed categories load.
2. A visitor browses `/apps`, searches, filters by category and tag, and opens a detail page.
3. Signing in with GitHub creates a user; the Provider section appears.
4. The user registers an app (draft), sees it under My apps, publishes it, and it appears in the marketplace with the "Community listing" badge.
5. A second user cannot edit, publish or delete it (API 403/404; UI offers no action), and can report it.
6. An operator grants admin with the CLI; the admin sees the report, takes the app down with a reason; it disappears from the marketplace; the provider sees the reason.
7. The audit log shows every step above, without IPs in `audit_events`.
8. axe reports no serious or critical violations on any M0 page in either theme.
9. CI is green on the pull request that completes M0.

---

## 8. M1 — Packaging and self-host · first public launch [AD]

**Goal:** a technical self-hoster [AD] finds an app, downloads a generated Compose bundle, and has a healthy instance in ≤ 10 minutes (S1). Providers publish releases; maintainers verify and claim listings. DevBox becomes publicly reachable.

### 8.1 Scope

**In:** releases with pinned digests and `devbox.yaml`; manifest schema and validation; vulnerability scanning; maintainer verification and claiming; community-packaged releases with admin approval; Compose bundle generation; account deletion and data export; privacy notice; first public deployment in an EU region.

**Out:** DevBox running any provider image; signature verification (M2); private registries; instances managed by DevBox; the "My instances" page (hidden until M2, D-9).

### 8.2 The `devbox.yaml` manifest, schema v1

JSON Schema at `schemas/devbox.schema.json`, versioned by `schema: devbox/v1`. Validation rejects unknown keys.

```yaml
schema: devbox/v1
license: AGPL-3.0-only            # must equal the listing's SPDX id
source: https://github.com/acme/notes
services:
  web:
    image: ghcr.io/acme/notes@sha256:3f1c…   # digest required; tag optional for display: ghcr.io/acme/notes:1.4.0@sha256:…
    entrypoint: true               # exactly one service is the HTTP entrypoint
    ports:
      - { name: http, container: 8080, protocol: http }
    env:
      - { name: NOTES_BASE_URL, description: Public URL of this instance, required: true, example: "http://localhost:8080" }
    secrets:
      - { name: NOTES_SECRET_KEY, description: Session signing key, generate: { bytes: 32, encoding: hex } }
    volumes:
      - { name: data, mount: /var/lib/notes }
    resources: { cpu: "0.5", memory: 512Mi }
    healthcheck: { http: { path: /healthz, port: http }, interval: 10s, timeout: 3s, retries: 5 }
    user: "10001"                  # non-root uid required
    read_only_root_fs: true
    depends_on: [db]
  db:
    image: docker.io/library/postgres@sha256:9a2e…
    env:
      - { name: POSTGRES_DB, value: notes }
    secrets:
      - { name: POSTGRES_PASSWORD, generate: { bytes: 24, encoding: base64url }, share_with: [web] }
    volumes:
      - { name: pgdata, mount: /var/lib/postgresql/data }
    resources: { cpu: "0.5", memory: 512Mi }
    healthcheck: { command: ["pg_isready", "-U", "postgres"] }
demo:                              # reserved for M2; accepted and stored, not used in M1
  ttl_minutes: 30
  egress: []                       # hostnames the demo needs; empty means none
```

Schema rules that matter for security:

- No `privileged`, `network_mode`, `pid`, `ipc`, host bind mounts, `devices`, or `cap_add` outside an allowlist (`NET_BIND_SERVICE`, `CHOWN`, `SETUID`, `SETGID`, `DAC_OVERRIDE`). Anything else fails validation.
- Every `image` must contain a digest. Registries limited to an allowlist in M1: `ghcr.io`, `docker.io`, `quay.io`, `registry.gitlab.com`. Public images only.
- Limits: ≤ 8 services, ≤ 50 env vars, ≤ 20 secrets, manifest ≤ 64 KiB.
- `user` must be a non-zero uid for the entrypoint service. Official database images that start as root are allowed for non-entrypoint services and flagged in the UI ("runs as root").

### 8.3 Releases

Two ways a release is created:

| Listing | Manifest source | Who creates | Goes live when |
|---|---|---|---|
| **Maintainer-verified** | Fetched by DevBox from the repository at a git tag (`devbox.yaml` at repo root, or a path the provider sets), with the resolved commit SHA recorded | The verified provider | Scan passes |
| **Community** | Pasted or uploaded in the portal by the listing's provider ("community-packaged") | The community provider | Scan passes **and an admin approves** [P] |

| ID | Requirement |
|---|---|
| FR-30 | A provider creates a release on their own app with a version (SemVer, unique per app) and either a git tag (verified) or a manifest (community). |
| FR-31 | The manifest is validated synchronously (SEC-14); validation errors return 422 with a JSON-pointer path per error, shown next to the matching line in the UI. |
| FR-32 | A valid release enters `scanning`; the worker resolves each image digest in the registry (must exist, ≤ 4 GiB compressed), runs Trivy, and stores a summary (counts per severity, list of fixable criticals). |
| FR-33 | Scan policy [P]: any **critical vulnerability with a fixed version available** → `rejected`; otherwise `ready` (verified) or `awaiting_approval` (community). Counts per severity are shown publicly on the release. |
| FR-34 | Admins see community releases awaiting approval at `/admin/releases`, with the manifest, image references and scan result, and approve or reject with a reason. |
| FR-35 | Release states: `validating → scanning → (ready \| awaiting_approval → ready \| rejected)`; any `ready` release `→ withdrawn` (provider or admin). Withdrawn releases stay visible to people who downloaded them, with a "withdrawn" notice and reason. |
| FR-36 | Ready releases are rescanned weekly by the worker; new fixable criticals add a warning on the release and notify the provider in the portal. They are not withdrawn automatically. |
| FR-37 | The app detail page gains a **Releases** tab (version, date, scan summary, packaged by maintainer or community) and a **Deploy it yourself** button on the latest ready release. |

### 8.4 Maintainer verification and claiming

| ID | Requirement |
|---|---|
| FR-42 | A provider can verify a listing whose `repo_url` is on `github.com`. DevBox starts a fresh GitHub OAuth flow (step-up, no extra scopes), calls `GET /repos/{owner}/{repo}` with the user's token, and checks `permissions.push`, `maintain` or `admin`. The token is then revoked (SEC-15). |
| FR-43 | On success the listing becomes `maintainer_verified`, recording the GitHub repository id (not only its name, so a renamed or transferred repo is detected), the permission seen, and the time. |
| FR-44 | **Claim:** if the verifying user is not the listing's current provider, the listing transfers to them. The previous provider keeps no rights, sees a notice on their My apps page, and keeps authorship credit on community-packaged releases they made. |
| FR-45 | A second listing for the same GitHub repository id cannot be verified; the admin merges or removes duplicates. |
| FR-46 | Verification is re-checked when the provider creates a release (same step-up flow). If the permission is gone, the listing returns to community and the release is refused. |
| FR-47 | Listings on other forges stay community listings until a later milestone adds their verification. |

### 8.5 Self-host bundle

| ID | Requirement |
|---|---|
| FR-50 | `GET /releases/{id}/bundle` returns, for a ready release, a generated `compose.yaml` and a `.env.template` listing every env var and secret with its description. |
| FR-51 | The generated Compose file: images by digest; `security_opt: [no-new-privileges:true]`; `cap_drop: [ALL]` plus the manifest's allowlisted adds; `read_only` and `tmpfs: /tmp` where the manifest says so; named volumes only; health checks from the manifest; **published ports bound to `127.0.0.1`** by default, with a comment explaining how to expose them through a reverse proxy; a header comment naming the app, release, DevBox URL and "packaged by maintainer / community member @handle". |
| FR-52 | **Secrets never pass through DevBox.** The browser fills secret values with `crypto.getRandomValues` and offers `.env` as a download built in the browser. The server never receives, logs or stores generated values. |
| FR-53 | The bundle page shows three steps with copy buttons: download both files into an empty folder; `docker compose up -d`; open `http://localhost:<port>`. Plus how to stop, upgrade (download the new release's file) and remove (`docker compose down -v`, with a warning that `-v` deletes data). |
| FR-54 | Bundles download without sign-in. Download counts per release are kept as a number only, with no personal data. |
| FR-55 | The `examples/hello-echo` reference app has a Dockerfile, a `devbox.yaml` and a CI job that builds it, generates its bundle, runs it with Docker Compose and waits for healthy — the automated check for S1. |

### 8.6 Accounts and data rights

| ID | Requirement |
|---|---|
| FR-40 | **Export my data:** `GET /me/export` returns a JSON file per PRIV-6. |
| FR-41 | **Delete my account** (UX-5 type-to-confirm). Sessions deleted; drafts deleted; published or unpublished listings become **unowned community listings** managed by admins [P]; `audit_event_context` rows for the user deleted; `users` row anonymised (handle and names replaced by `deleted-user-<short-id>`, GitHub id removed). Audit events remain with the anonymous actor id. |

### 8.7 Other M1 requirements

| ID | Requirement |
|---|---|
| FR-56 | Privacy notice page (PRIV-7) and terms page (content from Q34) linked in the sidebar footer. |
| FR-57 | A `SECURITY` policy file in the repository with GitHub private vulnerability reporting enabled (`SECURITY.md` §9). |
| FR-58 | Rate limits extended: release creation 10/hour per user; bundle generation 60/min per IP. |
| NFR-30 | The worker runs scans in its own container with its own database role, which can only claim and update rows in `jobs` and write scan results to `releases` and `release_images`. It never receives the API's database credentials or any session or user tables. Each job has a 15-minute timeout and a scratch disk wiped afterwards. |
| NFR-31 | Public deployment: one API process group behind TLS, Postgres with daily encrypted backups, all in an EU region; infrastructure as code under `deploy/`; no console changes (`SECURITY.md` rule 7). Applying it needs the owner's approval each time (`AGENTS.md`). |
| NFR-32 | Uptime target for the portal: 99 % monthly (a small-team target; no on-call). |

### 8.8 M1 acceptance

1. A verified provider creates a release from a tag; it scans and becomes ready; the bundle runs healthy on a clean Docker host in ≤ 10 minutes (S1), for `hello-echo` and every seeded app.
2. A community release waits for admin approval and is labelled community-packaged everywhere.
3. A manifest requesting `privileged` or an image without a digest is rejected with a pointer to the offending line.
4. A maintainer claims a community listing; the previous provider loses edit rights; audit shows the transfer.
5. Account deletion and export work as specified; cross-tenant tests cover every new endpoint.
6. No generated secret appears in any server log or database row (test greps logs and the DB after a bundle run).

### 8.9 Launch gates (must be true before the public deployment)

These are product and operations decisions, not engineering tasks. The launch is blocked until each is done:

- Hosting provider chosen in an EU region (Q29).
- Terms of service and moderation policy written (Q34).
- DevBox.ai's own licence chosen (Q36) — the repository is public at launch.
- Retention periods confirmed (PRIV-5); privacy notice published.
- Security review of M1 against T1 – T5, T10, T11 with no open high or critical findings (S5).
- Catalog seeded by the owner with community listings and community-packaged releases.

---

## 9. M2 — Public demo instances (design direction, not build-ready)

Blocked by: hosting provider and confirmed budget (Q29), job runner (Q31), status transport (Q5, polling proposed in UX-10), and decision D-5 (who may start a demo).

### 9.1 Model

The intent describes a demo as "shared by no one" and targets ≤ 2 minutes from "Try it" to a reachable instance (S2). This spec reads that as **one short-lived instance per visitor request**, not one long-running shared instance per app (§15.3).

### 9.2 Requirements sketch

| ID | Requirement |
|---|---|
| FR-60 | A ready release of a **maintainer-verified** app whose images are **signature-verified** may be enabled for demos by its provider. [AD] |
| FR-61 | Signature verification uses Sigstore cosign keyless signatures; the certificate identity must be a GitHub Actions workflow in the app's verified repository (ties image trust to maintainer verification). |
| FR-62 | "Try it" starts a demo instance; the page shows provisioning steps (UX-10) and opens the instance when healthy. |
| FR-63 | Each demo has a TTL (manifest `demo.ttl_minutes`, max 60, default 30), visible as a countdown; it is deleted at expiry with all its data. |
| FR-64 | Limits [P]: 1 concurrent demo per user; 5 per user per day; a per-app and a global concurrency cap set by admins. |
| FR-65 | **Budget cap:** the worker keeps an estimated spend ledger per calendar month in EUR. When the estimate reaches the cap, no new demos start until the 1st of next month; running demos finish at their normal expiry. The cap is €150/month as proposed, pending owner confirmation. [AD] |
| FR-66 | Kill switches for admins: one demo, all demos of an app, all demos globally. Each is audited. |
| FR-67 | Demo instances have no outbound internet by default; the provider may list hostnames in `demo.egress`, which take effect only after admin approval, through an egress proxy that allows only those hosts. [AD] |

### 9.3 Runtime design

- Kubernetes cluster in a **separate cloud account/project** from the control plane, EU region.
- One namespace per demo; `RuntimeClass` gVisor; Pod Security Admission `restricted`; non-root, read-only root filesystem, no privilege escalation, no service-account token mounted.
- `NetworkPolicy` default-deny in both directions; ingress only from the ingress controller; egress only to cluster DNS and the egress proxy. Cloud metadata endpoint blocked at node level.
- `ResourceQuota` and `LimitRange` per namespace from the manifest, capped by platform maxima.
- Demo hostnames on a **separate registrable domain** (`<random-id>.<demo-domain>`, ideally on the Public Suffix List), wildcard TLS via cert-manager DNS-01. Never a subdomain of the portal's domain.
- The worker is the only component with cluster credentials, scoped to namespaces it labels; the API never talks to the cluster.
- Images are pulled by digest after signature verification at admission (policy controller), so a release that is not signed cannot run even if the worker is tricked.

### 9.4 Instance state machine (shared with M3)

```text
requested → provisioning → running ⇄ stopping / stopped / starting
any non-terminal state → deleting → deleted
provisioning | starting | stopping → failed → (retry) | deleting
public demos: expires_at reached → deleting
```

---

## 10. M3 — Private instances in the user's cloud (design direction, not build-ready)

Blocked by: IaC tool (Q32), first cloud adapter (Q33), secrets manager choice, and decisions D-6, D-7.

### 10.1 Requirements sketch

| ID | Requirement |
|---|---|
| FR-80 | A user connects a cloud account by deploying a DevBox-published, least-privilege trust template (role or federated identity) in their own account; the portal shows the template's full content before they deploy it. |
| FR-81 | Credentials are federated and short-lived: AWS role assumption with an external ID unique per connection; Azure and GCP workload identity federation trusting DevBox's OIDC issuer. No long-lived keys are accepted where federation exists. |
| FR-82 | Before any apply, the portal shows a plan in plain language — resources, region, estimated monthly cost **in the cloud provider's currency, labelled as an estimate billed by that provider** — and applies only after the user confirms (T9). |
| FR-83 | Every resource DevBox creates is tagged `devbox:instance-id` and `devbox:managed=true`; delete removes everything with the instance's tag and reports anything it could not remove. |
| FR-84 | Lifecycle actions: start, stop, restart, upgrade (M4), delete; logs view. Each action is audited with the cloud request ids. |
| FR-85 | **Disconnect is always available**, even with running instances. The portal warns, lists instances and resources still running in that account, and gives the commands or console links to remove them, because DevBox can no longer act there (C-8). |
| FR-86 | Instance secrets are generated inside the user's cloud (on first boot, or in the cloud's secret service) and never pass through DevBox. |

### 10.2 Proposed first target [P, D-6]

A single VM in the user's account running the same Compose bundle M1 produces, plus a Caddy reverse proxy for TLS. It reuses the M1 artifact, behaves the same on every cloud, and keeps each adapter small. Managed container services (ECS, Container Apps, Cloud Run) can follow as further adapters.

### 10.3 Adapter interface

`validate_connection` · `plan(instance_spec) → Plan` · `apply(plan)` · `status(instance)` · `start` · `stop` · `destroy(instance)` · `list_managed()` · `estimate_cost(plan)`. Adapters run only in the worker, with credentials obtained per job and never persisted.

### 10.4 Security additions

DevBox's OIDC signing key and AWS identity are the most sensitive secrets in the system: stored in a managed KMS/HSM, never exportable, rotation procedure documented and tested. `SECURITY.md` must gain these assets and the issuer trust boundary in the change that introduces them.

---

## 11. M4 — Operate at scale (outline)

More cloud adapters by demand (Q33); upgrade between releases with a pre-upgrade backup and rollback; scheduled backups to the user's own storage; per-instance logs and metrics; OpenTelemetry, Prometheus and Grafana for DevBox itself (`TECH_STACK.md`).

---

## 12. Data model

Only the tables of the milestone being built are created. Later milestones' tables are sketched in §12.3 so that earlier schemas leave room for them; this is the one thing built ahead of its milestone (`INTENT.md` → "Ship in milestones").

### 12.1 M0 tables

| Table | Columns |
|---|---|
| `users` | `id` UUID · `github_id` bigint unique nullable (null after deletion) · `handle` · `display_name` · `avatar_url` · `is_admin` bool · `created_at` · `last_sign_in_at` · `deleted_at` |
| `sessions` | `id_hash` (PK) · `user_id` · `csrf_token` · `created_at` · `last_seen_at` · `expires_at` · `ip` inet · `user_agent` |
| `oauth_states` | `state_hash` (PK) · `purpose` (`sign_in` \| `verify`) · `pkce_verifier` · `redirect_to` · `app_id` nullable · `expires_at` |
| `categories` | `id` slug · `title` · `blurb` · `sort_order` |
| `apps` | `id` UUID · `slug` unique · `provider_id` → users, nullable (unowned) · `name` · `summary` · `description` · `category_id` · `tags` text[] · `license` · `repo_url` · `homepage_url` · `status` · `takedown_reason` · `listing_kind` (`community` \| `maintainer_verified`, default `community`) · `repo_host` · `repo_external_id` nullable · `verified_at` nullable · `published_at` · `created_at` · `updated_at` · `search_vector` tsvector (GIN) |
| `app_reports` | `id` · `app_id` · `reporter_id` · `reason` · `details` · `status` (`open` \| `dismissed` \| `actioned`) · `resolved_by` · `resolved_at` · `created_at`; unique (`app_id`, `reporter_id`) where open |
| `audit_events` | `id` bigint · `occurred_at` · `actor_id` nullable · `actor_kind` (`user` \| `admin` \| `system`) · `action` · `target_type` · `target_id` · `changes` JSONB · `request_id`. **Insert and select only:** the application database role has no `UPDATE` or `DELETE` grant on this table |
| `audit_event_context` | `event_id` (PK, FK) · `ip` inet · `user_agent` · `actor_handle`. Deletable; purged after retention and on account deletion |
| `rate_limit_buckets` | `key` · `window_start` · `count` |

App status: `draft → published ⇄ unpublished`; any non-draft `→ taken_down` (admin) `→ unpublished` (admin restore). Only drafts can be deleted.

### 12.2 M1 tables

| Table | Columns |
|---|---|
| `releases` | `id` · `app_id` · `version` · `source` (`repository` \| `community`) · `git_ref` · `git_commit` · `manifest` JSONB · `manifest_schema` · `status` · `status_reason` · `scan_summary` JSONB · `scanned_at` · `approved_by` · `created_by` · `created_at`; unique (`app_id`, `version`) |
| `release_images` | `release_id` · `service` · `registry` · `repository` · `digest` · `display_tag` · `size_bytes` |
| `maintainer_verifications` | `id` · `app_id` · `user_id` · `repo_external_id` · `permission` · `verified_at` · `revoked_at` |
| `jobs` | `id` · `kind` · `payload` JSONB (no secrets) · `status` · `attempts` · `run_after` · `locked_by` · `locked_until` · `last_error` · `created_at` |
| `release_download_counts` | `release_id` · `day` · `count` |

### 12.3 M2 / M3 tables (reserved, not built earlier)

`instances` (`id`, `release_id`, `owner_id` nullable for demos, `kind` `public_demo` \| `private`, `target_id`, `state`, `endpoint_url`, `expires_at`, `created_at`) · `demo_budget_months` (`month`, `cap_eur`, `estimated_spend_eur`) · `deployment_targets` (`id`, `owner_id`, `cloud`, `display_name`, `trust_config` JSONB without secrets, `status`, `connected_at`, `disconnected_at`) · `provision_plans` (`id`, `instance_id`, `plan` JSONB, `cost_estimate`, `currency`, `confirmed_at`) · `cloud_resources` (`instance_id`, `resource_id`, `type`, `region`).

---

## 13. API

All routes under `/api/v1`. Errors: 422 with FastAPI's default body; otherwise `{ "detail": "..." }` (401, 403, 404, 409, 429). Non-owners get **404** for another provider's unpublished app or release (no existence leak) and **403** for writes on a published app they do not own.

### 13.1 M0

| Endpoint | Who | Purpose |
|---|---|---|
| `GET /health` | anyone | `{ "status": "ok" }` |
| `GET /categories` | anyone | `[{ id, title, blurb, app_count }]` — `app_count` counts published apps only (FR-14) |
| `GET /apps?q=&category=&tag=&sort=&page=&page_size=` | anyone | `{ items: [AppSummary], total, page, page_size }`, published only |
| `GET /apps/{slug}` | anyone | `AppDetail`; 404 unless published, or caller is provider or admin |
| `GET /auth/github/login?next=` | anyone | Redirect to GitHub (SEC-4) |
| `GET /auth/github/callback` | anyone | Complete sign-in, set cookie, redirect to `next` |
| `POST /auth/logout` | signed in | End session |
| `GET /me` | signed in | Current user, roles, CSRF token |
| `GET /me/apps` | signed in | Own apps, all statuses |
| `POST /apps` | signed in | Create draft → 201 |
| `PATCH /apps/{slug}` | provider | Update fields |
| `POST /apps/{slug}/publish` · `/unpublish` | provider | Status change; 409 if not allowed |
| `DELETE /apps/{slug}` | provider | Drafts only, else 409 |
| `POST /apps/{slug}/reports` | signed in | FR-16 → 201; 409 if an open report exists |
| `GET /admin/reports?status=` | admin | FR-17 |
| `POST /admin/reports/{id}/resolve` | admin | `{ resolution }` |
| `POST /admin/apps/{slug}/takedown` | admin | `{ reason }` |
| `POST /admin/apps/{slug}/restore` | admin | Back to `unpublished` |
| `GET /admin/audit?…` | admin | FR-20 |

### 13.2 M1

| Endpoint | Who | Purpose |
|---|---|---|
| `POST /apps/{slug}/releases` | provider | FR-30 → 202 |
| `GET /apps/{slug}/releases` | anyone (ready only) / provider (all) | List |
| `GET /releases/{id}` | as above | Detail, scan summary, status |
| `POST /releases/{id}/withdraw` | provider, admin | `{ reason }` |
| `GET /releases/{id}/bundle` | anyone | FR-50 |
| `POST /manifests/validate` | signed in | Validate a manifest without creating a release (editor feedback) |
| `GET /apps/{slug}/verify/start` | signed in | Step-up OAuth for verification (FR-42) |
| `GET /auth/github/callback` | — | Handles `purpose=verify` as well |
| `GET /admin/releases?status=awaiting_approval` | admin | FR-34 |
| `POST /admin/releases/{id}/approve` · `/reject` | admin | FR-34 |
| `GET /me/export` | signed in | FR-40 |
| `DELETE /me` | signed in | FR-41; requires a session younger than 10 minutes |

### 13.3 Reserved for M2 / M3

`POST /instances`, `GET /instances`, `GET /instances/{id}`, `POST /instances/{id}/start|stop|restart`, `DELETE /instances/{id}`, `GET /instances/{id}/logs`; `POST /deployment-targets`, `GET /deployment-targets`, `DELETE /deployment-targets/{id}`; `POST /instances/{id}/plan`, `POST /plans/{id}/confirm`; `POST /admin/demos/kill`.

---

## 14. Frontend

### 14.1 Routes

| Path | Page | Guard | From |
|---|---|---|---|
| `/` | Home (FR-21, mockup D): search, how it works, category tiles, recently published, provider panel | — | M0 |
| `/categories` | All categories with app counts (FR-22) | — | M0 |
| `/apps` | Marketplace | — | M0 |
| `/apps/:slug` | App detail (tabs: Overview · Releases from M1) | — | M0 |
| `/apps/:slug/releases/:version/deploy` | Deploy it yourself | — | M1 |
| `/categories/:id` | Marketplace pre-filtered (alias of `/apps?category=`) | — | M0 |
| `/provider/apps` | My apps | signed in | M0 |
| `/provider/apps/new` | Register an app | signed in | M0 |
| `/provider/apps/:slug/edit` | Edit, publish, unpublish, delete | signed in | M0 |
| `/provider/apps/:slug/releases/new` | New release, with live manifest validation | signed in | M1 |
| `/provider/apps/:slug/verify` | Verify maintainer rights | signed in | M1 |
| `/account` | Export data, delete account | signed in | M1 |
| `/admin/reports` · `/admin/audit` · `/admin/releases` | Admin | admin | M0 / M0 / M1 |
| `/privacy` · `/terms` | Notices | — | M1 |
| `/:pathMatch(.*)*` | Not found | — | M0 |

Route guards are convenience only; the server authorises every request (SEC-8).

### 14.2 Behaviour

Per §5. In addition: the Pinia session store loads `GET /me` once at start and after sign-in; after any write the affected list is refetched (no optimistic updates in M0 or M1); the API client attaches the CSRF header automatically.

---

## 15. Areas of concern

### 15.1 Conflicts this spec cannot fully satisfy — need an owner decision

| # | Conflict | What this spec does | What it costs |
|---|---|---|---|
| **C-1** | **You asked for conformance with "UX standards", but none exist** ✅ **Resolved by D-4 (#021).** — no skill, no document. Only the brand skill and `SECURITY.md` exist as policy. | §5 writes a UX standard (WCAG 2.2 AA plus product rules). | Until confirmed, this is the agent's standard, not the team's. If a real UX standard exists elsewhere, §5 and §6 need checking against it. |
| **C-2** | **Brand "fonts from Google Fonts" vs EU data protection and strict CSP.** ✅ **Resolved by D-2 (#021).** Loading from Google's servers sends visitor IPs to Google; A German regional court (Munich, 2022) found this unlawful without consent. `TECH_STACK.md` (2026-12-11) chose the Google `<link>` and declined self-hosting. | Self-host the same font files (§6.1). The brand's families are kept; only the delivery changes. | Reverses a logged decision; adds woff2 files (or `@fontsource/*` packages) to the repo. If declined, the CSP must allow `fonts.googleapis.com` and `fonts.gstatic.com`, and the privacy notice must disclose Google as a recipient — or a consent banner is needed. |
| **C-3** | **Brand colour pairings fail WCAG AA.** ✅ **Resolved by D-3 (#021).** Brand skill updated. White on Cerulean is 3.96:1 and white on Raspberry 3.62:1 (AA needs 4.5:1 for normal text). The brand prescribes both. | Darker fills `#0C617D` and `#C8113D` for anything under 24 px (18.66 px bold); brand values kept for large text and decoration (§6.2). | The product shows two colours that are not in the brand palette. The `brand` skill should be updated to name them, or the owner accepts the deviation explicitly. |
| **C-4** | **Brand "panels with no outline" and "no single-line borders" vs accessibility.** ✅ **Resolved by D-3 (#021).** Residual cost below still applies. White panels on the light page are 1.11:1 and black on dark 1.29:1 — invisible to many low-vision users and in Windows forced-colours mode. WCAG 1.4.11 requires a 3:1 boundary on form controls. | "No outline" read as applying to panels only. Inputs and controls get a `--control-border` (3.9:1 / 5.4:1). Panels get a transparent outline that only forced-colours mode draws. Table rows use alternating backgrounds; only the table header has an underline. | Panels stay hard to distinguish for some users in normal mode; meeting that fully would need outlines or stronger surface contrast, which the brand forbids. The table header underline is arguably a single-line border. |
| **C-5** | **Rich showcase vs strict CSP and privacy.** Problem 4 and the analogy table promise screenshots and attractive listings. Remote images in Markdown would let any provider log visitors' IPs and need `img-src *`. | Markdown images render as links (SEC-7). No screenshots in M0/M1. | Listings look plain at launch. Screenshots need an upload feature with DevBox-hosted object storage (new infrastructure, new asset, moderation load) — a later decision. |
| **C-6** | **`TECH_STACK.md` said "M0 and M1 need no worker", but M1 scanning cannot run inside a web request** ✅ **Resolved by D-13 (#021).** (image pulls and scans take minutes). | A minimal Postgres-backed job table and a worker process in M1 (§2.1). Q31 still decides the M2 engine. | Pulls part of Q31 forward. `TECH_STACK.md` §3 needs updating if accepted. |
| **C-7** | **Community-packaged releases.** S1 requires every *seeded* app to run in ≤ 10 minutes, but seeded apps are community listings whose upstream repos have no `devbox.yaml`. So someone other than the maintainer must write the manifest — and could point a well-known app's name at a malicious image. | Community releases need admin approval and are labelled "packaged by community member" everywhere (FR-34, FR-51). | Admin (the owner) reviews every community release by hand. Approval is a judgement on image provenance that a scan cannot make. |
| **C-8** | **"Users stay in control: disconnecting a cloud account is always possible" vs `SECURITY.md` T9 "deletion removes everything tagged".** After a disconnect DevBox cannot delete anything, so resources keep running and costing the user money. | Disconnect is never blocked; the portal lists what is still running and how to remove it (FR-85). | A user can end up with orphaned, billed resources. The alternative — refusing to disconnect until instances are deleted — breaks the hard constraint. |
| **C-9** | **Takedown vs user control.** An admin takedown stops new downloads and demos. What happens to private instances already running in users' clouds (M3) is not defined. | Proposed: DevBox never stops or deletes a user's private instance because of a takedown; it notifies the owner and disables upgrades and redeploys. Demos (DevBox's own infrastructure) are killed immediately. | If a takedown is for malware, users keep running it unless they act. Only the owner can weigh user control against harm here. |
| **C-10** | **"One-click try" and anonymous demos vs abuse control and GDPR.** `SECURITY.md` lists anonymous visitors starting demos, and S2 promises one click. Per-visitor limits for anonymous users need IP tracking (personal data) and are easy to evade; anonymous demos are a phishing and mining vector. | Proposed (D-5): sign-in required to start a demo; one click after that. | Adds a sign-in step for first-time visitors and departs from `SECURITY.md` §3 as written. |
| **C-11** | **Demo egress blocked by default vs apps that need the internet** (OAuth, email, package or model downloads). Many apps will not work as demos. | Provider-declared, admin-approved egress allowlist through a proxy (FR-67). | Admin review load; some apps will never be demo-able. S2 applies only to apps that work without egress. |
| **C-12** | **€150/month demo cap vs a managed Kubernetes cluster's fixed cost.** A cluster's control plane, nodes, load balancer and egress proxy have a baseline monthly cost before any demo runs; depending on the provider, it can use most of the cap. | Budget ledger and hard stop (FR-65). | Needs real costing once the provider is chosen (Q29). The cap may allow only a handful of concurrent demos. |
| **C-13** | **The spec rests on unreviewed decisions.** Q37 – Q41 and part of Q29 were chosen by the agent on delegation; `AGENTS.md` says not to improvise product decisions. | Rows that depend on them are marked [AD]; agent proposals where the docs are silent are marked [P] and listed in §16. | If the owner changes Q37 (launch milestone) or Q38 (who lists), §7 and §8 change substantially. |

### 15.2 Conflicts resolved within policy (recorded so reviewers know why)

- **`SECURITY.md` T3: "no `v-html`" and "Markdown rendered with a sanitiser".** A sanitiser normally produces HTML for `v-html`. Resolved by rendering a Markdown token stream straight to VNodes through an allowlist (SEC-7), so no HTML string is ever inserted.
- **`SECURITY.md` T4 lists a report button from M0; the previous spec left reports out.** Resolved by adding FR-16 and FR-17 to M0.
- **Append-only audit log vs "personal fields removed" on account deletion (`SECURITY.md` §8).** Resolved by keeping personal fields out of `audit_events` and in a deletable `audit_event_context` table (PRIV-3).
- **Self-host bundle needs secrets vs "never handle secrets".** Resolved by generating secret values in the user's browser (FR-52); DevBox only sees names and descriptions.
- **Maintainer verification needs a GitHub token vs least privilege.** Resolved by a no-scope step-up sign-in, a single API call, and immediate revocation (FR-42, SEC-15).
- **Brand: Sea Green, Marigold and Coral are too bright as text.** The brand itself asks for darker variants; the tokens in §6.2 provide them.
- **Brand: "money always with its currency" vs "DevBox charges nothing".** Money appears only as the demo cap (admin pages, EUR) and M3 cloud cost estimates (the cloud's currency, labelled as billed by that provider).
- **Demo instances and portal sessions.** Serving demos from a separate registrable domain keeps a malicious demo away from portal cookies (§9.3).

### 15.3 Gaps and blockers

- **Launch gates** in §8.9 (hosting provider, terms, licence, retention, privacy notice) are product work with no owner yet.
- **PrimeVue 4.x maintenance.** D-1 pins PrimeVue 4.5.5 (MIT) because 5.x is proprietary; 4.x may stop receiving fixes. Revisit D-1 if an unfixed high or critical advisory appears (`PLAN.md` R2).
- **Rate limiting in Postgres** is enough for M0 and M1 traffic; it should be revisited if Redis arrives in M2.
- **Demo model is ambiguous in `INTENT.md`.** "Offered by the provider for anyone to try" could mean one shared instance per app; "shared by no one" and S2 suggest one instance per visitor. §9 assumes per-visitor, which costs far more per try. To confirm before M2 is specified.
- **GitHub only.** Verification and sign-in are GitHub-only; maintainers on GitLab or Codeberg can list but not verify in M1.
- **Dependencies this spec implies** are recorded in `TECH_STACK.md` (#020, #021): `markdown-it`, `jsonschema`, Trivy, gitleaks, `@axe-core/playwright` and stylelint as Proposed; PrimeVue and self-hosted fonts as Decided. M2/M3 tools (cosign, admission policy controller, egress proxy, Caddy) are added when those milestones are specified.
- **Documents to update once the §16 decisions are made** (`PROMPT_LOG.md` #020 aligned everything that does not depend on them): `SECURITY.md` (community release approval, demo isolation details, PRIV-3 table split, SEC-16, data-protection changes, retention once confirmed), `TECH_STACK.md` (worker in M1, fonts, the dependencies above, extra quality gates), `INTENT.md` (new open questions for C-1, C-8, C-9, C-10 and the demo model in §9.1).

---

## 16. Decisions needed from the owner

Open decisions have a default this spec uses until told otherwise; per `AGENTS.md`, defaults are not implemented until confirmed. Decided rows record the owner's answer.

| # | Decision | Default or answer | Blocks |
|---|---|---|---|
| D-1 | Component library (Q30), now also required to work under `style-src 'self'` | **Decided 2026-12-13 (#021), revised 2026-12-15 (#028):** PrimeVue **4.5.5** (MIT), unstyled mode, themed from `tokens.css`; the spike failed under plain `style-src 'self'`, so `style-src` allows three exact PrimeVue style hashes (§3). PrimeVue 5 (proprietary licence), Reka UI (no data table, reverses D-1) and `'unsafe-inline'` were declined | M0 step 5 |
| D-2 | Self-host the brand fonts instead of loading from Google (C-2) | **Decided 2026-12-13 (#021):** self-host | M0 step 5 |
| D-3 | Accept the darker Cerulean/Raspberry fills and the control-border token as brand deviations (C-3, C-4), and update the brand skill | **Decided 2026-12-13 (#021):** accepted; brand skill updated | M0 step 5 |
| D-4 | Adopt §5 as the UX standard (C-1) | **Decided 2026-12-13 (#021):** adopted as is, kept in this file | M0 step 5 |
| D-5 | Require sign-in to start a demo (C-10) | Required | M2 |
| D-6 | First M3 target is a VM running the Compose bundle (§10.2) | VM + Compose | M3 |
| D-7 | Takedown does not touch users' private instances (C-9) | Does not touch | M3 |
| D-8 | Community releases need admin approval (C-7) | Required | M1 |
| D-9 | "My instances" in M1 as a list of bundles the user downloaded, or hidden until M2 | Hidden until M2 | M1 |
| D-10 | Scan policy: reject only fixable criticals (FR-33) | As stated | M1 |
| D-11 | Retention periods (PRIV-5) | 90 d audit context, 30 d logs and backups | M1 launch |
| D-12 | Account deletion leaves published listings as unowned community listings (FR-41) | As stated | M1 |
| D-13 | Worker and job table in M1 (C-6) | **Decided 2026-12-13 (#021):** Postgres job table and worker in `backend/app/worker/`; Q31 still decides the M2 engine | M1 |
| D-14 | No email collected in M0/M1; avatars shown as initials (FR-6) | **Decided 2026-12-13 (#021):** as stated | M0 step 7 |
| D-15 | Confirm Q37 – Q41 and the €150 cap (C-13) | As in `INTENT.md` | M1 / M2 |
| D-16 | How CI tests GitHub sign-in and verification (`PLAN.md` R4) | **Decided 2026-12-15 (#027):** a test-only fake GitHub server; production refuses to start if pointed elsewhere (SEC-17) | M0 step 7 |

---

## 17. Build order

Each step is one reviewable pull request with its tests. Steps marked † touch a `SECURITY.md` §7 area and need a security note and owner sign-off.

**M0**

1. ✅ Done 2026-12-15 (#028): PrimeVue CSP spike (D-1 revised); `uv` installed; development GitHub OAuth app registered. (D-1 – D-4, D-13, D-14 decided in #021.)
2. † Repo skeleton: `compose.yaml` (Postgres), `.env.example`, CI with every gate (lint, types, tests, audit, gitleaks), `README.md` stub.
3. Backend skeleton: config, async DB session, Alembic, `GET /health`, test harness against Postgres, JSON logging with redaction.
4. † Catalog tables, audit tables with restricted grants, seed categories, public catalog endpoints with search and pagination.
5. Frontend skeleton: Vue + TS + Vite, router, Pinia, themed component library, `tokens.css`, fonts, generated API client, sidebar layout, axe in Playwright.
6. Marketplace and app detail pages with the Markdown VNode renderer; Playwright smoke test.
7. † GitHub sign-in, sessions, CSRF, rate limiting, `GET /me`, session store; test-only fake GitHub server (SEC-17).
8. † Provider flows: register, edit, publish, unpublish, delete; cross-tenant tests.
9. † Reports, admin CLI, takedown and restore, audit endpoint and pages.
10. † M0 security review against T1 – T4, T10, T11; `README.md` complete; acceptance list §7.4.

**M1**

11. † Manifest schema v1, validator, `POST /manifests/validate`, `examples/hello-echo`.
12. † Job table and worker; Trivy scanning in an isolated container.
13. † Releases: creation (repository and community), states, admin approval, weekly rescans.
14. † Maintainer verification and claiming.
15. Compose bundle generation, deploy page with browser-side secrets; CI job proving S1 for `hello-echo`.
16. † Account export and deletion; privacy and terms pages.
17. † Infrastructure as code for the public deployment (plan shown to the owner; applied only on approval).
18. † M1 security review; launch gates §8.9; acceptance §8.8.

---

## 18. Traceability

| Source | Covered by |
|---|---|
| Browse and search the catalog | FR-2 – FR-5, FR-14, FR-21, FR-22 |
| Providers register and manage listings | FR-8 – FR-11 |
| Community listings, maintainer verification and claim (Q38) | FR-8, FR-18, FR-42 – FR-47 |
| Only open-source apps | FR-8 (OSI licence, public repo), §8.2 (`license` matches listing) |
| Admin / moderator role | FR-12, FR-16, FR-17, FR-19, FR-34, FR-66 |
| Releases: digest + `devbox.yaml` | §8.2, FR-30 – FR-37 |
| Self-host bundle first (Q25), S1 | FR-50 – FR-55 |
| Public demos, isolation, expiry, cap (Q24, Q29, Q40), S2, S6 | §9 |
| Private instances in the user's cloud (Q25, Q26) | §10 |
| Users stay in control | FR-41, FR-84, FR-85, C-8, C-9 |
| No long-lived cloud credentials | FR-81, SEC-15 |
| EU data protection | PRIV-1 – PRIV-7, §6.1 fonts |
| DevBox charges nothing, S6 | UX-15, FR-65, FR-82 |
| T1 account takeover | SEC-1, SEC-2, SEC-4, SEC-5, SEC-16, SEC-17 |
| T2 cross-tenant access, S5 | SEC-8, SEC-9, NFR-9 |
| T3 CSRF / XSS | SEC-3, SEC-6, SEC-7 |
| T4 malicious listing | FR-8, FR-12, FR-16 – FR-18, FR-42 – FR-46 |
| T5 malicious release image | SEC-13, SEC-14, FR-32 – FR-36, FR-61 |
| T6 container escape | §9.3 |
| T7 demo abuse | FR-63 – FR-67 |
| T8 cloud access misuse | FR-80, FR-81, §10.4 |
| T9 provisioning beyond approval | FR-82, FR-83 |
| T10 secrets leaking | SEC-11, SEC-12, SEC-15, FR-52, FR-86 |
| T11 vulnerable dependencies | SEC-12 |
| T12 prompt injection | Out of scope (Q35); no AI feature in this spec |
| Rule 6 audit everything | SEC-10, FR-13 |
| Brand | §6 |
| UX | §5 |
