import type { APIRoute } from "astro";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import type { RecordItem } from "@watermark/core/feeds";
import { recordHref, recordLeafPath } from "@watermark/core/recordRoute";
import { siteBase } from "@watermark/core/routes";
import { exportedSiteSlugs } from "@watermark/core/sites";

// Ship the lookup with the static assets so the Function always sees this deploy's
// document handles. A citation cannot be reconstructed from the old slug alone.
export const GET: APIRoute = () => {
  const redirects = new Map<string, string>();
  const leaves = new Set<string>();
  for (const slug of exportedSiteSlugs()) {
    if (!hasFeed("records", slug)) continue;
    for (const record of loadFeed<RecordItem[]>("records", slug)) {
      const leaf = siteBase(slug) + recordLeafPath(record);
      if (leaves.has(leaf)) throw new Error(`Duplicate record citation: ${leaf}`);
      leaves.add(leaf);
      const target = siteBase(slug) + recordHref(record, slug);
      if (leaf !== target) redirects.set(leaf, target);
    }
  }
  return Response.json(Object.fromEntries(redirects));
};
