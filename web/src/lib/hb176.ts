import { facilityKind } from "@watermark/core/facility";
import { siteBase } from "@watermark/core/routes";
import { SITES, siteForSlug } from "@watermark/core/sites";
import { localFacilities } from "./localFacilities";

function dataCenters(slug: string) {
  const site = siteForSlug(slug);
  if (!site || site.locked || site.state !== "OH") return [];
  return localFacilities(slug).filter((row) => facilityKind(row) === "data_center");
}

export function hb176Href(slug: string, key: string) {
  return dataCenters(slug).some((row) => row.key === key) ? `${siteBase(slug)}/hb176/${key}/` : null;
}

export function hb176Pages() {
  return SITES.flatMap(({ slug, place }) => dataCenters(slug).map((facility) => ({ slug, place, facility })));
}
