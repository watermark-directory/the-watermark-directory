/**
 * Which facility a page may size, and which it may only report (#2418).
 *
 * The facility lifecycle no longer ends at `live`: a project can be withdrawn, rejected or
 * decommissioned. Such a facility stays in the `facility` feed with everything its instruments
 * disclosed, because what was proposed is the record of a rejected project. What it loses is a
 * present tense. A page that reads its IT load, its generator fleet or its cooling method to
 * compute a demand would be describing a load that is not coming.
 *
 * The Python tier refuses this in one place (`SiteProfile.campus` is `None` for an ended
 * facility). This module is the frontend's one place. Every reader that sizes a campus takes its
 * facility from {@link campusToSize}; a reader that only reports who and what is on the record
 * takes {@link primaryFacility}.
 */
import type { FacilityItem, FacilityStatus } from "./feeds";

/** The stages a project moves forward through, in order. The status rail walks these. Peer of
 *  `watermark.sites.FACILITY_PROGRESS`; a Python test reads this file to hold the two together. */
export const FACILITY_PROGRESS = [
  "investigation",
  "confirmed",
  "construction",
  "live",
  "operating",
] as const satisfies readonly FacilityStatus[];

/** The stages at which a project has stopped. Peer of `watermark.sites.FACILITY_ENDED`. */
export const FACILITY_ENDED = [
  "withdrawn",
  "rejected",
  "decommissioned",
] as const satisfies readonly FacilityStatus[];

export type FacilityProgressStatus = (typeof FACILITY_PROGRESS)[number];
export type FacilityEndedStatus = (typeof FACILITY_ENDED)[number];

const ENDED: ReadonlySet<string> = new Set(FACILITY_ENDED);

/** True once the project has stopped: withdrawn, rejected, or decommissioned. */
export function isEndedFacilityStatus(
  status: FacilityStatus | null | undefined,
): status is FacilityEndedStatus {
  return status != null && ENDED.has(status);
}

/** The site's primary facility as the record has it, ended or not. For naming and status. */
export function primaryFacility(rows: readonly FacilityItem[]): FacilityItem | null {
  return rows.find((f) => f.is_primary) ?? rows[0] ?? null;
}

/**
 * The facility a page may compute a load, a fleet or a water demand from: the primary one,
 * unless its project has ended. `null` then, exactly as for a site with no disclosed facility,
 * so a caller's existing "nothing to size" branch is the one that runs.
 */
export function campusToSize(rows: readonly FacilityItem[]): FacilityItem | null {
  const primary = primaryFacility(rows);
  return primary && !isEndedFacilityStatus(primary.status) ? primary : null;
}
