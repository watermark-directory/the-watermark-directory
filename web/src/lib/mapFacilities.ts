import { facilityKind, isEndedFacilityStatus } from "@watermark/core/facility";
import type { FacilityItem, FacilityKind, FacilityStatus } from "@watermark/core/feeds";

import { FACILITY_STATUS_META } from "@watermark/core/sites";

// Paths share a 16-unit box centered on the town anchor.
export const SYMBOLS = {
  data_center: { label: "Data center", color: "#185494", path: "M-5-5H5V5H-5Z" },
  federal_installation: { label: "Federal installation", color: "#743f92", path: "M0-7L7 0 0 7 -7 0Z" },
  steam_electric_station: { label: "Power station", color: "#a64112", path: "M0-7L6 5H-6Z" },
  battery_manufacturer: {
    label: "Battery manufacturer",
    color: "#85334a",
    path: "M-2-6H2V-2H6V2H2V6H-2V2H-6V-2H-2Z",
  },
  treatment_works: {
    label: "Wastewater treatment plant",
    color: "#116580",
    path: "M0-7Q-6 0-6 2A6 5 0 0 0 6 2Q6 0 0-7Z",
  },
  paper_mill: { label: "Paper mill", color: "#00665e", path: "M-6 0L-3-5H3L6 0 3 5H-3Z" },
} satisfies Record<FacilityKind, { label: string; color: string; path: string }>;

export const STAGES = {
  investigation: "Investigating",
  confirmed: "Confirmed",
  construction: "Under construction",
  operating: "Live or operating",
  ended: "Withdrawn, rejected or decommissioned",
};

function stageOf(status: FacilityStatus): keyof typeof STAGES {
  if (isEndedFacilityStatus(status)) return "ended";
  return status === "live" ? "operating" : status;
}

type Row = Pick<FacilityItem, "kind" | "name" | "status">;

/** The same description appears in both maps and the directory. Keep the exact lifecycle. */
export function facilityDescription(row: Row): string {
  return `${row.name} · ${SYMBOLS[facilityKind(row)].label} · ${FACILITY_STATUS_META[row.status].label}`;
}

// Combine only rows that can share both a symbol and its lifecycle treatment.
// Keep exact statuses for previews, even when two statuses share a filter.
export function groupFacilities<T extends Row>(rows: readonly T[]) {
  const groups = new Map<string, { kind: FacilityKind; stage: keyof typeof STAGES; rows: T[] }>();
  for (const row of rows) {
    const kind = facilityKind(row);
    const stage = stageOf(row.status);
    const key = `${kind}:${stage}`;
    const group = groups.get(key) ?? { kind, stage, rows: [] as T[] };
    group.rows.push(row);
    groups.set(key, group);
  }
  return [...groups.values()];
}
