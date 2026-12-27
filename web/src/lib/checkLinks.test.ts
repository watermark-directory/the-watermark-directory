// The internal-link guard, watched failing (#2516). `check-links.mjs` was green over two dead
// links between study chapters because it skipped every document-relative href, so each case here
// runs it against a synthetic `dist/` (`CHECK_LINKS_DIST`) rather than trusting a green real build.
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";

const roots: string[] = [];
afterAll(() => {
  for (const r of roots) rmSync(r, { recursive: true, force: true });
});

/** Write a synthetic dist and run the guard over it. */
function runGuard(files: Record<string, string>, base = ""): { status: number | null; output: string } {
  const root = mkdtempSync(join(tmpdir(), "check-links-"));
  roots.push(root);
  for (const [name, html] of Object.entries(files)) {
    const file = join(root, name);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, html);
  }
  const run = spawnSync("node", ["scripts/check-links.mjs"], {
    encoding: "utf-8",
    env: { ...process.env, CHECK_LINKS_DIST: root, BASE_PATH: base },
  });
  return { status: run.status, output: `${run.stdout}${run.stderr}` };
}

const GOVERNANCE = { "study/governance/index.html": "<p>governance</p>" };

describe("check-links", () => {
  it("fails on a relative link that resolves inside the current chapter", () => {
    const { status, output } = runGuard({
      ...GOVERNANCE,
      "study/fiscal/index.html": '<a href="./governance">governance</a>',
    });
    expect(status).toBe(1);
    expect(output).toContain('/study/fiscal/governance (written "./governance")');
    expect(output).toContain("study/fiscal/index.html");
  });

  it("passes the same link from the cover, and `../` from a chapter", () => {
    const { status, output } = runGuard({
      ...GOVERNANCE,
      "study/index.html": '<a href="./governance">governance</a>',
      "study/fiscal/index.html": '<a href="../governance/#watch">governance</a>',
    });
    expect(output).toContain("OK");
    expect(status).toBe(0);
  });

  it("resolves relative links under a deploy base", () => {
    const files = { ...GOVERNANCE, "study/index.html": '<a href="governance">governance</a>' };
    expect(runGuard(files, "/preview").status).toBe(0);
  });

  it("still fails on a dead root-relative link", () => {
    const { status, output } = runGuard({ "index.html": '<a href="/nope/">x</a>' });
    expect(status).toBe(1);
    expect(output).toContain("✗ /nope/");
  });

  it("checks a script's src but not the markup its body builds", () => {
    const inline = { "index.html": '<script>el.innerHTML = `<a href="{url}">x</a>`;</script>' };
    expect(runGuard(inline).status).toBe(0);
    expect(runGuard({ "index.html": '<script src="/gone.js"></script>' }).status).toBe(1);
  });
});
