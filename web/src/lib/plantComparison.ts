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
