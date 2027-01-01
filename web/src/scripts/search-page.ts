// The full /search results page (#308) — the "see all N results" surface. Shares the
// matcher + record-row grammar with the topbar dropdown via searchEngine.ts. Reads ?q from
// the URL, renders every match grouped by section, keeps the URL in sync as you type.
//
// This is the surface that owns the scope CHOICE (#1890). The dropdown states its scope and moves
// on; here a reader can widen from the site they arrived from to the whole network and back, and
// the choice rides in the URL so a shared link searches what the sender was looking at.
import {
  esc,
  makeIndexLoader,
  rank,
  renderAskHandoff,
  renderGroups,
  THIN_RESULTS,
  type SearchDoc,
  renderRow,
  type SiteShard,
} from "./searchEngine";

const input = document.getElementById("search-page-input") as HTMLInputElement | null;
const out = document.getElementById("search-page-results");
const form = document.getElementById("search-page-form") as HTMLFormElement | null;
const scopeBox = document.getElementById("search-page-scope") as HTMLSelectElement | null;
const sectionBox = document.getElementById("search-section") as HTMLSelectElement | null;
const filter = document.getElementById("search-filter");
const start = document.getElementById("search-start");
const status = document.getElementById("search-page-status");
const previewSize = 8;

if (input && out) {
  const indexUrl = input.dataset.index || "/search-index.json";
  const base = (input.dataset.base || "/").replace(/\/$/, "");

  let shards: SiteShard[] = [];
  try {
    shards = JSON.parse(input.dataset.shards || "[]") as SiteShard[];
  } catch (err) {
    console.error("search: malformed shard list", err);
  }
  const siteNames = new Map(shards.map((s) => [s.slug, s.label]));

  const params = new URLSearchParams(window.location.search);
  // Static HTML cannot see the visitor's query. Restore it before the first search.
  const query = params.get("q");
  if (query !== null) input.value = query;

  // Preserve a referring site's priority when widening a shared search.
  let home = shards.find((s) => s.slug === params.get("site"));
  let site = params.get("scope") === "network" ? "" : (home?.slug ?? "");
  if (scopeBox) scopeBox.value = site;
  let section = params.get("section") ?? "";
  const load = makeIndexLoader(indexUrl, shards, null);
  let hits: SearchDoc[] = [];
  let terms: string[] = [];

  const syncUrl = () => {
    const url = new URL(window.location.href);
    const set = (name: string, value: string) => {
      if (value) url.searchParams.set(name, value);
      else url.searchParams.delete(name);
    };
    set("q", input.value.trim());
    set("site", home?.slug ?? "");
    set("scope", home ? (site ? "site" : "network") : "");
    set("section", section);
    window.history.replaceState({}, "", url);
  };

  const announce = (message: string) => {
    if (status) status.textContent = message;
  };

  const display = () => {
    const q = input.value.trim();
    const rows = section ? hits.filter((d) => d.section === section) : hits;
    const ask = hits.length <= THIN_RESULTS ? renderAskHandoff(q, base, hits.length) : "";
    announce(
      rows.length
        ? `${rows.length.toLocaleString()} result${rows.length === 1 ? "" : "s"} for “${q}”`
        : `No matches for “${q}”`,
    );
    out.innerHTML = rows.length
      ? renderGroups(rows, terms, base, site ? undefined : siteNames, section ? Infinity : previewSize) + ask
      : `<p class="search-page-hint">Try fewer words or check the spelling. ${site ? '<button type="button" data-widen>Search all sites →</button>' : ""}</p>` +
        ask;
  };

  const run = () => {
    const q = input.value.trim();
    if (q.length < 2) section = "";
    syncUrl();
    if (filter) filter.hidden = true;
    if (start) start.hidden = q.length >= 2;
    out.innerHTML = "";
    if (q.length < 2) {
      announce(q ? "Enter at least two characters." : "");
      return;
    }
    announce("Searching…");
    const at = site;
    void load(at ? "site" : "network", at).then((docs) => {
      if (input.value.trim() !== q || site !== at) return;
      ({ hits, terms } = rank(docs, q, home?.slug ?? null));
      const counts = new Map<string, number>();
      for (const hit of hits) counts.set(hit.section, (counts.get(hit.section) ?? 0) + 1);
      if (section && !counts.has(section)) {
        section = "";
        syncUrl();
      }
      if (sectionBox && filter) {
        sectionBox.innerHTML =
          `<option value="">All sections (${hits.length})</option>` +
          Array.from(
            counts,
            ([label, n]) => `<option value="${esc(label)}">${esc(label)} (${n})</option>`,
          ).join("");
        sectionBox.value = section;
        filter.hidden = counts.size < 2;
      }
      display();
    });
  };

  const chooseSite = (slug: string) => {
    site = slug;
    if (site) home = shards.find((s) => s.slug === site);
    if (scopeBox) scopeBox.value = site;
    section = "";
    run();
  };
  scopeBox?.addEventListener("change", () => chooseSite(scopeBox.value));
  sectionBox?.addEventListener("change", () => {
    section = sectionBox.value;
    syncUrl();
    display();
  });
  start?.addEventListener("click", (e) => {
    const link = (e.target as HTMLElement).closest<HTMLElement>("[data-query]");
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    input.value = link.dataset.query ?? "";
    input.focus();
    run();
  });
  out.addEventListener("click", (e) => {
    const btn = (e.target as HTMLElement).closest("button");
    if (!btn) return;
    if (btn.hasAttribute("data-widen")) {
      scopeBox?.focus();
      chooseSite("");
    } else if (btn.dataset.section) {
      const rest = hits.filter((d) => d.section === btn.dataset.section).slice(previewSize);
      btn.insertAdjacentHTML(
        "afterend",
        rest.map((d) => renderRow(d, terms, base, site ? undefined : siteNames)).join(""),
      );
      (btn.nextElementSibling as HTMLElement | null)?.focus({ preventScroll: true });
      btn.remove();
    }
  });
  input.addEventListener("input", () => {
    section = "";
    run();
  });
  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    run();
  });
  if (input.value.trim()) run();
}
