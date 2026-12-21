// Link targets from provider data are checked before they reach an `href` (SEC-7, T3): a
// `javascript:` or `data:` URL in an `href` runs script on click, whatever else escapes it.

/** Returns the normalised URL when it is absolute and uses one of `protocols`, else null. */
export function allowedUrl(
  href: string | null | undefined,
  protocols: readonly string[],
): string | null {
  if (!href) return null;
  let url: URL;
  try {
    url = new URL(href);
  } catch {
    return null; // relative URLs have no meaning for provider-supplied links
  }
  return protocols.includes(url.protocol) ? url.href : null;
}

/** Links that leave DevBox (UX-11): `https:` only, as FR-8 requires for provider URLs. */
export function safeExternalHref(href: string | null | undefined): string | null {
  return allowedUrl(href, ['https:']);
}
