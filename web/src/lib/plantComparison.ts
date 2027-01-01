export interface PlantValues {
  place: string;
  flags: number | null;
  months: number | null;
  flow: number | null;
  status: boolean;
}

export function matchesReport(row: PlantValues, filter: string) {
  switch (filter) {
    case "flagged":
      return row.flags !== null && row.flags > 0;
    case "zero":
      return row.flags === 0;
    case "status":
      return row.status;
    case "gaps":
      return row.months !== null && row.months < 12;
    case "missing":
      return row.flags === null;
    default:
      return true;
  }
}

export function comparePlants(a: PlantValues, b: PlantValues, sort: string) {
  if (sort === "flags" || sort === "flow" || sort === "months") {
    const x = a[sort];
    const y = b[sort];
    // Missing figures stay below measured zeros in either direction.
    if (x === null && y !== null) return 1;
    if (y === null && x !== null) return -1;
    if (x !== null && y !== null && x !== y) return sort === "months" ? x - y : y - x;
  }
  return a.place.localeCompare(b.place);
}

type AnnualReading = {
  id: string;
  flags: number | null;
  flow: number | null;
  outfall: string | null;
};

// Both snapshots come from the same directory. Match by permit even when two
// plants share a community or the sort order changes between snapshots.
export function pairPlantYears<A extends AnnualReading, B extends AnnualReading>(
  prior: readonly A[],
  current: readonly B[],
) {
  const byPermit = new Map(prior.map((row) => [row.id, row]));
  return current.map((latest) => {
    const earlier = byPermit.get(latest.id);
    if (!earlier) throw new Error(`Missing directory row for ${latest.id}`);
    const flags = earlier.flags === null || latest.flags === null ? null : latest.flags - earlier.flags;
    const flow =
      earlier.flow === null || latest.flow === null || !latest.outfall || earlier.outfall !== latest.outfall
        ? null
        : Number((latest.flow - earlier.flow).toFixed(3));
    return { earlier, latest, flags, flow };
  });
}
