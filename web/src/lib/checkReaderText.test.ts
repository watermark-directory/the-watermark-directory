// `check-reader-text.mjs`, watched failing: each kind of shorthand is planted in a synthetic
// `dist/` through `CHECK_READER_TEXT_DIST`, in the `checkSiteScope.test.ts` idiom. Assertions are
// on the message, never just the exit code.
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";

const roots: string[] = [];
afterAll(() => {
  for (const r of roots) rmSync(r, { recursive: true, force: true });
});

const BOARD =
  '<main><article id="H1-DRAW" class="lead lead--signal"><h2>The cooling draw</h2></article></main>';

function runGuard(files: Record<string, string>): string {
  const root = mkdtempSync(join(tmpdir(), "check-reader-text-"));
  roots.push(root);
  for (const [path, body] of Object.entries({ "network/lima/leads/index.html": BOARD, ...files })) {
    const file = join(root, path);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, body);
  }
  try {
    return execFileSync("node", ["scripts/check-reader-text.mjs"], {
      encoding: "utf-8",
      env: { ...process.env, CHECK_READER_TEXT_DIST: root },
      stdio: ["ignore", "pipe", "pipe"],
    });
  } catch (e) {
    const err = e as { stdout?: string; stderr?: string };
    return `${err.stdout ?? ""}${err.stderr ?? ""}`;
  }
}

describe("check-reader-text", () => {
  it("passes plain labels, and ids or paths that are only link targets", () => {
    const out = runGuard({
      "research/index.html":
        '<p>See <a href="/network/lima/leads#H1-DRAW" title="data/x/y.yaml">the draw</a></p>',
      "network/lima/record/index.html": "<p>Res #548-25 and Lot #7658</p>",
    });
    expect(out).toContain("check-reader-text: OK");
    expect(out).toContain("1 lead ids known");
  });

  it("fails a tracker number in prose, and names the page", () => {
    const out = runGuard({ "research/index.html": "<p>A coercion sub-thesis (&#35;903): in towns</p>" });
    expect(out).toContain("research/index.html");
    expect(out).toContain("tracker number #903");
  });

  it("reads past an angle bracket inside an attribute", () => {
    const out = runGuard({
      "research/index.html": '<td data-source="data/sos/<site>/ (#1951)">Filings</td>',
    });
    expect(out).toContain("check-reader-text: OK");
  });

  it("fails a code span that is only a tracker number", () => {
    const out = runGuard({ "docs/x/index.html": "<p>A <code>#233</code> extension narrative</p>" });
    expect(out).toContain("tracker number #233");
  });

  it("fails a lead id in prose", () => {
    const out = runGuard({
      "network/lima/study/f/project-bosc/missing/index.html": "<p>Tracked as <span>H1-DRAW</span></p>",
    });
    expect(out).toContain("lead id H1-DRAW");
  });

  it("fails a raw path on the record hub", () => {
    const out = runGuard({ "network/lima/record/index.html": "<p>meeting · findlay/meeting-index.yaml</p>" });
    expect(out).toContain("file path findlay/meeting-index.yaml");
  });

  it("leaves a transcribed page and code alone", () => {
    const out = runGuard({
      "network/lima/doc/abc/index.html": "<p>motion #113 carried</p>",
      "docs/x/index.html": "<pre>fixes #903</pre>",
    });
    expect(out).toContain("check-reader-text: OK");
  });
});
