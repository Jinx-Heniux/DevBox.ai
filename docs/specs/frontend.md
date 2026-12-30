# Spec: Frontend (§14)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §14 points here.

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

**Licence check warning (FR-48, from M1).** Shown on `/provider/apps` (a warning marker with a text label on the app's row), `/provider/apps/:slug/edit` (a warning naming the declared and the detected licence), and, for admins only, on `/apps/:slug` and `/admin/releases`. Never shown to visitors or other users.

### 14.2 Behaviour

Per §5. In addition: the Pinia session store loads `GET /me` once at start and after sign-in; sign-out returns to Home, so no page keeps showing what only the signed-in user could see; after any write the affected list is refetched (no optimistic updates in M0 or M1); the API client attaches the CSRF header automatically.
