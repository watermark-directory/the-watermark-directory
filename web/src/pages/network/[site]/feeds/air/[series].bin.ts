// Each layout has a content-addressed series. Send only the requested one.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { APIRoute } from "astro";
import { bundleDir, hasFeed, loadFeed } from "@watermark/core/bundle";
import type { DispersionField } from "@watermark/core/feeds";
import { offeredFacetPaths } from "@watermark/core/readiness";

export const getStaticPaths = () =>
  offeredFacetPaths("/environment/air").flatMap(({ props: { slug } }) => {
    if (!hasFeed("air-dispersion-field", slug)) return [];
    const fields = loadFeed<DispersionField[]>("air-dispersion-field", slug);
    const keys = new Set(
      fields.flatMap((f) =>
        [...(f.windows ?? []), ...(f.placement?.cases ?? [])]
          .map((w) => w.index.series_sha256)
          .concat(f.placement?.plume_sha256 ?? []),
      ),
    );
    return [...keys].map((series) => ({ params: { site: slug, series }, props: { slug, series } }));
  });
export const GET: APIRoute = ({ props }) => {
  const { slug, series } = props as { slug: string; series: string };
  if (!/^[0-9a-f]{64}$/.test(series)) throw new Error("Invalid air series identifier");
  const data = readFileSync(join(bundleDir(slug), "air-windows", `${series}.bin`));
  if (createHash("sha256").update(data).digest("hex") !== series)
    throw new Error("Air series changed after export");
  return new Response(new Uint8Array(data), { headers: { "content-type": "application/octet-stream" } });
};
