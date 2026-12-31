/**
 * Vite plugin that runs `watermark export` for each configured site before the
 * Astro SSG build starts, encoding the data-tier → build dependency
 * machine-readably instead of relying on a separate CI step.
 *
 * Skip conditions (checked in order):
 *   1. WATERMARK_SKIP_EXPORT=1 in the environment
 *   2. options.skip === true
 *   3. watch mode (dev server) — unless WATERMARK_EXPORT_IN_DEV=1
 *
 * Dev mode (configureServer): watches the data dirs and re-exports on change
 * (300 ms debounce), then sends a full-reload to connected clients. Opt-in via
 * WATERMARK_EXPORT_IN_DEV=1 for the initial export on startup.
 *
 * Speed: the per-site exports are independent processes writing disjoint bundle
 * dirs, so they run CONCURRENTLY (WATERMARK_EXPORT_JOBS, default min(cores, 6);
 * 1 restores the serial path). Each site's output is buffered and printed whole
 * when it finishes, so logs never interleave. `buildStart` fires once per Vite
 * build pass (Astro runs a server pass and a client pass), so the sweep is
 * memoized per process — it used to run twice per `astro build`.
 *
 * handleHotUpdate: suppresses HMR for files inside data/site/bundles/ so the
 * plugin's own writes don't trigger an infinite reload loop.
 *
 * #1019/#1021 forward-compat seam: supply `buildArgs` to swap the CLI args
 * when `bosc catalog run` ships without touching plugin code. `cmd` is the
 * resolved base command (from `opts.cmd`) passed for reference; return only
 * the args to append after the binary's base args:
 *   buildArgs: (_cmd, slug) => ["catalog", "run", `watermark-export-${slug}`]
 */

import { spawn } from "node:child_process";
import * as os from "node:os";
import * as path from "node:path";
import { fileURLToPath } from "node:url";
import { bundleSiteSlugs, exportedSiteSlugs } from "@watermark/core/sites";
import type { Plugin, ViteDevServer, HmrContext } from "vite";

export interface WatermarkCommand {
  args: string[];
  label?: string;
  sites?: "all" | string[];
}

export interface WatermarkBundleOptions {
  sites?: string[];
  cmd?: string[];
  extraCommands?: WatermarkCommand[];
  skip?: boolean;
  cwd?: string;
  buildArgs?: (cmd: string[], slug: string) => string[];
}

// Tracking pages use the study and record counts, but publish no search shard.
export function exportArgs(_cmd: string[], slug: string): string[] {
  const args = ["--site", slug, "export", "--no-mirror"];
  if (!exportedSiteSlugs().includes(slug)) args.push("--no-embeddings");
  return args;
}

const DEFAULT_CMD = ["uv", "run", "watermark"];

const DATA_WATCH_DIRS = [
  "data/extracted",
  "data/site",
  "data/hypotheses",
  "data/scenarios",
  "data/reference",
];

const _pluginDir = path.dirname(fileURLToPath(import.meta.url));

function repoRoot(pluginDir: string): string {
  return path.resolve(pluginDir, "../..");
}

/** How many site exports run at once. Each loads the embedding model, so cap below the core count. */
export function exportJobs(env: NodeJS.ProcessEnv = process.env, cores = os.availableParallelism()): number {
  const raw = Number.parseInt(env.WATERMARK_EXPORT_JOBS ?? "", 10);
  if (Number.isFinite(raw) && raw >= 1) return raw;
  return Math.max(1, Math.min(cores, 6));
}

/**
 * Run one export. With `buffer`, stdout/stderr are captured and written in one piece when the
 * process exits (concurrent runs must not interleave); otherwise they stream straight through.
 */
function runExport(
  cmd: string[],
  args: string[],
  cwd: string,
  label: string,
  buffer: boolean,
): Promise<boolean> {
  const [bin, ...binArgs] = cmd;
  return new Promise((resolve) => {
    const child = spawn(bin, [...binArgs, ...args], {
      cwd,
      stdio: buffer ? ["ignore", "pipe", "pipe"] : "inherit",
      env: process.env,
    });
    const chunks: Buffer[] = [];
    child.stdout?.on("data", (c: Buffer) => chunks.push(c));
    child.stderr?.on("data", (c: Buffer) => chunks.push(c));
    const flush = () => {
      if (chunks.length > 0) process.stdout.write(Buffer.concat(chunks));
    };
    child.on("error", (err) => {
      flush();
      console.error(`[watermark-bundle] ${label} could not be spawned: ${err.message}`);
      resolve(false);
    });
    child.on("close", (status, signal) => {
      flush();
      if (status !== 0) {
        console.error(`[watermark-bundle] ${label} failed (exit ${status ?? signal ?? "signal"})`);
        resolve(false);
        return;
      }
      resolve(true);
    });
  });
}

