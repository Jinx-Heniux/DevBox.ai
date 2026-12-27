# Spec: M1 — Packaging and self-host (§8)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §8 points here.

---

## 8. M1 — Packaging and self-host · first public launch

> Change [`002`](../changes/002-m1-packaging-self-host/) — accepted for engineering; each phase waits on the owner decisions its plan names (§16).

**Goal:** a technical self-hoster (Q39) finds an app, downloads a generated Compose bundle, and has a healthy instance in ≤ 10 minutes (S1). Providers publish releases; maintainers verify and claim listings. DevBox becomes publicly reachable.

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
| FR-48 | **Licence cross-check.** For a listing whose `repo_url` is on `github.com`, the worker reads the licence GitHub detects for the repository (`GET /repos/{owner}/{repo}/license`, without any user's token). A job is queued when the listing is published, when a release is created, and when the provider changes `license` or `repo_url` on a published listing; the job carries only the app id, and the worker reads the listing's current `repo_url` and `license` when it runs (NFR-30). Each completed check inserts one row into `license_checks` (§12.2): `match` (GitHub's SPDX id equals the listing's), `mismatch`, or `undetected` (no licence file, or GitHub reports `NOASSERTION` or other). GitHub's answer is untrusted: `detected_license` is stored only if it is an id on the bundled SPDX list, otherwise the result is `undetected`. If the call fails after the job's retries (including GitHub's rate limit), no row is written and the previous result stands. The latest row per app is the current result; earlier rows are kept as history. A result other than `match` never blocks publishing or a release. The provider sees a warning on their My apps row and on the edit page, naming the declared and the detected licence and suggesting they correct the declared licence or check the repository; admins see the same warning on the app detail page and on the release approval page (FR-34). The warning has a text label and icon, not colour alone (UX-8). Visitors and other users never see the result (§13.2). Listings on other forges are not checked. |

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
| NFR-30 | The worker runs scans in its own container with its own database role, which can only claim and update rows in `jobs` and write scan results to `releases` and `release_images` insert rows into `license_checks`, and read only the `id`, `repo_url` and `license` columns of `apps` (FR-48); it has no `UPDATE` or `DELETE` grant on `license_checks` and no write grant on `apps`. It never receives the API's database credentials or any session or user tables. Each job has a 15-minute timeout and a scratch disk wiped afterwards. |
| NFR-31 | Public deployment: one API process group behind TLS, Postgres with daily encrypted backups, all in an EU region; infrastructure as code under `deploy/`; no console changes (`SECURITY.md` rule 7). Applying it needs the owner's approval each time (`AGENTS.md`). |
| NFR-32 | Uptime target for the portal: 99 % monthly (a small-team target; no on-call). |

### 8.8 M1 acceptance

1. A verified provider creates a release from a tag; it scans and becomes ready; the bundle runs healthy on a clean Docker host in ≤ 10 minutes (S1), for `hello-echo` and every seeded app.
2. A community release waits for admin approval and is labelled community-packaged everywhere.
3. A manifest requesting `privileged` or an image without a digest is rejected with a pointer to the offending line.
4. A maintainer claims a community listing; the previous provider loses edit rights; audit shows the transfer.
5. Account deletion and export work as specified; cross-tenant tests cover every new endpoint.
6. No generated secret appears in any server log or database row (test greps logs and the DB after a bundle run).
7. A published GitHub listing whose declared licence differs from the one GitHub detects shows a licence warning to its provider and to admins, and to no one else; publishing is not blocked (FR-48).

### 8.9 Launch gates (must be true before the public deployment)

These are product and operations decisions, not engineering tasks. The launch is blocked until each is done:

- Hosting provider chosen in an EU region (Q29).
- Terms of service and moderation policy written (Q34).
- DevBox.ai's own licence chosen (Q36) — the repository is public at launch.
- Retention periods confirmed (PRIV-5); privacy notice published.
- Security review of M1 against T1 – T5, T10, T11 with no open high or critical findings (S5).
- Catalog seeded by the owner with community listings and community-packaged releases.
