// Copy verified hydrated objects into the same local R2 store as wrangler pages dev.
import { execSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";

const root = resolve("../data/scenarios");
const manifests = resolve(root, "simulation-manifests");
const wrangler = execSync("mise where npm:wrangler").toString().trim();
const { getPlatformProxy } = createRequire(import.meta.url)(
  createRequire(import.meta.url).resolve("wrangler", { paths: [wrangler, resolve(wrangler, "lib")] }),
);
const proxy = await getPlatformProxy();
let count = 0;
try {
  const bucket = proxy.env.SIMULATIONS;
  for (const name of readdirSync(manifests).filter((n) => n.endsWith(".json"))) {
    const { objects } = JSON.parse(readFileSync(resolve(manifests, name), "utf8"));
    for (const [rel, { sha256, size }] of Object.entries(objects)) {
      const path = resolve(root, rel);
      if (!path.startsWith(`${root}/air-`)) throw new Error("Invalid simulation path");
      if (!existsSync(path)) continue;
      const bytes = readFileSync(path);
      if (bytes.length !== size || createHash("sha256").update(bytes).digest("hex") !== sha256)
        throw new Error(`Corrupt ${rel}`);
      const key = `v1/objects/sha256/${sha256.slice(0, 2)}/${sha256}.bin`;
      const old = await bucket.head(key);
      if (old?.customMetadata?.sha256 !== sha256 || old.size !== size) {
        await bucket.put(key, bytes, { customMetadata: { sha256 } });
      }
      count++;
    }
  }
  console.log(`Local R2 has ${count} hydrated simulation objects`);
} finally {
  await proxy.dispose();
}
