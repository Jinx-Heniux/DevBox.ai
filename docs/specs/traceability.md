# Spec: Traceability (§18)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §18 points here.

---

## 18. Traceability

| Source | Covered by |
|---|---|
| Browse and search the catalog | FR-2 – FR-5, FR-14, FR-21, FR-22 |
| Providers register and manage listings | FR-8 – FR-11 |
| Community listings, maintainer verification and claim (Q38) | FR-8, FR-18, FR-42 – FR-47 |
| Only open-source apps | FR-8 (OSI licence, public repo), §8.2 (`license` matches listing), FR-48 (listing licence checked against the repository's) |
| Roles and relationships (§1.4); sign-in to start a demo (D-5) | FR-1, FR-5, FR-6, FR-8, FR-11, FR-19, FR-42 – FR-44, FR-54 |
| Admin / moderator role | FR-12, FR-16, FR-17, FR-19, FR-34 |
| Releases: digest + `devbox.yaml` | §8.2, FR-30 – FR-37 |
| Self-host bundle first (Q25), S1 | FR-50 – FR-55 |
| Public demos, isolation, expiry, cap (Q24, Q29, Q40), S2, S6 | Proposed change `003` (FR-60 – FR-67) |
| Private instances in the user's cloud (Q25, Q26) | Proposed change `004` (FR-80 – FR-86) |
| Users stay in control | FR-41; FR-84, FR-85, C-8, C-9 in change `004` |
| No long-lived cloud credentials | SEC-15; FR-81 in change `004` |
| EU data protection | PRIV-1 – PRIV-7, §6.1 fonts |
| DevBox charges nothing, S6 | UX-15; FR-65 in change `003`, FR-82 in change `004` |
| T1 account takeover | SEC-1, SEC-2, SEC-4, SEC-5, SEC-16, SEC-17 |
| T2 cross-tenant access, S5 | SEC-8, SEC-9, NFR-9 |
| T3 CSRF / XSS | SEC-3, SEC-6, SEC-7 |
| T4 malicious listing | FR-8, FR-12, FR-16 – FR-18, FR-42 – FR-46 |
| T5 malicious release image | SEC-13, SEC-14, FR-32 – FR-36; FR-61 in change `003` |
| T6 container escape | Change `003`, runtime design |
| T7 demo abuse | FR-63 – FR-67 in change `003` |
| T8 cloud access misuse | FR-80, FR-81 and security additions in change `004` |
| T9 provisioning beyond approval | FR-82, FR-83 in change `004` |
| T10 secrets leaking | SEC-11, SEC-12, SEC-15, FR-52; FR-86 in change `004` |
| T11 vulnerable dependencies | SEC-12 |
| T12 prompt injection | Out of scope (Q35); no AI feature in this spec |
| Rule 6 audit everything | SEC-10, FR-13 |
| Brand | §6 |
| UX | §5 |
