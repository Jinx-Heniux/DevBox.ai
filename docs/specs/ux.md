# Spec: UX standards (§5)

> Part of the DevBox.ai spec. Read [`SPEC.md`](../SPEC.md) first: it holds the product summary, the constraints every change must respect, and the index of all spec files. Section numbers are shared across the spec files and never change, so a reference such as `SPEC.md` §5 points here.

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
