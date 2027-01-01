import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

it("renders individual cited records and keeps the full RPC response in Raw JSON", async () => {
  const submit = vi.fn();
  const form = {
    addEventListener: submit,
    querySelectorAll: () => [
      { name: "query", value: " permit " },
      { name: "limit", type: "number", value: "5" },
    ],
  };
  const rows = { innerHTML: "", hidden: true };
  const raw = { textContent: "" };
  const meta = { textContent: "" };
  const elements = new Map<string, unknown>([
    ["mcp-form", form],
    ["mcp-result-rows", rows],
    ["mcp-raw-pre", raw],
    ["mcp-response-meta", meta],
  ]);
  vi.stubGlobal("document", {
    getElementById: (id: string) => elements.get(id),
    querySelectorAll: () => [],
    querySelector: () => null,
  });
  const envelope = {
    results: [
      { title: "Permit <draft>", citation: { source: "permit.pdf", page: 3, evidence: "verified" } },
      { title: "Meeting" },
    ],
    truncated: true,
  };
  const rpc = {
    jsonrpc: "2.0",
    id: 2,
    result: { content: [{ type: "text", text: JSON.stringify(envelope) }], structuredContent: envelope },
  };
  const request = vi.fn().mockResolvedValueOnce(Response.json({})).mockResolvedValueOnce(Response.json(rpc));
  vi.stubGlobal("fetch", request);
  await import("./playground");
  const handler = submit.mock.calls.find(([event]) => event === "submit")?.[1];
  await handler({ preventDefault: vi.fn() });
  expect(JSON.parse(request.mock.calls[1][1].body).params).toEqual({
    name: "search_corpus",
    arguments: { query: "permit", limit: 5 },
  });
  expect(rows.hidden).toBe(false);
  expect(rows.innerHTML).toContain("Permit &lt;draft&gt;");
  expect(rows.innerHTML).toContain("permit.pdf");
  expect(rows.innerHTML).toContain("p. 3");
  expect(rows.innerHTML).toContain("[verified]");
  expect(rows.innerHTML).not.toContain("[open]");
  expect(meta.textContent).toMatch(/2 results .*Partial results/);
  expect(JSON.parse(raw.textContent)).toEqual(rpc);
});
