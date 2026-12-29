// Run the same command as pages.yml in an isolated working directory. Sparse files
// exercise the real filesystem walk and byte boundaries without storing large vectors.
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, truncateSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { parse } from "yaml";

const MiB = 1024 * 1024;
let root: string;

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), "pages-artifact-"));
  mkdirSync(join(root, "dist"));
});

afterEach(() => rmSync(root, { recursive: true, force: true }));

function file(path: string, bytes: number) {
  const full = join(root, "dist", path);
  mkdirSync(dirname(full), { recursive: true });
  writeFileSync(full, "");
  if (bytes) truncateSync(full, bytes);
}

function check(status: number) {
  const summary = join(root, "summary.md");
  writeFileSync(summary, "Earlier step\n");
  const result = spawnSync(process.execPath, [resolve("scripts/check-deploy.mjs")], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, GITHUB_STEP_SUMMARY: summary },
  });
  expect(result.status, result.stderr || result.stdout).toBe(status);
  const report = readFileSync(summary, "utf8");
  expect(report).toContain("Earlier step\n");
  expect(report).toContain(status ? "Pages artifact — failed" : "Pages artifact — passed");
  expect(report).toContain("Largest files");
  return report;
}

describe("Pages upload gate (#2576)", () => {
  it("runs unconditionally in the build job before the hidden-inclusive upload", () => {
    const workflow = parse(readFileSync("../.github/workflows/pages.yml", "utf8"));
    const steps = workflow.jobs.build.steps;
    const build = steps.findIndex((s: { run?: string }) => s.run === "pnpm run build");
    const upload = steps.findIndex((s: { uses?: string }) => s.uses?.startsWith("actions/upload-artifact@"));
    expect(build).toBeGreaterThanOrEqual(0);
    expect(upload).toBeGreaterThan(build + 1);
    expect(steps[upload - 1]).toMatchObject({
      "working-directory": "web",
      run: "node scripts/check-deploy.mjs",
    });
    expect(steps[upload - 1].if).toBeUndefined();
    expect(steps[upload - 1]["continue-on-error"]).toBeUndefined();
    expect(steps[upload].with).toMatchObject({ path: "web/dist", "include-hidden-files": true });
  });

  it("accepts offline vectors but rejects the hydrated index and names it in the summary", () => {
    const vector = "feeds/passage-embeddings.json";
    file(vector, 2);
    file(".well-known/discovery.json", 15);
    const pass = check(0);
    expect(pass).toContain("2 files");
    expect(pass).toContain("17 bytes)  .json");
    expect(pass.indexOf(".well-known/discovery.json")).toBeLessThan(pass.indexOf(vector));
    file(vector, 83_979_895);
    const fail = check(1);
    expect(fail).toContain(vector);
    expect(fail).toContain("83,979,895 bytes");
    expect(fail).toContain("per-file limit");
    expect(fail).not.toContain("artifact budget");
  });

  it("accepts the exact per-file cap and fails one byte over, even for hidden files", () => {
    file(".hidden", 25 * MiB);
    check(0);
    file(".hidden", 25 * MiB + 1);
    expect(check(1)).toContain(".hidden is 25.00 MiB (26,214,401 bytes)");
  });

  it("enforces total bytes independently of individual file size", () => {
    for (let i = 0; i < 21; i++) file(`part-${i}`, 25 * MiB);
    file("last", 20 * MiB);
    check(0);
    file("last", 20 * MiB + 1);
    const fail = check(1);
    expect(fail).toContain("over the 545 MiB artifact budget");
    expect(fail).not.toContain("per-file limit");
  });

  it("accepts 6,400 files and rejects a hidden 6,401st file", () => {
    for (let i = 0; i < 6400; i++) file(`page-${i}`, 0);
    check(0);
    file(".well-known/extra", 1);
    expect(check(1)).toContain("6,401 files in dist/, over the 6,400-file budget");
  });

  it("rejects an empty output directory", () => {
    expect(check(1)).toContain("No files in dist/");
  });
});
