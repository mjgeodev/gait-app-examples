/**
 * Derive a short display label from a portal URL.
 * e.g. "https://xom-mapx.esriemcs.com/portal" → "xom-mapx.esriemcs.com"
 */
export function portalLabel(portalUrl) {
  try {
    return new URL(portalUrl).hostname;
  } catch {
    return portalUrl;
  }
}
