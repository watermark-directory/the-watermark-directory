/** The rendered options are the allowlist, including any newly registered basin. */
export interface FilterAxis {
  values: string[];
  initial: string;
  multiple: boolean;
}

export type NetworkFilters = Record<string, string>;

export function readFilters(params: URLSearchParams, axes: Map<string, FilterAxis>): NetworkFilters {
  const filters: NetworkFilters = {};
  for (const [key, axis] of axes) {
    const raw = params.get(key);
    if (raw === null) continue;
    if (key === "q") {
      const query = raw.slice(0, 120).trim();
      if (query) filters.q = query;
    } else if (axis.multiple) {
      const selected = axis.values.filter((value) => raw.split(",").includes(value));
      // Explicitly clearing all checkboxes is different from the default (all selected).
      if (raw === "none") filters[key] = "none";
      else if (selected.length && selected.length < axis.values.length) filters[key] = selected.join(",");
    } else if (axis.values.includes(raw) && raw !== axis.initial) filters[key] = raw;
  }
  return filters;
}

/** Place matches include its whole record. A project match narrows just that record. */
export function matchesQuery(query: string | undefined, text: string): boolean {
  return !query || text.toLowerCase().includes(query.toLowerCase());
}

export function filterUrl(current: URL, axes: Map<string, FilterAxis>, filters: NetworkFilters): URL {
  const url = new URL(current);
  for (const key of axes.keys()) {
    url.searchParams.delete(key);
    if (filters[key]) url.searchParams.set(key, filters[key]);
  }
  return url;
}

export function matchesSite(data: Record<string, string | undefined>, filters: NetworkFilters) {
  return ["basin", "divide", "phase", "access", "tier", "state", "facility"].every(
    (key) => !filters[key] || data[key]?.split(" ").includes(filters[key]),
  );
}

export function matchesFacility(filters: NetworkFilters, kind: string, stage: string, status: string) {
  return (
    (!filters.facility || filters.facility === status) &&
    (!filters.kind || filters.kind.split(",").includes(kind)) &&
    (!filters.stage || filters.stage.split(",").includes(stage))
  );
}

/** Keep places with no disclosed projects until the reader requests facility evidence. */
export function requiresFacility(filters: NetworkFilters): boolean {
  return filters.view === "facilities" || Boolean(filters.kind || filters.stage);
}
