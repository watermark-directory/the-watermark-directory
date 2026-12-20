/**
 * Build-time model for the **reservoir-drawdown budget** (#1363) — the reader for the
 * `water-budget` object feed.
 *
 * Where a city fills off-stream reservoirs at high flow and draws them down through the dry
 * months, a campus on treated municipal supply does not deplete the river at low flow: it
 * draws down shared storage. So the *operating* constraint is this budget — storage by source
 * river, the campus's share of production, the zero-refill reserve it shortens, the volume the
 * pump stations must recapture each year — and the 7Q10 multiple `dilution.ts` carries is the
 * worst-case *bound* on it, not the constraint itself.
 *
 * Two registers, kept apart on purpose: reservoir capacities and sourcing are `[reference]`
 * (the utility's own published figures, not a corpus document); every budget figure is an
 * `[inference]` modelled on top of them. The view carries `capacityCitation` so a page can show
 * the reference under the storage it tags.
 *
 * Discipline, in the shape `thermal.ts` established: **no reference-site fallback**. A site
 * whose bundle carries no `water-budget` feed returns `null` and its page omits the section —
 * it never borrows another city's reservoirs. (The export gates the feed on the supply
 * artifact's own `meta.site` for the same reason.)
 *
 * NOT client-safe (imports the node bundle loader) — the page renders these plain objects.
 */
import { hasFeed, loadFeed } from "./bundle";
import type { RefillScenario, WaterBudgetFeed } from "./feeds";
import { round } from "./format";

/** One source river's slice of storage, with reservoir ids resolved to names. */
export interface RiverStorageView {
  river: string;
  capacityMg: number;
  sharePct: number;
  reservoirs: string[];
  pumpStations: number | null;
  gage: string | null;
}

export interface RefillView {
  periodStart: string;
  periodEnd: string;
  /** Mean annual river volume ÷ annual demand, over the gauge record. */
  supplyMultiple: number | null;
  scenarios: RefillScenario[];
  /** The hardest scenario the record was run at (highest demand). */
  worst: RefillScenario | null;
}

export interface WaterBudgetView {
  site: string;
  scenario: string;
  totalStorageMg: number;
  /** Total storage in billions of gallons, one decimal. */
  totalStorageBg: number;
  reservoirCount: number;
  rivers: RiverStorageView[];
  /** The utility citation behind the capacities — the `[reference]` under the storage. */
  capacityCitation: string | null;
  productionMgd: number | null;
  makeupMgd: number | null;
  consumptiveMgd: number | null;
  /** Makeup that returns to the sewer rather than evaporating (makeup − consumptive). */
  returnMgd: number | null;
  grossMgd: number;
  campusSharePct: number;
  reserveBaselineDays: number;
  reserveBuildoutDays: number;
  reserveLostDays: number;
  refillBurdenMg: number;
  /** Annual refill burden in billions of gallons, two decimals. */
  refillBurdenBg: number;
  plantHeadroomMgd: number | null;
  refill: RefillView | null;
  /** The supply artifact's own source list — utility page, gauges, surface-area maps. */
  sources: string[];
  caveats: string[];
  warnings: string[];
}

export function buildWaterBudget(): WaterBudgetView | null {
  if (!hasFeed("water-budget")) return null;
  const feed = loadFeed<WaterBudgetFeed>("water-budget");
  const { supply, budget } = feed;
  const nameOf = new Map(supply.reservoirs.map((r) => [r.id, r.name]));

  const makeup = budget.campus_makeup.value;
  const consumptive = budget.campus_consumptive.value;
  const refill = feed.refill ?? null;
  const scenarios = refill?.scenarios ?? [];

  return {
    site: feed.site,
    scenario: budget.scenario,
    totalStorageMg: feed.total_storage_mg,
    totalStorageBg: round(feed.total_storage_mg / 1000, 1),
    reservoirCount: supply.reservoirs.length,
    rivers: feed.storage_by_river.map((r) => ({
      river: r.river,
      capacityMg: r.capacity_mg,
      sharePct: r.share_pct,
      reservoirs: r.reservoirs.map((id) => nameOf.get(id) ?? id),
      pumpStations: r.pump_stations ?? null,
      gage: r.gage ?? null,
    })),
    capacityCitation: supply.reservoirs.find((r) => r.citation)?.citation ?? null,
    productionMgd: budget.municipal_production.value,
    makeupMgd: makeup,
    consumptiveMgd: consumptive,
    returnMgd: makeup != null && consumptive != null ? round(makeup - consumptive, 2) : null,
    grossMgd: budget.gross_production_mgd,
    campusSharePct: budget.campus_share_pct,
    reserveBaselineDays: budget.drought_reserve_days_baseline,
    reserveBuildoutDays: budget.drought_reserve_days_buildout,
    reserveLostDays: budget.drought_reserve_lost_days,
    refillBurdenMg: budget.annual_refill_burden_mg,
    refillBurdenBg: round(budget.annual_refill_burden_mg / 1000, 2),
    plantHeadroomMgd: budget.plant_headroom_mgd ?? null,
    refill: refill
      ? {
          periodStart: refill.period_start,
          periodEnd: refill.period_end,
          supplyMultiple: refill.annual_supply_multiple ?? null,
          scenarios,
          worst: scenarios.reduce<RefillScenario | null>(
            (w, s) => (w == null || s.demand_mgd > w.demand_mgd ? s : w),
            null,
          ),
        }
      : null,
    sources: supply.sources,
    caveats: supply.caveats,
    warnings: budget.warnings,
  };
}
