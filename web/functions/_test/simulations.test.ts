import { describe, expect, it, vi } from "vitest";
import { onRequest } from "../api/simulations/[hash]";

const hash = "12".repeat(32);
const request = new Request(`https://example.org/api/simulations/${hash}`);
const context = { request, params: { hash }, env: {}, waitUntil: vi.fn() };

describe("public simulation downloads", () => {
  it("streams immutable compressed bytes verbatim with the download filename", async () => {
    const data = new Uint8Array([0x78, 0x9c, 0xff]);
    const get = vi.fn(async () => ({
      body: new Blob([data]).stream(),
      size: data.length,
      customMetadata: { sha256: hash },
    }));
    const response = await onRequest({ ...context, env: { SIMULATIONS: { get } } });
    expect(get).toHaveBeenCalledWith(`v1/objects/sha256/12/${hash}.bin`);
    expect(response.headers.get("cache-control")).toContain("immutable");
    expect(response.headers.get("content-encoding")).toBeNull();
    expect(response.headers.get("content-disposition")).toContain(`${hash}.bin`);
    expect(new Uint8Array(await response.arrayBuffer())).toEqual(data);
  });
  it("does not cache failures or pass arbitrary keys to R2", async () => {
    const get = vi.fn(async () => null);
    const env = { SIMULATIONS: { get } };
    expect((await onRequest({ ...context, env, params: { hash: "../private" } })).status).toBe(404);
    expect(get).not.toHaveBeenCalled();
    expect((await onRequest(context)).status).toBe(503);
    const response = await onRequest({ ...context, env });
    expect(response.status).toBe(404);
    expect(response.headers.get("cache-control")).toBe("no-store");
    const wrong = async () => ({ body: new Blob().stream(), size: 0, customMetadata: { sha256: "bad" } });
    expect((await onRequest({ ...context, env: { SIMULATIONS: { get: wrong } } })).status).toBe(502);
  });
});