/** Run `task` over `items`, at most `limit` at a time; every item runs even if one fails. */
export async function mapLimit<T, R>(
  items: readonly T[],
  limit: number,
  task: (item: T) => Promise<R>,
): Promise<R[]> {
  const results = new Array<R>(items.length);
  let next = 0;
  async function worker(): Promise<void> {
    while (next < items.length) {
      const i = next++;
      results[i] = await task(items[i]);
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return results;
}

export function watermarkBundle(opts: WatermarkBundleOptions = {}): Plugin {
  const sites = opts.sites ?? bundleSiteSlugs();
  const cmd = opts.cmd ?? DEFAULT_CMD;
  const cwd = opts.cwd ?? repoRoot(_pluginDir);
  // `--no-mirror`: every export would otherwise regenerate the checkout's ONE shared `.yidam/`
  // mirror, so a sweep left it holding whichever site finished last — and concurrent sites race
  // on it. The bundle the build reads does not depend on it; `watermark export` /
  // `watermark corpus-mirror` for the site you are working on is what refreshes the mirror.
  const buildArgs = opts.buildArgs ?? exportArgs;

  let debounceTimer: ReturnType<typeof setTimeout> | null = null;

  function shouldSkip(isWatch: boolean): boolean {
    if (process.env.WATERMARK_SKIP_EXPORT === "1") return true;
    if (process.env.VITEST) return true; // vitest loads Vite plugins but must not shell out
    if (opts.skip) return true;
    if (isWatch && process.env.WATERMARK_EXPORT_IN_DEV !== "1") return true;
    return false;
  }

  async function exportAll(): Promise<void> {
    const jobs = exportJobs();
    const started = Date.now();
    const buffer = jobs > 1 && sites.length > 1;
    const oks = await mapLimit(sites, jobs, (slug) =>
      runExport(cmd, buildArgs(cmd, slug), cwd, `--site ${slug} export`, buffer),
    );
    const failed = sites.filter((_, i) => !oks[i]);
    if (failed.length > 0) {
      throw new Error(
        `[watermark-bundle] export failed for site(s): ${failed.map((s) => `"${s}"`).join(", ")}`,
      );
    }
    for (const extra of opts.extraCommands ?? []) {
      const targets = extra.sites === "all" ? sites : extra.sites != null ? extra.sites : [null];
      for (const slug of targets) {
        const prefix = slug != null ? ["--site", slug] : [];
        const ok = await runExport(
          cmd,
          [...prefix, ...extra.args],
          cwd,
          extra.label ?? extra.args.join(" "),
          false,
        );
        if (!ok)
          throw new Error(`[watermark-bundle] extra command failed: ${extra.label ?? extra.args.join(" ")}`);
      }
    }
    const secs = ((Date.now() - started) / 1000).toFixed(1);
    console.log(
      `[watermark-bundle] exported ${sites.length} site(s) in ${secs}s (jobs=${Math.min(jobs, sites.length)})`,
    );
  }

  // One sweep per process for the build: Astro calls buildStart for the server pass AND the
  // client pass, and the data cannot change between them.
  let buildExport: Promise<void> | null = null;
  // Dev re-exports never overlap: a change landing mid-export queues exactly one follow-up.
  let devRunning = false;
  let devQueued = false;

  async function devExport(server: ViteDevServer | null): Promise<void> {
    if (devRunning) {
      devQueued = true;
      return;
    }
    devRunning = true;
    try {
      do {
        devQueued = false;
        try {
          await exportAll();
          server?.ws.send({ type: "full-reload" });
        } catch (err) {
          console.error((err as Error).message);
        }
      } while (devQueued);
    } finally {
      devRunning = false;
    }
  }

  return {
    name: "watermark-bundle",

    async buildStart() {
      const isWatch = (this as { meta?: { watchMode?: boolean } }).meta?.watchMode ?? false;
      if (shouldSkip(isWatch)) {
        console.log("[watermark-bundle] skipped (WATERMARK_SKIP_EXPORT or watch mode)");
        return;
      }
      buildExport ??= exportAll();
      await buildExport;
    },

    configureServer(server: ViteDevServer) {
      const bundlesDir = path.join(cwd, "data", "site", "bundles");
      const watchDirs = DATA_WATCH_DIRS.map((d) => path.join(cwd, d));

      function onChange(filePath: string) {
        if (filePath.startsWith(bundlesDir + path.sep)) return;
        if (debounceTimer != null) clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
          debounceTimer = null;
          console.log("[watermark-bundle] data changed — re-exporting...");
          void devExport(server);
        }, 300);
      }

      for (const dir of watchDirs) {
        server.watcher.add(dir);
      }
      server.watcher.on("change", onChange);
      server.watcher.on("add", onChange);
      server.watcher.on("unlink", onChange);

      if (process.env.WATERMARK_EXPORT_IN_DEV === "1") {
        console.log("[watermark-bundle] dev: running initial export...");
        void devExport(null);
      }

      return () => {
        if (debounceTimer != null) {
          clearTimeout(debounceTimer);
          debounceTimer = null;
        }
        server.watcher.off("change", onChange);
        server.watcher.off("add", onChange);
        server.watcher.off("unlink", onChange);
      };
    },

    handleHotUpdate({ file }: HmrContext) {
      const bundlesDir = path.join(cwd, "data", "site", "bundles");
      if (file.startsWith(bundlesDir + path.sep)) {
        return [];
      }
      return undefined;
    },
  };
}
