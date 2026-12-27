# Spec: Data model (§12)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §12 points here.

---

## 12. Data model

Only the tables of the milestone being built are created. Later milestones' tables are sketched in §12.3 so that earlier schemas leave room for them; this is the one thing built ahead of its milestone (§1.7, "Ship in milestones").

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
| `license_checks` | `id` bigint · `app_id` → apps · `checked_at` · `declared_license` · `detected_license` nullable · `result` (`match` \| `mismatch` \| `undetected`); index (`app_id`, `checked_at` desc). **Insert and select only:** the worker role may insert, the API role may select; neither may update or delete. The worker also reads `apps` (`id`, `repo_url`, `license` only) to run the check (FR-48, NFR-30) |

### 12.3 M2 / M3 tables (reserved, not built earlier; proposed changes `003` and `004`)

`instances` (`id`, `release_id`, `owner_id` nullable for demos, `kind` `public_demo` \| `private`, `target_id`, `state`, `endpoint_url`, `expires_at`, `created_at`) · `demo_budget_months` (`month`, `cap_eur`, `estimated_spend_eur`) · `deployment_targets` (`id`, `owner_id`, `cloud`, `display_name`, `trust_config` JSONB without secrets, `status`, `connected_at`, `disconnected_at`) · `provision_plans` (`id`, `instance_id`, `plan` JSONB, `cost_estimate`, `currency`, `confirmed_at`) · `cloud_resources` (`instance_id`, `resource_id`, `type`, `region`).
