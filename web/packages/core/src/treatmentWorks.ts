import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import type { FacilityItem, RecordItem } from "./feeds";
import { siteBase } from "./routes";
import { SITES } from "./sites";

export function treatmentHref(slug: string, key: string) {
  return `${siteBase(slug)}/wwtp/${key}/`;
}

// Public plant pages are available on both full and preview community sites.
export function treatmentPages() {
  return SITES.flatMap(({ slug, place, locked }) => {
    if (locked || !manifestOrNull(slug) || !hasFeed("facility", slug)) return [];
    return loadFeed<FacilityItem[]>("facility", slug)
      .filter((plant) => plant.kind === "treatment_works")
      .map((plant) => ({ slug, place, plant }));
  });
}

// The exporter validates these fields against DmrExtraction before adding them to records.
interface MonitoringFields {
  window: string;
  snc_status: string | null;
  source_url: string;
  discharge_summary: {
    n_flow_months: number;
    primary_outfall: string | null;
    actual_flow_mean_mgd: number | null;
    overflow_outfalls: number;
    active_overflow_outfalls?: number | null;
    reported_exceedances: number;
  };
  flow_monthly: { period_end: string | null; value_mgd: number | null; stat_base: string | null }[];
  exceedances: {
    period_end: string | null;
    outfall?: string;
    parameter?: string;
    stat_base?: string;
    value: number | null;
    limit: number | null;
    unit: string | null;
  }[];
}

function text(value: unknown) {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function isMonitoring(fields: RecordItem["fields"]): fields is RecordItem["fields"] & MonitoringFields {
  return (
    !!fields.discharge_summary &&
    typeof fields.window === "string" &&
    Array.isArray(fields.flow_monthly) &&
    Array.isArray(fields.exceedances)
  );
}

function monitoring(record: RecordItem) {
  const f = record.fields;
  if (!isMonitoring(f)) return [];
  const [start, end] = f.window.split("..");
  const monthly = f.flow_monthly
    .filter((row) => row.stat_base === "MO AVG" || row.stat_base === "Monthly Average")
    .sort((a, b) => (a.period_end ?? "").localeCompare(b.period_end ?? ""));
  // A query can span a whole year even when ECHO has only published part of it.
  const year = start.slice(0, 4);
  const reported = new Set(monthly.filter((m) => m.value_mgd != null).map((m) => m.period_end?.slice(0, 7)));
  const gaps =
    start === `${year}-01-01` && end === `${year}-12-31`
      ? Array.from({ length: 12 }, (_, i) => `${year}-${String(i + 1).padStart(2, "0")}`).filter(
          (month) => !reported.has(month),
        )
      : [];
  return [
    {
      record,
      start,
      end,
      gaps,
      window: f.window.replace("..", " to "),
      status: text(f.snc_status),
      summary: f.discharge_summary,
      monthly,
      peak: Math.max(0, ...monthly.map((m) => m.value_mgd ?? 0)),
      flags: f.exceedances,
    },
  ];
}

const filingTypes = new Map([
  ["enforcement", "Enforcement order"],
  ["inspections", "Inspection"],
  ["compliance-reports", "Compliance report"],
]);

// State actions may cite an older revision (*ND, *SD) or just the base permit.
// Only use that identifier after matching the state's authorization to the federal ID.
function stateNumber(value: unknown) {
  return text(value)?.split("*")[0];
}

export function permitRecord(id: string, records: readonly RecordItem[]) {
  const permits = records.filter((r) => r.group === "permits-npdes");
  const authorizations = permits.flatMap((record) => {
    const f = record.fields;
    if (f.application_no !== id || !f.permit_no || !(f.effective_date || f.expiration_date)) return [];
    return [
      {
        record,
        number: text(f.permit_no),
        effective: text(f.effective_date),
        expires: text(f.expiration_date),
        water:
          text(f.receiving_water) ??
          (Array.isArray(f.receiving_waters)
            ? f.receiving_waters.map(text).filter(Boolean).join(", ")
            : null),
      },
    ];
  });
  const reports = permits
    .filter((r) => r.fields.npdes_id === id)
    .flatMap(monitoring)
    .sort((a, b) => b.end.localeCompare(a.end) || b.start.localeCompare(a.start));
  const overlapping = reports.some((report, i) => i > 0 && report.end >= reports[i - 1].start);
  const numbers = new Set(authorizations.map((p) => stateNumber(p.number)));
  const filings = records
    .flatMap((record) => {
      const type = filingTypes.get(record.group);
      const f = record.fields;
      const number = stateNumber(f.permit_no);
      if (!type || (f.npdes_id ? f.npdes_id !== id : !number || !numbers.has(number))) return [];
      return [{ record, type, date: text(f.inspection_date ?? f.report_date ?? f.issued_date) }];
    })
    .sort((a, b) => (b.date ?? "").localeCompare(a.date ?? ""));
  return { id, authorizations, reports, overlapping, filings };
}

export function treatmentRecords(slug: string, facility: FacilityItem) {
  if (facility.kind !== "treatment_works") return [];
  const records = hasFeed("records", slug) ? loadFeed<RecordItem[]>("records", slug) : [];
  return (facility.npdes_permits ?? []).map((id) => permitRecord(id, records));
}

// A multi-year report can overlap both annual windows. Its flags and mean
// describe the entire interval and cannot stand in for either year's figures.
export function treatmentDirectory(years = [2026, 2025]) {
  const plants = treatmentPages()
    .flatMap(({ slug, place, plant }) =>
      treatmentRecords(slug, plant).map(({ id, authorizations, reports }) => ({
        id,
        place,
        name: plant.name,
        operator: plant.operator,
        href: treatmentHref(slug, plant.key),
        numbers: authorizations
          .map((p) => p.number)
          .filter(Boolean)
          .join(" "),
        reports,
      })),
    )
    .sort((a, b) => a.place.localeCompare(b.place) || a.name.localeCompare(b.name));

  return years.map((year) => {
    const rows = plants.map(({ reports, ...plant }) => {
      const report = reports.find((r) => r.start === `${year}-01-01` && r.end === `${year}-12-31`);
      return {
        ...plant,
        flags: report?.summary.reported_exceedances ?? null,
        status: report?.status ?? null,
        flow: report?.summary.actual_flow_mean_mgd ?? null,
        outfall: report?.summary.primary_outfall ?? null,
        months: report?.summary.n_flow_months ?? null,
        gaps: report?.gaps ?? null,
      };
    });
    const reported = rows.filter((r) => r.flags !== null);
    return {
      year,
      rows,
      reporting: reported.length,
      flagged: reported.filter((r) => r.flags).length,
      results: reported.reduce((sum, r) => sum + (r.flags ?? 0), 0),
      months: reported.reduce((sum, r) => sum + (r.months ?? 0), 0),
    };
  });
}
