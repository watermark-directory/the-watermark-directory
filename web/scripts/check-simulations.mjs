// Exercise the public URL, the exact compressed checksum, and the browser decoder.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { setTimeout as delay } from "node:timers/promises";
const dir = new URL("../../data/scenarios/simulation-manifests/", import.meta.url);
const origin = new URL(process.argv[2]);
const seen = new Set();
let count = 0;
for (const name of readdirSync(dir).filter((n) => n.endsWith(".json"))) {
  const { site, objects } = JSON.parse(readFileSync(new URL(name, dir), "utf8"));
  for (const { sha256, size, encoding } of Object.values(objects)) {
    const group = `${site}/${encoding}`;
    if (seen.has(group) && !process.argv.includes("--all")) continue;
    const url = new URL(`/api/simulations/${sha256}`, origin);
    for (let attempt = 0; ; attempt++) {
      try {
        const res = await fetch(url, { redirect: "error", signal: AbortSignal.timeout(30000) });
        if (!res.ok || !res.headers.get("cache-control")?.includes("immutable"))
          throw new Error(`Unexpected response at ${url}: ${res.status}`);
        const bytes = await res.arrayBuffer();
        if (
          bytes.byteLength !== size ||
          createHash("sha256").update(new Uint8Array(bytes)).digest("hex") !== sha256
        )
          throw new Error(`Wrong bytes at ${url}`);
        const data = await new Response(
          new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate")),
        ).arrayBuffer();
        if (encoding === "plume-json-v1") JSON.parse(new TextDecoder().decode(data));
        else if (!data.byteLength || data.byteLength % 6) throw new Error("Invalid RLE planes");
        break;
      } catch (error) {
        if (attempt >= 2) throw error;
        await delay(2500);
      }
    }
    seen.add(group);
    count++;
  }
}
if (!count) throw new Error("Missing release records");
console.log(`Verified ${count} simulation downloads from ${origin.host}`);
