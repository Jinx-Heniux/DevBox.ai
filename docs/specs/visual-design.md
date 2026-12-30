# Spec: Visual design (§6)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §6 points here.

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
| Sign-in failed | Sign-in did not complete. Try again. · Button: Sign in with GitHub (D-19) |
| Sidebar, signed out | Button: Sign in with GitHub · Sign in to register an app. (mockup D) |
| Sidebar, signed in | Initials (D-14), display name, @handle · Button: Sign out · On failure: Could not sign out. Try again. |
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
