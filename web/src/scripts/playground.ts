// MCP Playground client (#918). Framework-free, in the style of ask.ts.
// Calls POST /api/mcp (JSON-RPC 2.0 + SSE) and renders tool results with
// provenance-tagged rows. Handles: tool selection, form selection,
// example injection, SSE streaming response, abort, and tab switching.

import { drainSse } from "@watermark/functions/api/_lib/sse";

// ─── Types ────────────────────────────────────────────────────────────────────

/** The structured provenance every result-bearing tool now attaches (#1584) — see
 * `functions/api/_lib/mcpCitation.ts`. Absent fields mean the source carries no such value. */
interface ResultCitation {
  source?: string;
  document_id?: string;
  page?: number;
  pages?: number[];
  evidence?: string;
  label?: string;
}

interface CorpusResult {
  display?: string;
  kind?: string;
  site?: string;
  detail?: string;
  claim?: string;
  status?: string;
  entry_count?: number;
  /** The uniform citation object — the row's real provenance. */
  citation?: ResultCitation;
  evidence?: string;
  source?: string;
  page?: number;
  text?: string;
  snippet?: string;
  title?: string;
  // timeline / entity / hypothesis / document fields
  date?: string;
  category?: string;
  name?: string;
  role?: string;
  description?: string;
  collection?: string;
}

type EvidenceKind = "verified" | "inference" | "open" | "gap" | "key" | "filename";

// ─── DOM handles ─────────────────────────────────────────────────────────────

const endpoint = "/api/mcp";

const form = document.getElementById("mcp-form") as HTMLFormElement | null;
const submitBtn = document.getElementById("mcp-submit") as HTMLButtonElement | null;
const abortBtn = document.getElementById("mcp-abort") as HTMLButtonElement | null;

const resultEmpty = document.getElementById("mcp-result-empty");
const resultRows = document.getElementById("mcp-result-rows");
const rawPre = document.getElementById("mcp-raw-pre");
const metaEl = document.getElementById("mcp-response-meta");

// ─── Session state ────────────────────────────────────────────────────────────

let sessionId: string | null = null;
let selectedTool = "search_corpus";
let abort: AbortController | null = null;
let rpcId = 1;

// ─── Tool picker ──────────────────────────────────────────────────────────────

const rows = document.querySelectorAll<HTMLButtonElement>(".tool-row");
const panels = document.querySelectorAll<HTMLFieldSetElement>("[data-schema]");
for (const row of rows) {
  row.addEventListener("click", () => {
    const tool = row.dataset.tool;
    if (!tool || tool === selectedTool) return;
    selectedTool = tool;
    clearResults();
    for (const button of rows) button.setAttribute("aria-pressed", String(button === row));
    for (const panel of panels) {
      panel.disabled = panel.hidden = panel.dataset.schema !== tool;
    }
  });
}

for (const button of document.querySelectorAll<HTMLButtonElement>("[data-example]")) {
  button.addEventListener("click", () => {
    const example = JSON.parse(button.dataset.example ?? "{}");
    const panel = button.closest("fieldset");
    if (!panel) return;
    for (const input of panel.querySelectorAll<HTMLInputElement | HTMLSelectElement>("input, select")) {
      input.value = example[input.name] ?? "";
    }
    clearResults();
    panel.querySelector("input")?.focus();
  });
}

form?.addEventListener("reset", clearResults);
if (submitBtn) submitBtn.disabled = false;

// ─── MCP JSON-RPC client ──────────────────────────────────────────────────────

// Captures the Mcp-Session-Id response header (spec: only the initialize response carries it)
async function initSession(signal: AbortSignal): Promise<void> {
  if (sessionId) return;
  const id = rpcId++;
  const body = JSON.stringify({
    jsonrpc: "2.0",
    id,
    method: "initialize",
    params: {
      protocolVersion: "2025-06-18",
      clientInfo: { name: "mcp-playground", version: "1.0.0" },
      capabilities: {},
    },
  });
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body,
    signal,
  });
  if (!res.ok) throw new Error(`Research tools unavailable (HTTP ${res.status}). Try again later.`);
  sessionId = res.headers.get("mcp-session-id");
  // Send the initialized notification (no response expected)
  if (sessionId) {
    void fetch(endpoint, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "mcp-session-id": sessionId,
      },
      body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }),
    });
  }
}

