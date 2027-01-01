import { hasFeed, loadFeed, manifestOrNull } from "@watermark/core/bundle";
import { facilityDisplayOrder } from "@watermark/core/facility";
import type { FacilityItem } from "@watermark/core/feeds";
import { sitePoint } from "@watermark/core/sites";

export function localFacilities(slug: string) {
  if (!manifestOrNull(slug) || !hasFeed("facility", slug)) return [];
  return [...loadFeed<FacilityItem[]>("facility", slug)].sort(facilityDisplayOrder);
}

export function facilityAnchor(key: string) {
  return `facility-${key}`;
}

// A site without a plotted town has no geography picker entry.
export function facilityMapHref(slug: string, key: string) {
  if (!sitePoint(slug)) return null;
  const params = new URLSearchParams({ view: "facilities", location: `${slug}:${key}` });
  return `/network/?${params}#nxmap-location`;
}
