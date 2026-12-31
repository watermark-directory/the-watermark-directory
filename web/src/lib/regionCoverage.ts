import { matchesFacility } from "./networkFilters";
import type { LensSiteState, LensMetric } from "@watermark/core/lensView";

export function evidenceState(
  state: LensSiteState,
  metric: LensMetric,
  read: (feed: string) => number | null,
) {
  if (state !== "on-record") return state;
  const values = metric.feeds.map(read);
  if (values.includes(null)) return "unmeasured";
  return values.some((value) => (value ?? 0) > 0) ? "on-record" : "empty";
}

export interface RegionPlace {
  slug: string;
  name: string;
  href: string;
  basin: string;
  facilities: { kind: string; stage: string; count: number }[] | null;
  topics: (LensSiteState | "empty")[];
}

// Keep every registered place in the unfiltered denominator, even without an export.
export function regionalCoverage(places: RegionPlace[], topicCount: number, kind = "", stage = "") {
  let facilities = 0;
  const counts = Array<number>(topicCount).fill(0);
  const filters = { kind, stage };
  const matches = places.filter((place) => {
    const matching =
      place.facilities?.filter((group) => matchesFacility(filters, group.kind, group.stage, "")) ?? [];
    if ((kind || stage) && !matching.length) return false;
    for (const group of matching) facilities += group.count;
    place.topics.forEach((state, i) => {
      if (state === "on-record") counts[i]++;
    });
    return true;
  });
  return { matches, facilities, counts };
}
