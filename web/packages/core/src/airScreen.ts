/**
 * The air chapter's NAAQS screen table, assembled from the two dispersion feeds.
 *
 * `air-dispersion` is the screen: one row per pollutant, with a `ConcentrationScreen` per
 * averaging period once a committed AERMOD run is published (`watermark air run`). It is the
 * figure to report — the peak over AMBIENT receptors, fenceline included, at the statistic the
 * standard's form names. `air-dispersion-field` is the gridded surface the map draws; its
 * per-period peak is the highest GRID cell, which can sit below the screen's.
 *
 * So a row comes from the screen wherever one was published. A pollutant with no published
 * screen keeps its rows, from the standards the feed row carries: peak withheld, and marked
 * `stale` when a run exists but its inputs have since changed. It must not drop off the table,
 * because then the other pollutant's verdict would be the only one a reader sees, and the
 * withheld one may be the one over its standard. The field's standards are used only for a
 * pollutant the screen feed has no row for.
 *
 * The verdict is tri-state on purpose. The screen adds no monitored background, so a peak under a
 * standard is a lower bound on the ambient concentration: `below-before-background` is never
 * rendered as "passes", and a row with no peak or no standard has no verdict at all.
 */
import type { DispersionField, DispersionResult, DispersionRun } from "./feeds";

export type AirScreenVerdict = "over" | "below-before-background" | "not-compared" | "not-modeled" | "stale";

export interface AirScreenRow {
  pollutant: string;
  /** "1-hour", "8-hour", "Annual". */
  period: string;
  /** The form's statistic, e.g. "8th-highest daily maximum 1-hour"; null where nothing ran. */
  statistic: string | null;
  peak: number | null;
  naaqs: number | null;
  verdict: AirScreenVerdict;
  /** The same statistic on the facility's own land, which the screen leaves out. */
  inPropertyPeak: number | null;
  /** The ambient peak sits on the grid's outer ring: the true maximum may lie beyond it. */
  atDomainEdge: boolean;
}

export const periodLabel = (ave: string): string =>
  ave === "EVENT"
    ? "Outage peak hour"
    : ave === "1MAX"
      ? "Highest hour"
      : ave.toUpperCase() === "ANNUAL"
        ? "Annual"
        : `${ave}-hour`;

export function screenVerdict(peak: number | null, exceeds: boolean | null): AirScreenVerdict {
  if (peak == null) return "not-modeled";
  if (exceeds == null) return "not-compared";
  return exceeds ? "over" : "below-before-background";
}

/** What a reader sees for a verdict. "Below" always carries its qualifier. */
export const VERDICT_LABEL: Record<AirScreenVerdict, string> = {
  over: "over the standard",
  "below-before-background": "below the standard before background",
  "not-compared": "no standard for this period",
  "not-modeled": "—",
  stale: "run is stale: result withheld",
};

export function airScreenRows(
  results: readonly DispersionResult[],
  fields: readonly DispersionField[],
): AirScreenRow[] {
  const screened = new Set<string>();
  const rows: AirScreenRow[] = [];
  for (const r of results) {
    if (!r.available || r.screens.length === 0) {
      // No published screen: the standards stay, the peak does not. Nothing is compared, so no
      // row here can read as under or over.
      if ((r.standards ?? []).length === 0) continue;
      screened.add(r.pollutant);
      for (const s of r.standards) {
        rows.push({
          pollutant: r.pollutant,
          period: periodLabel(s.averaging_period),
          statistic: s.statistic,
          peak: null,
          naaqs: s.naaqs_ug_m3,
          verdict: r.run?.state === "stale" ? "stale" : "not-modeled",
          inPropertyPeak: null,
          atDomainEdge: false,
        });
      }
      continue;
    }
    screened.add(r.pollutant);
    for (const s of r.screens) {
      rows.push({
        pollutant: r.pollutant,
        period: periodLabel(s.averaging_period),
        statistic: s.statistic,
        peak: s.max_conc_ug_m3,
        naaqs: s.naaqs_ug_m3,
        verdict: screenVerdict(s.max_conc_ug_m3, s.exceeds_naaqs),
        inPropertyPeak: s.in_property_max_ug_m3,
        atDomainEdge: s.peak_at_domain_edge,
      });
    }
  }
  // A pollutant the screen feed has no row for keeps the field's standards on the table, peaks
  // blank. The field's own peak is NOT used here even when present: without a screen beside it
  // there is no ambient statistic to report.
  for (const f of fields) {
    if (screened.has(f.pollutant)) continue;
    for (const p of f.periods) {
      rows.push({
        pollutant: f.pollutant,
        period: periodLabel(p.averaging_period),
        statistic: null,
        peak: null,
        naaqs: p.naaqs_ug_m3,
        verdict: "not-modeled",
        inPropertyPeak: null,
        atDomainEdge: false,
      });
    }
  }
  return rows;
}

/** The committed run the published screens were read from (the first current one), or null. */
export function publishedRun(results: readonly DispersionResult[]): DispersionRun | null {
  for (const r of results) {
    if (r.available && r.run?.state === "current") return r.run;
  }
  return null;
}

/** One line naming the run: date, engine, meteorology and how its land-use inputs were chosen. */
export function runLine(run: DispersionRun): string {
  const sc = run.met.surface_characteristics;
  return (
    `Run ${run.run_date} · ${run.engine.version} · AERMET ${run.met.aermet_version}, ` +
    `${run.met.year ?? "year not stated"} meteorology (surface WBAN ${run.met.surface_wban}, ` +
    `upper air WMO ${run.met.upperair_wmo}) · surface characteristics: ${sc.method} ${sc.standing}`
  );
}