// ─── Form submission ──────────────────────────────────────────────────────────

form?.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!form || abort) return;

  const params: Record<string, unknown> = {};
  for (const input of form.querySelectorAll<HTMLInputElement | HTMLSelectElement>(
    "fieldset:enabled :is(input,select)",
  )) {
    const value = input.value.trim();
    if (value) params[input.name] = input.type === "number" ? Number(value) : value;
  }

  clearResults();
  setStreaming(true);
  abort = new AbortController();
  const signal = abort.signal;

  try {
    // Ensure we have a session
    await initSession(signal);
    const t0 = performance.now();
    const rpcParams = { name: selectedTool, arguments: params };

    // POST to the MCP endpoint
    const id = rpcId++;
    const reqBody = JSON.stringify({
      jsonrpc: "2.0",
      id,
      method: "tools/call",
      params: rpcParams,
    });
    const headers: Record<string, string> = { "content-type": "application/json" };
    if (sessionId) headers["mcp-session-id"] = sessionId;

    const res = await fetch(endpoint, {
      method: "POST",
      headers,
      body: reqBody,
      signal,
    });

    const ms = Math.round(performance.now() - t0);
    const ct = res.headers.get("content-type") ?? "";
    let rpcResponse: unknown;
    let rawText: string;

    if (ct.includes("text/event-stream")) {
      rawText = await res.text();
      const buf = rawText;
      const { events } = drainSse(buf);
      for (const evt of events) {
        if (evt.event === "message" || evt.event === "") {
          try {
            rpcResponse = JSON.parse(evt.data);
          } catch {
            /* skip */
          }
        }
      }
    } else {
      rawText = await res.text();
      try {
        rpcResponse = JSON.parse(rawText);
      } catch {
        /* ignore */
      }
    }

    if (!res.ok && !rpcResponse) throw new Error(`Query failed (HTTP ${res.status}). Try again later.`);
    renderResponse(rpcResponse, rawText, ms);
  } catch (err: unknown) {
    if (err instanceof Error && err.name === "AbortError") {
      clearResults();
      setMeta("Cancelled");
    } else {
      const msg = err instanceof Error ? err.message : String(err);
      renderError(msg);
    }
  } finally {
    setStreaming(false);
    abort = null;
  }
});

abortBtn?.addEventListener("click", () => {
  abort?.abort();
});

// ─── Rendering ────────────────────────────────────────────────────────────────

function setStreaming(on: boolean): void {
  if (submitBtn) submitBtn.disabled = on;
  if (abortBtn) abortBtn.hidden = !on;
  for (const panel of panels) panel.disabled = on || panel.hidden;
  for (const button of document.querySelectorAll<HTMLButtonElement>(
    ".tool-row, #mcp-form button[type=reset]",
  )) {
    button.disabled = on;
  }
  if (on) {
    if (resultEmpty) resultEmpty.hidden = true;
    setMeta("Running query…");
  }
}

function clearResults(): void {
  if (resultRows) {
    resultRows.innerHTML = "";
    resultRows.hidden = true;
  }
  if (resultEmpty) {
    resultEmpty.hidden = false;
    const label = resultEmpty.querySelector(".rv-empty-label");
    if (label) label.textContent = "Run a query to see matching records and sources.";
  }
  document.querySelector<HTMLButtonElement>('.rv-tab[data-tab="result"]')?.click();
  if (rawPre) rawPre.textContent = "";
  setMeta("");
}

function setMeta(text: string): void {
  if (metaEl) metaEl.textContent = text;
}

function evBadge(kind: EvidenceKind, label?: string): string {
  const isFile = kind === "filename";
  return `<span class="ev-badge ev-${esc(kind)}">${isFile ? esc(label ?? "") : `[${esc(label ?? kind)}]`}</span>`;
}

