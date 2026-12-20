import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, describe, expect, it, vi } from "vitest";
import type { ProvenancedValue, RefillScenario, WaterBudgetFeed } from "./feeds";

// `buildWaterBudget` reads the bundle at call time; point WATERMARK_BUNDLE_DIR at a fixture and
// re-import with a clean registry (the same harness thermal.test.ts / dilution.test.ts use).
const tmpDirs: string[] = [];

function pv(value: number | null, source = "derived"): ProvenancedValue {
  return { value, unit: "MGD", source, citation: "t", confidence: "medium", asof: null };
}

function scenario(label: string, demand: number, required: number): RefillScenario {
  return {
    label,
    demand_mgd: demand,
    required_storage_mg: required,
    pct_of_capacity: (required / 1000) * 100,
    worst_spell_start: "1999-06-22",
    worst_spell_days: 300,
    survives: required <= 1000,
  };
}

const FEED: WaterBudgetFeed = {
  site: "testville",
  supply: {
    site: "testville",
    reservoirs: [
      {
        id: "north",
        name: "North Reservoir",
        capacity_mg: 600,
        source_river: "Big River",
        citation: "utility page",
      },
      { id: "east", name: "East Reservoir", capacity_mg: 100, source_river: "Big River" },
      { id: "south", name: "South Reservoir", capacity_mg: 300, source_river: "Small Creek" },
    ],
    plant_capacity: pv(30, "document"),
    current_production: pv(15, "document"),
    sources: ["utility page"],
    caveats: ["off-stream"],
  },
  total_storage_mg: 1000,
  storage_by_river: [
    {
      river: "Big River",
      capacity_mg: 700,
      share_pct: 70,
      reservoirs: ["north", "east"],
      pump_stations: 2,
      gage: "01",
    },
    { river: "Small Creek", capacity_mg: 300, share_pct: 30, reservoirs: ["south", "unlisted"] },
  ],
  budget: {
    tier: "screening",
    scenario: "buildout",
    total_storage_mg: 1000,
    municipal_production: pv(15, "document"),
    campus_makeup: pv(4),
    campus_consumptive: pv(3.2),
    gross_production_mgd: 19,
    campus_share_pct: 21.1,
    drought_reserve_days_baseline: 66.7,
    drought_reserve_days_buildout: 52.6,
    drought_reserve_lost_days: 14.1,
    annual_refill_burden_mg: 1460,
    plant_headroom_mgd: 11,
    warnings: [],
  },
  refill: {
    period_start: "1988-09-30",
    period_end: "2024-12-31",
    storage_capacity_mg: 1000,
    annual_supply_multiple: 11.1,
    scenarios: [scenario("baseline", 15, 400), scenario("high", 19.8, 520), scenario("central", 19, 480)],
  },
};

function bundle(payload: WaterBudgetFeed | null): string {
  const dir = mkdtempSync(join(tmpdir(), "water-budget-"));
  tmpDirs.push(dir);
  const feeds =
    payload == null
      ? []
      : [
          {
            name: "water-budget",
            path: "water-budget.json",
            media_type: "application/json",
            schema: "s",
            kind: "object",
            count: 1,
          },
        ];
  writeFileSync(
    join(dir, "manifest.json"),
    JSON.stringify({
      bundle_version: "test",
      contract_version: "2.13.0",
      generated_at: "2026-01-01T00:00:00Z",
      feed_count: feeds.length,
      row_total: feeds.length,
      feeds,
    }),
  );
  if (payload != null) writeFileSync(join(dir, "water-budget.json"), JSON.stringify(payload));
  return dir;
}

async function load(dir: string): Promise<typeof import("./waterBudget")> {
  process.env.WATERMARK_BUNDLE_DIR = dir;
  vi.resetModules();
  return import("./waterBudget");
}

afterAll(() => {
  for (const d of tmpDirs) rmSync(d, { recursive: true, force: true });
});

describe("buildWaterBudget", () => {
  it("returns null when the bundle carries no water-budget feed — no reference-site fallback", async () => {
    const { buildWaterBudget } = await load(bundle(null));
    expect(buildWaterBudget()).toBeNull();
  });

  it("carries the budget figures and converts storage and refill burden to billions", async () => {
    const { buildWaterBudget } = await load(bundle(FEED));
    const v = buildWaterBudget();
    expect(v).not.toBeNull();
    expect(v?.site).toBe("testville");
    expect(v?.totalStorageBg).toBe(1);
    expect(v?.reservoirCount).toBe(3);
    expect(v?.refillBurdenBg).toBe(1.46);
    expect(v?.reserveBaselineDays).toBe(66.7);
    expect(v?.reserveBuildoutDays).toBe(52.6);
    expect(v?.campusSharePct).toBe(21.1);
    expect(v?.capacityCitation).toBe("utility page");
  });

  it("derives the sewer return as makeup minus consumptive loss", async () => {
    const { buildWaterBudget } = await load(bundle(FEED));
    expect(buildWaterBudget()?.returnMgd).toBe(0.8);
  });

  it("leaves the return null rather than inventing one when a leg is missing", async () => {
    const feed = { ...FEED, budget: { ...FEED.budget, campus_consumptive: pv(null) } };
    const { buildWaterBudget } = await load(bundle(feed));
    expect(buildWaterBudget()?.returnMgd).toBeNull();
  });

  it("resolves reservoir ids to names and keeps an unresolved id visible", async () => {
    const { buildWaterBudget } = await load(bundle(FEED));
    const rivers = buildWaterBudget()?.rivers ?? [];
    expect(rivers.map((r) => r.river)).toEqual(["Big River", "Small Creek"]);
    expect(rivers[0]?.reservoirs).toEqual(["North Reservoir", "East Reservoir"]);
    expect(rivers[0]?.pumpStations).toBe(2);
    expect(rivers[1]?.reservoirs).toEqual(["South Reservoir", "unlisted"]);
    expect(rivers[1]?.pumpStations).toBeNull();
    expect(rivers[1]?.gage).toBeNull();
  });

  it("names the highest-demand refill scenario as the worst, whatever the feed order", async () => {
    const { buildWaterBudget } = await load(bundle(FEED));
    const refill = buildWaterBudget()?.refill;
    expect(refill?.worst?.label).toBe("high");
    expect(refill?.supplyMultiple).toBe(11.1);
    expect(refill?.scenarios).toHaveLength(3);
  });

  it("omits the refill view when the feed dropped the screen", async () => {
    const { buildWaterBudget } = await load(bundle({ ...FEED, refill: null }));
    const v = buildWaterBudget();
    expect(v).not.toBeNull();
    expect(v?.refill).toBeNull();
  });
});
