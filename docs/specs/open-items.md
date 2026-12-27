# Spec: Open items (§15, §16)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §15 points here.

---

## 15. Known tensions and gaps

Conflicts between requirements and policy that are still open, and gaps with no owner yet. Resolved conflicts (C-1 – C-4, C-6) and the design resolutions behind the current spec are in `DECISIONS.md`. The tensions that concern only M2 and M3 (C-8 – C-12) are recorded in those proposed changes.

### 15.1 Open conflicts

| # | Conflict | What this spec does | What it costs |
|---|---|---|---|
| **C-5** | **Rich showcase vs strict CSP and privacy.** Problem 4 and the analogy table promise attractive listings. Remote images in Markdown would let any provider log visitors' IPs and need `img-src *`. | Markdown images render as links (SEC-7). No screenshots in M0/M1. | Listings look plain at launch. Screenshots need an upload feature with DevBox-hosted object storage (new infrastructure, new asset, moderation load) — a later decision. |
| **C-7** | **Community-packaged releases.** S1 requires every *seeded* app to run in ≤ 10 minutes, but seeded apps are community listings whose upstream repos have no `devbox.yaml`. So someone other than the maintainer must write the manifest — and could point a well-known app's name at a malicious image. | Community releases need admin approval and are labelled "packaged by community member" everywhere (FR-34, FR-51); D-8. | Admin (the owner) reviews every community release by hand. Approval is a judgement on image provenance that a scan cannot make. |
| **C-13** | **The spec rests on unreviewed decisions.** Q37 – Q41 and part of Q29 were chosen by the agent on delegation; the owner confirmed Q37 – Q41 on 2026-12-27, so only the EU region and the €150 cap (Q29) remain; `AGENTS.md` says not to improvise product decisions. | Rows that depend on them are marked [AD]; agent proposals are marked [P] and listed in §16. | If the owner changes the EU region, PRIV-2 and the M1 hosting choice change; the cap is costed with Q29 (C-12). |

### 15.2 Gaps

- **Launch gates** in §8.9 (hosting provider, terms, licence, retention, privacy notice) are product work with no owner yet.
- **PrimeVue 4.x maintenance.** D-1 pins PrimeVue 4.5.5 (MIT) because 5.x is proprietary; 4.x may stop receiving fixes. Revisit D-1 if an unfixed high or critical advisory appears (risk R2, change `001`).
- **Rate limiting in Postgres** is enough for M0 and M1 traffic; revisit if Redis arrives in M2.
- **GitHub only.** Verification and sign-in are GitHub-only; maintainers on GitLab or Codeberg can list but not verify in M1.

---

## 16. Open questions and decisions

Everything that still needs the owner. Per `AGENTS.md`, a default below is not implemented until the owner confirms it. When an item is answered, its answer moves to `DECISIONS.md` (keeping its number) and the affected requirements here are updated in the same change.

### 16.1 Decisions with a proposed default

| # | Decision | Default | Blocks |
|---|---|---|---|
| D-6 | First M3 target is a VM running the Compose bundle (change `004`) | VM + Compose | M3 |
| D-7 | Takedown does not touch users' private instances (C-9, change `004`) | Does not touch | M3 |
| D-8 | Community releases need admin approval (C-7) | Required | M1 |
| D-9 | "My instances" in M1 as a list of bundles the user downloaded, or hidden until M2 | Hidden until M2 | M1 |
| D-10 | Scan policy: reject only fixable criticals (FR-33) | As stated | M1 |
| D-11 | Retention periods (PRIV-5) | 90 d audit context, 30 d logs and backups | M1 launch |
| D-12 | Account deletion leaves published listings as unowned community listings (FR-41) | As stated | M1 |
| D-15 | Confirm the rest of the agent's delegated answers: the EU region and the €150 demo cap (Q29, C-13). Q37 – Q41 were confirmed on 2026-12-27 (`DECISIONS.md`) | As recorded in `DECISIONS.md` | M1 launch (EU region) / M2 (cap, after costing with Q29) |

### 16.2 Open questions

Numbering is shared with the resolved questions in `DECISIONS.md` and never reused.

| # | Question | Needed by |
|---|---|---|
| Q5 | **API style.** REST with OpenAPI, versioned under `/api/v1`, is in use. Do instance status updates need server-sent events or WebSockets? UX-10 polls every 3 s until polling proves insufficient | M2 |
| Q29 | **Where does DevBox.ai itself run, and what is the demo budget?** _Partly answered (agent decision on delegation, awaiting review):_ an EU region; demos stop starting at a hard monthly cap; a starting cap of €150/month is proposed. **Still open:** which hosting provider | First public deployment (M1) |
| Q31 | **Job runner for provisioning workflows.** M1 uses a Postgres job table (D-13). For M2: a Redis-backed queue (ARQ or Celery) or a durable workflow engine (Temporal)? | M2 |
| Q32 | **Infrastructure-as-code tool for cloud adapters.** OpenTofu or Pulumi? | M3 |
| Q33 | **Which cloud adapter ships first?** Follows user demand (Q26) | M3 |
| Q34 | **Moderation policy and terms of service.** What may be listed, how reports are handled, takedown timelines, and the terms users and providers accept | M1 launch |
| Q35 | **In-product AI deployment assistant.** Worth building, and under what guardrails? It would add prompt injection through manifests and READMEs, and an LLM able to trigger infrastructure changes (`SECURITY.md` T12) | — |
| Q36 | **DevBox.ai's own licence.** MIT, Apache-2.0 or AGPL-3.0? | M1 launch |