function renderResponse(data: unknown, raw: string, ms: number): void {
  // Show raw
  if (rawPre) rawPre.textContent = data ? JSON.stringify(data, null, 2) : raw;

  const rpc = data as {
    result?: {
      content?: CorpusResult[];
      structuredContent?: { results: CorpusResult[]; truncated?: boolean };
      isError?: boolean;
    };
    error?: { message?: string };
  } | null;
  if (!rpc) {
    renderError("No response received.");
    return;
  }
  if (rpc.error) {
    renderError(rpc.error.message ?? "Unknown error");
    return;
  }

  if (!rpc.result) {
    renderError("No tool result received.");
    return;
  }
  if (rpc.result.isError) {
    renderError(rpc.result.content?.[0]?.text ?? "Tool call failed.");
    return;
  }
  const content = rpc.result.structuredContent?.results ?? rpc.result.content ?? [];

  if (resultEmpty) resultEmpty.hidden = true;
  if (resultRows) resultRows.hidden = false;

  if (content.length === 0) {
    if (resultRows) resultRows.hidden = true;
    if (resultEmpty) {
      resultEmpty.hidden = false;
      const label = resultEmpty.querySelector(".rv-empty-label");
      if (label) label.textContent = "No matches. Try fewer filters or different search terms.";
    }
    setMeta(`0 results · ${ms} ms`);
    return;
  }

  const html = content.map((r) => buildResultRow(r)).join("");
  if (resultRows) resultRows.innerHTML = html;
  setMeta(
    `${content.length} result${content.length !== 1 ? "s" : ""} · ${ms} ms${rpc.result.structuredContent?.truncated ? " · Partial results" : ""}`,
  );
}

/** The page locator a row cites — `pp. 4-5` for a span, `p. 4` for one page, "" for none. */
function pageLabel(c: ResultCitation | undefined, fallback: number | undefined): string {
  const pages = c?.pages;
  if (pages && pages.length > 1) return `pp. ${pages[0]}-${pages[pages.length - 1]}`;
  const one = c?.page ?? pages?.[0] ?? fallback;
  return one != null ? `p. ${one}` : "";
}

function buildResultRow(r: CorpusResult): string {
  const c = r.citation;
  const evidence = c?.evidence ?? r.evidence;
  const source = c?.source ?? c?.document_id ?? r.source ?? "";
  const page = pageLabel(c, r.page);
  const title = r.title ?? r.display ?? r.name;
  const context = [
    r.site,
    r.date,
    r.kind,
    r.category,
    r.status,
    r.entry_count != null ? `${r.entry_count} files` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  const text =
    r.text ?? r.snippet ?? r.description ?? r.detail ?? r.claim ?? (!title ? JSON.stringify(r) : "");

  return `
    <div class="result-row">
      <div class="result-meta">
        ${esc(context)}
        ${evidence ? evBadge(evidence as EvidenceKind) : ""}
        ${source ? evBadge("filename", source) : ""}
        ${page ? `<span class="result-page">${esc(page)}</span>` : ""}
      </div>
      ${title ? `<strong>${esc(title)}</strong>` : ""}
      ${text ? `<p class="result-text">${esc(text)}</p>` : ""}
    </div>
  `;
}

function renderError(msg: string): void {
  if (resultEmpty) {
    resultEmpty.hidden = false;
    const label = resultEmpty.querySelector(".rv-empty-label");
    if (label) label.textContent = `Error: ${msg}`;
  }
  setMeta("Query failed");
}

function esc(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// ─── Tab switching ────────────────────────────────────────────────────────────

for (const tab of document.querySelectorAll<HTMLButtonElement>(".rv-tab")) {
  tab.addEventListener("click", () => {
    const name = tab.dataset.tab;
    if (!name) return;

    for (const t of document.querySelectorAll<HTMLButtonElement>(".rv-tab")) {
      const active = t.dataset.tab === name;
      t.classList.toggle("rv-tab--active", active);
      t.setAttribute("aria-pressed", active ? "true" : "false");
    }

    const resultPane = document.getElementById("mcp-result-pane");
    const rawPane = document.getElementById("mcp-raw-pane");
    if (resultPane) resultPane.hidden = name !== "result";
    if (rawPane) rawPane.hidden = name !== "raw";
  });
}
