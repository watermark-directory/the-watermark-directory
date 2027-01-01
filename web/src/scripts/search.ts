// The topbar dropdown search. Matching + the record-row grammar live in the shared engine
// (searchEngine.ts) so the dropdown and the full /search page never drift. Reads config off
// the input's data attributes (set server-side): data-index, data-base, data-shards, data-site.
import {
  esc,
  makeIndexLoader,
  rank,
  renderAskHandoff,
  renderGroups,
  THIN_RESULTS,
  type SearchScope,
  type SiteShard,
} from "./searchEngine";

const box = document.getElementById("bosc-search") as HTMLInputElement | null;
const panel = document.getElementById("bosc-search-results");

if (box && panel) {
  const indexUrl = box.dataset.index || "/search-index.json";
  const base = (box.dataset.base || "/").replace(/\/$/, "");

  let shards: SiteShard[] = [];
  try {
    shards = JSON.parse(box.dataset.shards || "[]") as SiteShard[];
  } catch (err) {
    console.error("search: malformed shard list", err);
  }
  const homeSlug = box.dataset.site || null;
  const homeLabel = box.dataset.siteLabel || "";
  // Standing on a built site → that site + the network-global content. Anywhere else there is no
  // site to scope to, so the box searches every site's record (#1890).
  const scope: SearchScope = homeSlug ? "site" : "network";
  const siteNames = new Map(shards.map((s) => [s.slug, s.label]));

  // The full results page is a network-global route (root, not under a site base). Carry the site
  // the reader is standing on, so "see all" lands on the same scope the dropdown just searched —
  // and gives them the control to widen it there.
  const allUrl = (q: string): string => {
    const p = new URLSearchParams({ q });
    if (homeSlug) p.set("site", homeSlug);
    return `${base}/search?${p.toString()}`;
  };

  // `homeLabel` is a registry `place`, not reader input — but it lands in innerHTML, and every
  // other data-derived string on this path goes through `esc`. The exception is the thing that
  // rots.
  const scopeNote =
    scope === "site"
      ? `<strong>${esc(homeLabel)}</strong> + shared pages`
      : `<strong>All sites</strong> · ${shards.length} locations`;

  const load = makeIndexLoader(indexUrl, shards, homeSlug);

  const close = () => {
    panel.hidden = true;
  };
  const run = () => {
    const q = box.value.trim();
    const head = `<div class="search-scope"><span>${scopeNote}</span><button type="button" aria-label="Close search suggestions">Close ×</button></div>`;
    const footer = (label: string) => `<a class="search-foot" href="${esc(allUrl(q))}">${label} →</a>`;
    panel.hidden = false;
    panel.scrollTop = 0;
    if (q.length < 2) {
      panel.innerHTML =
        head +
        '<div class="search-empty">Enter at least two characters to find records, people or topics.</div>' +
        footer("Open full search");
      return;
    }
    panel.innerHTML = head + '<div class="search-empty">Searching…</div>';
    void load(scope).then((docs) => {
      if (panel.hidden || box.value.trim() !== q) return;
      const { hits, terms } = rank(docs, q, homeSlug);
      const ask = hits.length <= THIN_RESULTS ? renderAskHandoff(q, base, hits.length) : "";
      const preview = hits.length
        ? renderGroups(hits.slice(0, 6), terms, base, scope === "network" ? siteNames : undefined)
        : '<div class="search-empty">No matches. Try fewer words or change the search area.</div>';
      const label = hits.length
        ? `View ${hits.length.toLocaleString()} result${hits.length === 1 ? "" : "s"}`
        : "Open full search";
      panel.innerHTML = head + preview + ask + footer(label);
    });
  };

  panel.addEventListener("click", (e) => {
    if ((e.target as HTMLElement).closest("button")) close();
  });
  box.addEventListener("input", run);
  box.addEventListener("focus", run);
  box.addEventListener("click", () => {
    if (panel.hidden) run();
  });
  box.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "Enter") {
      e.preventDefault();
      window.location.href = allUrl(box.value.trim());
    }
    if (e.key === "ArrowDown" && !panel.hidden) {
      e.preventDefault();
      panel.querySelector("a")?.focus();
    }
  });
  panel.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const links = Array.from(panel.querySelectorAll("a"));
    const i = links.indexOf(e.target as HTMLAnchorElement);
    const next = i + (e.key === "ArrowDown" ? 1 : -1);
    (links[next] ?? box).focus();
  });
  document.addEventListener("keydown", (e) => {
    if (e.defaultPrevented || e.isComposing) return;
    if ((e.metaKey || e.ctrlKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "k") {
      e.preventDefault();
      const field = (document.getElementById("search-page-input") as HTMLInputElement | null) ?? box;
      field.focus();
      field.select();
      if (field === box && panel.hidden) run();
    } else if (e.key === "Escape" && !panel.hidden) {
      e.preventDefault();
      box.focus();
      close();
    }
  });
  const dismissOutside = (e: Event) => {
    const target = e.target as Node;
    if (!panel.contains(target) && target !== box) close();
  };
  document.addEventListener("click", dismissOutside);
  document.addEventListener("focusin", dismissOutside);
}
