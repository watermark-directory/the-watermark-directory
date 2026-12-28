import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// The suites read the offline per-site bundles under `web/sites/<slug>/`. That tree is GENERATED
// (`watermark export --offline --all`, git-ignored — see sites/README.md), so on a fresh checkout
// it does not exist, and without this guard ~35 files fail one by one with an ENOENT or a
// "No content bundle found" that never says what to run. One check, one instruction.
//
// `mise run //web:check` rebuilds the tree before it runs anything, so this only ever fires for a
// bare `pnpm test`. It checks presence, not freshness: after a corpus or exporter change, rebuild.
export default function requireOfflineBundles(): void {
  const sites = join(dirname(fileURLToPath(import.meta.url)), "sites");
  if (existsSync(join(sites, "lima", "manifest.json"))) return;
  throw new Error(
    `No offline bundles under ${sites}.\n` +
      "They are generated, not committed. Build them first (a few seconds for the whole network):\n\n" +
      "  mise run //web:bundles        # = uv run watermark export --offline --all\n",
  );
}
