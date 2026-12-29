import { afterEach, expect, it, vi } from "vitest";
import { loadWindowBuffer, simulationUrl } from "./loadWindowBuffer";

afterEach(() => {
  vi.unstubAllGlobals();
});

it("uses the same immutable URL for download and verified replay", async () => {
  vi.stubGlobal("location", { href: "https://site.example/network/site/" });
  const raw = new Uint8Array([1, 2, 3, 4, 5, 6]);
  const bytes = await new Response(
    new Blob([raw]).stream().pipeThrough(new CompressionStream("deflate")),
  ).arrayBuffer();
  const hash = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), (x) =>
    x.toString(16).padStart(2, "0"),
  ).join("");
  const fetcher = vi.fn(async () => new Response(bytes));
  vi.stubGlobal("fetch", fetcher);
  const src = "/network/site/feeds/air/dispersion.json";
  const signal = new AbortController().signal;
  expect(simulationUrl(src, hash).href).toBe(`https://site.example/api/simulations/${hash}`);
  expect(new Uint8Array(await loadWindowBuffer(src, { series_sha256: hash }, signal))).toEqual(raw);
  expect(fetcher).toHaveBeenCalledWith(simulationUrl(src, hash), { signal });
  await expect(loadWindowBuffer(src, { series_sha256: "0".repeat(64) }, signal)).rejects.toThrow("checksum");
  expect(() => simulationUrl(src, "../escape")).toThrow();
});
