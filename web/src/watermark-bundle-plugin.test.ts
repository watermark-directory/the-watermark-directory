import { describe, expect, it } from "vitest";
import { exportJobs, mapLimit } from "../plugins/watermark-bundle";

describe("watermark-bundle export sweep", () => {
  it("caps the default concurrency below the core count", () => {
    expect(exportJobs({}, 12)).toBe(6);
    expect(exportJobs({}, 2)).toBe(2);
    expect(exportJobs({}, 0)).toBe(1);
  });

  it("honours WATERMARK_EXPORT_JOBS, and 1 is the serial path", () => {
    expect(exportJobs({ WATERMARK_EXPORT_JOBS: "1" }, 12)).toBe(1);
    expect(exportJobs({ WATERMARK_EXPORT_JOBS: "9" }, 12)).toBe(9);
    expect(exportJobs({ WATERMARK_EXPORT_JOBS: "nope" }, 12)).toBe(6);
    expect(exportJobs({ WATERMARK_EXPORT_JOBS: "0" }, 12)).toBe(6);
  });

  it("never runs more than the limit at once, and keeps results in input order", async () => {
    let live = 0;
    let peak = 0;
    const out = await mapLimit([5, 1, 4, 2, 3], 2, async (n) => {
      live += 1;
      peak = Math.max(peak, live);
      await new Promise((r) => setTimeout(r, n));
      live -= 1;
      return n * 10;
    });
    expect(peak).toBe(2);
    expect(out).toEqual([50, 10, 40, 20, 30]);
  });

  it("runs every item even when one reports failure", async () => {
    const seen: string[] = [];
    const oks = await mapLimit(["a", "b", "c"], 3, async (s) => {
      seen.push(s);
      return s !== "b";
    });
    expect(seen.sort()).toEqual(["a", "b", "c"]);
    expect(oks).toEqual([true, false, true]);
  });
});
