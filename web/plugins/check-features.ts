import { existsSync, readdirSync, readFileSync } from "node:fs";
import type { Features } from "./features";

// Check the actual artifact, including links emitted by MDX and site-specific pages.
// Shared retrieval data (ask-index.json, feeds) is deliberately outside these UI gates.
export function checkFeatures(dir: URL, flags: Features) {
  const read = (path: string) => readFileSync(new URL(path, dir), "utf8");
  const has = (path: string) => existsSync(new URL(path, dir));
  const expect = (actual: boolean, enabled: boolean, name: string) => {
    if (actual !== enabled) throw new Error(`${name} should be ${enabled ? "present" : "absent"}`);
  };

  const home = read("index.html");
  const index: { url: string }[] = JSON.parse(read("search-index.json"));
  for (const [route, enabled] of [
    ["ask", flags.ask],
    ["submit", flags.submissions],
    ["network/connect", flags.mcp],
    ["research/playground", flags.mcp],
  ] as const) {
    expect(has(`${route}/index.html`), enabled, route);
    expect(
      index.some((row) => row.url === `/${route}`),
      enabled,
      `Search result for ${route}`,
    );
    if (route === "ask" || route === "submit") {
      expect(home.includes(`class="topbar-${route}"`), enabled, `Header ${route}`);
      if (enabled) expect(read(`${route}/index.html`).includes(`id="${route}-form"`), true, route);
    }
  }
  expect(read("research/index.html").includes('id="mcp-form"'), false, "Embedded playground");
  if (flags.mcp)
    expect(read("research/playground/index.html").includes('id="mcp-form"'), true, "Playground form");
  expect(has("account/login/index.html"), flags.auth, "Sign-in page");
  expect(has(".well-known/mcp.json"), flags.mcp, "MCP manifest");
  expect(has(".well-known/ai-plugin.json"), flags.ask, "Ask manifest");
  expect(has("openapi.yaml"), flags.ask, "Ask API spec");

  const forbidden = [
    !flags.ask && /href="[^"]*\/ask\/?["?#]|id="ask-form"/,
    !flags.submissions && /href="[^"]*\/submit\/?["?#]|id="submit-form"/,
    !flags.docs && /\/api\/doc\//,
    !flags.mcp && /href="[^"]*\/(?:network\/connect|research\/playground)\/?["?#]|rel="mcp"|id="mcp-form"/,
    !flags.auth &&
      /href="[^"]*\/account(?:\/(?:login|logout|callback|admin))?\/?["?#]|id="account-chip-root"/,
  ].filter((re): re is RegExp => Boolean(re));
  if (!forbidden.length) return;
  for (const file of readdirSync(dir, { recursive: true, encoding: "utf8" })) {
    if (!file.endsWith(".html")) continue;
    const html = read(file);
    for (const re of forbidden) {
      const match = html.match(re);
      if (match) throw new Error(`Disabled feature in ${file}: ${match[0]}`);
    }
  }
}
