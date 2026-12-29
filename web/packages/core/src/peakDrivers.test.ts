import { describe, it, expect } from "vitest";
import { type ComparisonRow, type RunKey, axisEffects } from "./airPlacement";
import type { WindowRuns } from "./airWindows";
import { clearFilters, peakEvents, peakGroups, explainPeaks, gap, dimensions } from "./peakDrivers";
import type { Wind } from "./outageDrivers";

function row(i: number, ew: number, ns: number): ComparisonRow {
  return {
    i,
    raw: {},
    delta: { ewAverage: ew, nsAverage: ns, dominance: Math.abs(ew) - Math.abs(ns) },
    trade: false,
  };
}
describe("size versus direction", () => {
  it("keeps signs and weights homes, including ties", () => {
    const rows = [row(0, -9, -2), row(1, 5, -1), row(2, -2, -30), row(3, -1, -1)];
    const { groups, without, ties } = peakGroups(rows);
    expect(groups.ew.map((r) => r.i)).toEqual([0, 1]);
    expect(groups.ns.map((r) => r.i)).toEqual([2]);
    expect(ties).toBe(1);
    expect(groups.tail.map(gap)).toEqual([28, 6]);
    expect(without).toBe(-3.5);
  });
});
describe("peak winds", () => {
  const packed = new Map<RunKey, WindowRuns>();
  function series(values: number[], starts: number[], counts: number[], delays: number[]): WindowRuns {
    return {
      values: Uint32Array.from(values),
      starts: Uint16Array.from(starts),
      counts: Uint8Array.from(counts),
      delays: Uint8Array.from(delays),
      first: Uint32Array.of(0, values.length),
    };
  }
  packed.set("ew", series([10, 20, 20], [0, 1, 4], [1, 3, 1], [0, 2, 1]));
  packed.set("north-ns", series([18, 10], [0, 1], [1, 4], [1, 3]));
  const raw: Record<string, number> = {
    compact: 24,
    apart: 7,
    ew: 20,
    ns: 8,
    "north-compact": 20,
    "north-apart": 8,
    "north-ew": 14,
    "north-ns": 18,
  };
  const rows = [{ ...row(0, 0, 0), raw, delta: axisEffects((k) => raw[k], "average") }];
  const wind: Wind[] = [null, [0, 2], null, [270, 8], null, [90, 4]];
  const events = peakEvents(rows, packed, [0, 1, 3, 4], wind, "average");
  it("splits the signed gap over centers, tied hours and eligible starts, skipping gaps", () => {
    expect(events.map((e) => [e.start, e.hour, e.amount])).toEqual([
      [1, 3, 2],
      [3, 3, 2],
      [4, 5, 2],
      [0, 1, -2],
    ]);
    const r = explainPeaks(events, rows, clearFilters, null);
    expect(r.total.net).toBe(gap(rows[0]));
    expect(r.total.net).toBe(4);
    expect(r.total.ew).toBe(2);
    expect(r.total.ns).toBe(6);
    expect(r.hours).toBe(3);
    for (const d of dimensions) expect(r.rank(d).reduce((sum, b) => sum + b.net, 0)).toBe(4);
  });
  it("uses winning-hour winds and start-clock blocks with a fixed denominator", () => {
    const group = [...rows, row(1, 0, 0)];
    const filters = { ...clearFilters, dir: 6, speed: 3, block: 1 };
    const r = explainPeaks(events, group, filters, null);
    expect(r.total.net).toBe(1);
    expect(r.points.get(0)?.net).toBe(2);
    expect(r.points.get(1)?.net).toBe(0);
    expect(r.matches.map((e) => e.start)).toEqual([3]);
    expect(r.bins.block.size).toBe(2);
    expect(explainPeaks(events, group, filters, 0).total.net).toBe(2);
    expect(explainPeaks(events, group, filters, 1).total.net).toBe(0);
  });
  it("omits zero contrasts and checks missing wind", () => {
    expect(peakEvents([{ ...rows[0], raw: { ...raw, ns: 20 } }], packed, [1], wind, "original")).toEqual([]);
    expect(() => peakEvents(rows, packed, [1], [], "original")).toThrow(/Missing wind/);
  });
});
