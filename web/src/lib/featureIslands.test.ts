import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { build } from "vite";
import { afterEach, describe, expect, it, vi } from "vitest";
import { featureIslands } from "../../plugins/feature-islands";

afterEach(() => vi.unstubAllEnvs());

// Exercise Rollup itself: a helper in a disabled directory can still be
// required by an unrelated island, even through a dynamic import.
describe("client island builds (#2584)", () => {
  it.each([
    [false, false],
    [true, false],
    [false, true],
    [true, true],
  ])("Stories %s, Contacts %s", async (stories, contacts) => {
    vi.stubEnv("PUBLIC_STORIES_ENABLED", String(stories));
    vi.stubEnv("PUBLIC_CONTACTS_ENABLED", String(contacts));
    vi.stubEnv("PUBLIC_COGNITO_DOMAIN", "auth.example.org");
    vi.stubEnv("PUBLIC_COGNITO_CLIENT_ID", "fixture");

    const root = mkdtempSync(join(tmpdir(), "island-build-"));
    try {
      const islands = join(root, "packages/viz/islands");
      for (const feature of ["contacts", "stories"]) {
        mkdirSync(join(islands, feature), { recursive: true });
        writeFileSync(
          join(islands, feature, "Island.tsx"),
          `import "../contacts/shared"; import("./lazy"); console.log("${feature} root");`,
        );
        writeFileSync(join(islands, feature, "lazy.ts"), `console.log("${feature} lazy");`);
      }
      writeFileSync(join(islands, "contacts/shared.ts"), 'console.log("shared helper");');
      writeFileSync(join(islands, "always.ts"), 'import("./contacts/shared");');
      const result = await build({
        root,
        configFile: false,
        envPrefix: "PUBLIC_",
        logLevel: "silent",
        plugins: [featureIslands()],
        build: {
          write: false,
          rollupOptions: {
            input: ["stories/Island.tsx", "contacts/Island.tsx", "always.ts"].map((id) => join(islands, id)),
          },
        },
      });
      const code = [result]
        .flat()
        .flatMap((output) => ("output" in output ? output.output : []))
        .map((chunk) => (chunk.type === "chunk" ? chunk.code : ""))
        .join("\n");
      expect(code).toContain("shared helper");
      for (const kind of ["root", "lazy"]) {
        expect(code.includes(`stories ${kind}`)).toBe(stories);
        expect(code.includes(`contacts ${kind}`)).toBe(contacts);
      }
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });
});
