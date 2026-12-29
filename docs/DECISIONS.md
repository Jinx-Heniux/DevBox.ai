# Decisions: DevBox.ai

> The register of **answered** questions (Q-n), owner decisions (D-n) and resolved policy conflicts (C-n), with the alternatives that were declined. It explains why the product in [`SPEC.md`](./SPEC.md) looks the way it does. Questions and decisions that are still open are in `SPEC.md` §16 ([`specs/open-items.md`](./specs/open-items.md)); technology choices and versions are logged in [`TECH_STACK.md`](./TECH_STACK.md) §10.
>
> **Rules.** Entries are added, never rewritten: when a decision is revised, the entry gets a dated revision line and the old answer stays visible. Numbers are never reused, and question numbers are shared with the open questions in `SPEC.md` §16 (`specs/open-items.md`). Created 2026-12-22 (`PROMPT_LOG.md` #037) from the founding intent's "Questions and answers" ([`changes/000-founding/INTENT.md`](./changes/000-founding/INTENT.md)) and the resolved parts of the previous `SPEC.md` §1.3, §15 and §16.

---

## 1. Questions

### 1.1 Answered by the owner

**3. State management — Pinia from M0.** _(revised 2026-12-12)_ The signed-in session is needed from M0, so Pinia arrives with it.

**4. Python environment manager — `uv`.** _(2026-12-10)_ One tool for Python versions, environments and packages; lockfiles by default.

**9. Testing — from the first commit.** _(revised 2026-12-12)_ Backend, frontend and end-to-end tests run in CI from the start.

**11. Review ritual.** _(2026-12-12)_ Every change goes through a pull request reviewed and approved by the project owner. The agent's PR description states what changed, why, the risks, and the test evidence. Changes touching security-sensitive areas also get a security review (see `AGENTS.md`).

**17. Taxonomy — categories plus tech tags.** _(2026-12-12)_ One category per app for "what does it do", free-form tags for "what is it built with" (`SPEC.md` §1.3).

**19. AI-native SDLC — kept, as an engineering practice.** _(2026-12-10, reframed 2026-12-12)_ The prompt log, `AGENTS.md` and the human-directed, agent-implemented workflow stay. They are justified by traceability and quality, not by learning.

**21. Where does an app's code live?** _(2026-12-12)_ In the provider's own repository. DevBox.ai stores a reference to it and pins release images by digest. This repo contains only reference example apps under `examples/`.

**22. How does an app describe itself?** _(2026-12-12)_ Listing metadata is entered in the portal (M0). Deployability is declared by a **`devbox.yaml` manifest** in the app's repository, attached to each release (M1).

**24. Who hosts and pays for public demo instances?** _(2026-12-12)_ **DevBox-hosted**, with strict quotas and automatic expiry. Provider-hosted demos at a registered URL were declined. DevBox therefore carries demo hosting cost; see Q29.

**25. First deployment target for private instances?** _(2026-12-12)_ **A self-host bundle first** (M1) — a generated Compose file the user runs on their own machine or server, at zero cost to DevBox — **then the user's own cloud account** (M3). Hosting private instances on DevBox-owned infrastructure was declined.

**26. Which cloud first?** _(2026-12-12)_ **Decided by users.** The user picks the cloud when connecting an account. The platform is designed around per-cloud adapters; which adapter is built first follows user demand (Q33).

**27. Frontend language and UI components — TypeScript and a component library.** _(2026-12-12)_ Supersedes Q1 and Q2. A product UI — forms, tables, wizards, consoles — benefits from both; the earlier reasons against them were about learning.

**28. Security documentation — a dedicated `docs/SECURITY.md`.** _(2026-12-12)_ Threat model, security rules and review triggers, kept current alongside the code.

**30. Which Vue component library?** _(2026-12-13, #021)_ **PrimeVue in unstyled mode**, themed from the brand tokens, subject to a spike confirming it works under a strict CSP. Vuetify, Element Plus and Naive UI were declined (`TECH_STACK.md` §2). _Revised 2026-12-15 (#028):_ the spike showed PrimeVue injects styles at runtime and that 5.x is no longer open source, so the version is pinned to **4.5.5** (MIT) and the CSP allows its styles by exact hash. See D-1.

### 1.2 Answered by the agent on the owner's delegation — Q37 – Q41 confirmed by the owner 2026-12-27; part of Q29 awaiting owner review (D-15)

Answered on 2026-12-13 (#016). Requirements that depend on them are marked [AD] in `SPEC.md`. _2026-12-27 (#047): the owner confirmed Q37 – Q41 as stated (Q38 first, then Q37, Q39, Q40, Q41); their [AD] markers were removed. Only part of Q29 — the EU region and the €150 cap — still awaits review (D-15)._

**37. Which milestone is the first public launch?** **M1** — catalog plus the "Deploy it yourself" bundle. Launching at M0 (catalog only) was declined because it does not deliver the core promise; waiting for M2 (demos) was declined because it adds hosting cost and the hardest security work before any user feedback. _Confirmed by the owner 2026-12-27 (#047), as stated._

**38. Who may list an app?** **Anyone, as a community listing; maintainers verify and claim.** Verification starts with GitHub repository push or admin rights. Only maintainer-verified apps can power public demos. "Anyone lists, unmarked" was declined (impersonation); "verified maintainers only" was declined (empty catalog at launch, non-GitHub apps excluded). Verification lands in M1, before launch. _Confirmed by the owner 2026-12-27 (#047), as stated; the [AD] markers that rested only on Q38 were removed (FR-8, `specs/product.md` §1.4)._

**39. Who is the first audience?** **Technical self-hosters** with Docker, matching the M1 bundle. Users without ops skills are served from M3. _Confirmed by the owner 2026-12-27 (#047), as stated._

**40. How far are provider images trusted?** **Pinned by digest and scanned for every release (M1); signature verification additionally required to power a demo (M2); demo egress blocked by default.** Accepting any image on isolation alone was declined as too weak for DevBox-hosted demos; DevBox building images from source was declined as too costly for now. _Confirmed by the owner 2026-12-27 (#047), as stated._

**41. What are the measurable success targets?** S1–S6 (`SPEC.md` §1.8). _Confirmed by the owner 2026-12-27 (#047), as stated._

**29, partly.** An **EU region** for all DevBox-run infrastructure that stores personal data; demos stop starting when a hard monthly cap is reached; a **starting cap of €150/month** is proposed. Which hosting provider is still open (`SPEC.md` §16.2).

### 1.3 Superseded (2026-12-12)

Answers from the earlier learning framings of the project that no longer apply: **1** (JavaScript, replaced by 27), **2** (hand-written CSS without a library, replaced by 27 — brand tokens remain), **6**, **7**, **8**, **13**, **14** (box design), **10** (task size, folded into 11), **12** (deployment as a learning box — hosting DevBox itself is Q29), **15** (simulated roles — real accounts from M0), **16** (launch links only — replaced by public demo instances), **18** (Hello / Echo as a portal app — it becomes a reference example under `examples/`), **20** (first foreign app), **23** (reachability checks — replaced by instance health checks).

---

## 2. Owner decisions

Decided items from the decision list in `SPEC.md` §16. Open ones (D-6 – D-12, D-15) stay there.

| # | Decision | Answer | Was needed for |
|---|---|---|---|
| D-1 | Component library (Q30), required to work under `style-src 'self'` | **Decided 2026-12-13 (#021), revised 2026-12-15 (#028):** PrimeVue **4.5.5** (MIT), unstyled mode, themed from `tokens.css`; the spike failed under plain `style-src 'self'`, so `style-src` allows three exact PrimeVue style hashes (`SPEC.md` §3). PrimeVue 5 (proprietary licence), Reka UI (no data table) and `'unsafe-inline'` were declined | M0 step 5 |
| D-2 | Self-host the brand fonts instead of loading from Google (C-2) | **Decided 2026-12-13 (#021):** self-host | M0 step 5 |
| D-3 | Accept the darker Cerulean/Raspberry fills and the control-border token as brand deviations (C-3, C-4), and update the brand skill | **Decided 2026-12-13 (#021):** accepted; brand skill updated | M0 step 5 |
| D-4 | Adopt `SPEC.md` §5 as the UX standard (C-1) | **Decided 2026-12-13 (#021):** adopted as is, kept in `SPEC.md` | M0 step 5 |
| D-5 | Require sign-in to start a demo (C-10, change `003`) | **Decided 2026-12-27 (#047):** required. Rule behind it: sign-in is required when DevBox spends resources or acts on a user's behalf, so browsing and bundle downloads (FR-54) stay anonymous. Anonymous demos were declined: per-visitor limits would need IP tracking (personal data) and are easy to evade, and anonymous demos invite mining and phishing on DevBox's capped budget | M2 |
| D-13 | Worker and job table in M1 (C-6) | **Decided 2026-12-13 (#021):** Postgres job table and worker in `backend/app/worker/`; Q31 still decides the M2 engine | M1 |
| D-14 | No email collected in M0/M1; avatars shown as initials (FR-6) | **Decided 2026-12-13 (#021):** as stated | M0 step 7 |
| D-16 | How CI tests GitHub sign-in and verification (risk R4) | **Decided 2026-12-15 (#027):** a test-only fake GitHub server; production refuses to start if pointed elsewhere (SEC-17) | M0 step 7 |
| D-18 | OAuth library for GitHub sign-in (`TECH_STACK.md` listed Authlib as Proposed; #049) | **Decided 2026-12-28 (#049):** no OAuth library; `httpx` makes the three GitHub calls (`backend/app/github.py`). State and PKCE live server-side in `oauth_states`, so Authlib would only build one URL and post one form, and its async client needs `httpx` anyway. Declined: Authlib (a second runtime dependency, plus `cryptography`, for about 40 lines) | M0 step 7 |
| D-19 | What a user sees when sign-in does not complete (cancelled on GitHub, state expired or reused, GitHub error); `SPEC.md` had no copy (#049) | **Decided 2026-12-28 (#049):** the browser goes back to the page sign-in started from (`next`, else `/`) with `?sign_in=failed`, and the portal shows an inline notice "Sign-in did not complete. Try again." with the Sign in with GitHub button (`SPEC.md` §6.4, §13.1). Declined: a dedicated `/sign-in` error page (a new route) | M0 step 7 |
| D-20 | Close login CSRF on the OAuth callback, found by the `reviewer` in step 7a (#049): a state was stored only server-side, so a callback link made by an attacker signed a victim in to the attacker's account | **Decided 2026-12-28 (#049):** bind the state to the browser with a 10-minute `HttpOnly`, `SameSite=Lax` cookie (`__Host-devbox_oauth` on https) that the callback must match (constant-time) and always clears (SEC-4, `SECURITY.md` T1). Declined: shipping without the fix as an accepted risk | M0 step 7 |
| D-21 | PRIV-1 ("nothing else") omitted two items step 7a stores (#049): the GitHub avatar URL (required by FR-6) and a hash of the client IP in rate-limit counters (SEC-5) | **Decided 2026-12-28 (#049):** amend PRIV-1 to list both; the IP hash is deleted within 2 hours. Declined: dropping the IP hash and finding another way to count per IP | M0 step 7 |
| D-17 | Can a user make a private instance publicly available to others through DevBox? (#047, idea from the owner) | **Decided 2026-12-27 (#047):** no. DevBox does not list, link or proxy users' private instances for others to use; a user may share their own instance's address themselves. Declined because DevBox would vouch for servers it can neither moderate nor stop, before a moderation policy exists (Q34). Revisit only as its own change | — |

---

## 3. Resolved policy conflicts

Conflicts between the requirements and the project's policies (brand, `SECURITY.md`, data protection) that have been resolved. Open ones are in `SPEC.md` §15 or in the proposed change they concern.

| # | Conflict | Resolution | Residual cost |
|---|---|---|---|
| C-1 | "UX standards" were asked for, but none existed — no skill, no document | `SPEC.md` §5 written as the UX standard (WCAG 2.2 AA plus product rules) and adopted (D-4) | If a real UX standard appears elsewhere, §5 and §6 need checking against it |
| C-2 | Brand "fonts from Google Fonts" vs EU data protection and strict CSP. Loading from Google's servers sends visitor IPs to Google; a German regional court (Munich, 2022) found this unlawful without consent. `TECH_STACK.md` (2026-12-11) had chosen the Google `<link>` | Self-host the same font files (`SPEC.md` §6.1, D-2). The brand's families are kept; only the delivery changes | woff2 files in the repo |
| C-3 | Brand colour pairings fail WCAG AA: white on Cerulean is 3.96:1 and white on Raspberry 3.62:1 (AA needs 4.5:1) | Darker fills `#0C617D` and `#C8113D` for anything under 24 px (18.66 px bold); brand values kept for large text and decoration (`SPEC.md` §6.2, D-3). Brand skill updated | — |
| C-4 | Brand "panels with no outline" and "no single-line borders" vs accessibility. Panels are 1.11:1 (light) and 1.29:1 (dark) against the page; WCAG 1.4.11 requires a 3:1 boundary on form controls | "No outline" applies to panels only. Inputs and controls get `--control-border`; panels get a transparent outline that only forced-colours mode draws; table rows use alternating backgrounds and only the header has an underline (D-3) | Panels stay hard to distinguish for some users in normal mode; the table header underline is arguably a single-line border |
| C-6 | `TECH_STACK.md` said "M0 and M1 need no worker", but M1 scanning cannot run inside a web request (image pulls and scans take minutes) | A minimal Postgres job table and worker process in M1 (D-13) | Pulls part of Q31 forward |
| C-10 | "One-click try" and anonymous demos (`SECURITY.md` §3, S2) vs abuse control and GDPR (change `003`) | Sign-in required to start a demo; one click after that (D-5). `SECURITY.md` §3 updated | A first-time visitor signs in once before their first demo |

---

## 4. Design resolutions

Choices made inside existing policy, recorded so reviewers know why the spec reads as it does.

- **Markdown without `v-html` (SEC-7).** `SECURITY.md` T3 says both "no `v-html` on user content" and "Markdown rendered with a sanitiser"; a sanitiser normally produces HTML for `v-html`. Resolved by rendering a Markdown token stream straight to VNodes through an allowlist, so no HTML string is ever inserted.
- **Report a listing from M0 (FR-16, FR-17).** `SECURITY.md` T4 lists the report button as an M0 control; an early draft had left reports out.
- **New apps are community listings (FR-8, `listing_kind`).** Verification fields are reserved in M0 so M1 does not need a migration of meaning (Q38).
- **No OAuth scopes; no email (FR-6, D-14).** `SECURITY.md` §8 "collect the minimum"; nothing in M0 or M1 needs email.
- **Avatars as initials (FR-6, PRIV-4, D-14).** Loading `avatars.githubusercontent.com` would send every visitor's IP to GitHub.
- **Append-only audit vs account deletion (PRIV-3).** Personal fields are kept out of `audit_events` and in a deletable `audit_event_context` table, which reconciles "append-only" with "personal fields removed on account deletion" (`SECURITY.md` §8).
- **Admin bootstrap (FR-19).** Admin rights are granted only by an operator command, never through the API; an early draft never said how the first admin is created.
- **Self-host bundle secrets (FR-52).** The bundle needs secrets but DevBox must never handle them: values are generated in the user's browser; DevBox only sees names and descriptions.
- **Maintainer verification vs least privilege (FR-42, SEC-15).** A no-scope step-up sign-in, a single API call, and immediate token revocation.
- **Brand text colours.** Sea Green, Marigold and Coral are too bright as text; the brand itself asks for darker variants, which the tokens in `SPEC.md` §6.2 provide.
- **"Money always with its currency" vs "DevBox charges nothing".** Money appears only as the demo cap (admin pages, EUR) and M3 cloud cost estimates (the cloud's currency, labelled as billed by that provider).
- **Demo instances and portal sessions.** Serving demos from a separate registrable domain keeps a malicious demo away from portal cookies (`SPEC.md` §2.2, change `003`).
