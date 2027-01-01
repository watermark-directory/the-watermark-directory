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
 *
 * The same place refuses a facility that is not a campus at all (#2418). A paper mill is on the
 * record with a permit behind it, and none of the campus columns describes it.
 */
import type { FacilityItem, FacilityKind, FacilityStatus } from "./feeds";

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

/**
 * The facility kinds whose primary row a page may take from {@link campusToSize}. Peer of
 * `impact_study._STUDY_PROJECT_KINDS`; a Python test reads this file to hold the two together.
 *
 * `data_center` is the campus. `federal_installation` is listed for a recorded reason, and not
 * because a base is a campus: the study hosts the enclave's own modules on that row (#1664), and
 * its campus columns are null because the model forbids them. Any other kind is refused, so a
 * kind added to `FacilityKind` is not sized until someone lists it here on purpose.
 */
export const STUDY_PROJECT_KINDS = [
  "data_center",
  "federal_installation",
] as const satisfies readonly FacilityKind[];

const PROJECT_KINDS: ReadonlySet<string> = new Set(STUDY_PROJECT_KINDS);

/** How a refused kind is named in a sentence a reader sees. */
const KIND_LABELS: Partial<Record<FacilityKind, string>> = {
  battery_manufacturer: "a battery manufacturer",
  treatment_works: "a municipal wastewater treatment plant",
  paper_mill: "a paper mill",
  steam_electric_station: "a steam electric generating station",
};

/** A row's kind. A row written before `kind` existed is a data center. */
export function facilityKind(row: Pick<FacilityItem, "kind">): FacilityKind {
  return row.kind ?? "data_center";
}

/** "a paper mill", for the sentence that says why a chapter is not computed. */
export function facilityKindLabel(kind: FacilityKind): string {
  return KIND_LABELS[kind] ?? `a ${kind.replaceAll("_", " ")}`;
}

/**
 * The primary facility when it is a live project of a kind no campus model takes, else `null`.
 * A reader that needs to say why nothing was sized asks this; it never sizes from the answer.
 */
export function otherKindPrimary(rows: readonly FacilityItem[]): FacilityItem | null {
  const primary = primaryFacility(rows);
  if (!primary || isEndedFacilityStatus(primary.status)) return null;
  return PROJECT_KINDS.has(facilityKind(primary)) ? null : primary;
}

/** Treatment plants document local infrastructure even when they are the only record. */
export function isSecondaryFacility(row: FacilityItem): boolean {
  return facilityKind(row) === "treatment_works";
}

export function facilityDisplayOrder(a: FacilityItem, b: FacilityItem): number {
  return (
    Number(isSecondaryFacility(a)) - Number(isSecondaryFacility(b)) ||
    Number(b.is_primary) - Number(a.is_primary)
  );
}

/** The site's primary facility as the record has it, ended or not. For naming and status. */
export function primaryFacility(rows: readonly FacilityItem[]): FacilityItem | null {
  return rows.find((f) => f.is_primary) ?? rows[0] ?? null;
}

/**
 * The facility a page may compute a load, a fleet or a water demand from: the primary one,
 * unless its project has ended or it is a kind no campus model takes (a paper mill). `null`
 * then, exactly as for a site with no disclosed facility, so a caller's existing "nothing to
 * size" branch is the one that runs.
 */
export function campusToSize(rows: readonly FacilityItem[]): FacilityItem | null {
  const primary = primaryFacility(rows);
  if (!primary || isEndedFacilityStatus(primary.status)) return null;
  return PROJECT_KINDS.has(facilityKind(primary)) ? primary : null;
}

/**
 * The live data centers beside the primary facility, in feed order (#1837). Each gets its own
 * study; none may be sized from a site-level feed, because those describe the primary. Peer of
 * `impact_study._sibling_campuses`.
 */
export function siblingCampuses(rows: readonly FacilityItem[]): FacilityItem[] {
  const primary = primaryFacility(rows);
  return rows.filter(
    (f) => f !== primary && !isEndedFacilityStatus(f.status) && facilityKind(f) === "data_center",
  );
}

/** Permit identities describe who handles the water, not a flow or an allocation. */
export function wastewaterDescription(facility: FacilityItem): string {
  const connection = facility.indirect_discharge;
  const permits = facility.npdes_permits ?? [];
  const notes = [];
  if (connection) {
    notes.push(
      `Under indirect discharge permit ${connection.permit}, ${facility.name} sends wastewater to ${connection.receiving_plant}. The treatment plant holds discharge permit ${connection.receiving_plant_permit}.`,
    );
  }
  if (permits.length) {
    notes.push(
      `The facility holds ${permits.length === 1 ? "discharge permit" : "discharge permits"} ${permits.join(", ")}.`,
    );
  }
  return notes.join(" ");
}
