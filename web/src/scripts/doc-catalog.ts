import { features } from "@watermark/core/features";
// Documents catalog filtering (#725, rebuilt for #1887).
//
// The old version filtered the rows of one giant SSR'd table, because there WAS only one table —
// all 3,247 documents on a single 2.0 MB page. Listings are paginated now, so filtering the
// visible rows would quietly search 250 of 1,619 files and report a confident, wrong count.
//
// Instead this fetches the per-site `catalog.json` (built by
// `pages/network/[site]/record/documents/catalog.json.ts`) the first time a filter is touched, and
// renders matches across the WHOLE listing — scoped to this page's collection/container. The
// fetch is lazy so a reader who never filters never pays for it, and everything degrades to the
// SSR page plus its pager with JS off.
import {
  type CatalogRow,
  compareDocs,
  type DocFilters,
  inCatalogScope,
  matchesCatalogRow,
  READS_ANCHOR,
  matchesDoc,
} from "@watermark/core/docCatalog";
import { ACCESS_CHIP, docApiUrl } from "@watermark/core/docView";
import { documentId } from "@watermark/core/documentId";

const EXCLUDED_LABEL: Record<string, string> = {
  "os-artifact": "OS artifact",
  "inline-image": "inline image",
  "web-page-sidecar": "page sidecar",
};

const tools = document.querySelector<HTMLElement>("[data-doc-filters]");
const table = document.querySelector<HTMLTableElement>(".doccat table");

if (tools && table) {
  const tbody = table.tBodies[0];
  const ssrRows = Array.from(tbody.rows);
  const search = tools.querySelector<HTMLInputElement>(".doccat-search");
  const selects = Array.from(tools.querySelectorAll<HTMLSelectElement>("select[data-filter]"));
  const clear = tools.querySelector<HTMLButtonElement>(".doccat-clear");
  const count = tools.querySelector<HTMLElement>(".doccat-count");
  const empty = document.querySelector<HTMLElement>(".doccat-empty");
  const pager = document.querySelector<HTMLElement>(".docpager");
  // Ask the header which column it is, rather than counting columns: a count-based test
  // ("more than four cells") silently inverts the moment a column is added anywhere in the
  // table, which is exactly what #1898's extraction column did to it.
  const headers = Array.from(table.tHead?.rows[0].cells ?? []);
  const showFolder = headers.some((cell) => cell.dataset.sort === "folder");

  const catalogUrl = tools.dataset.catalog ?? "";
  // `looseOnly` scopes to files with no container — the "outside a production" table, which must
  // not silently widen to the whole collection when filtered.
  const scope = {
    collection: tools.dataset.collection ?? "",
    container: tools.dataset.container ?? "",
    looseOnly: tools.dataset.loose === "true",
  };

  // The toolbar is inert without JS, so it ships hidden — reveal it now.
  tools.hidden = false;

  let listing: CatalogRow[] | null = null;
  let loading: Promise<CatalogRow[]> | null = null;

  /** Fetch (once) and narrow the catalog to the listing this page shows. */
  const loadListing = (): Promise<CatalogRow[]> => {
    if (listing) return Promise.resolve(listing);
    if (loading) return loading;
    loading = fetch(catalogUrl)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(String(res.status)))))
      .then((data: { rows: CatalogRow[] }) => {
        listing = data.rows.filter((row) => inCatalogScope(row, scope));
        return listing;
      })
      .catch(() => {
        // Offline or a stale asset: fall back to filtering the SSR page rather than blanking it.
        listing = null;
        loading = null;
        return [];
      });
    return loading;
  };

  /** Mirrors `formatBytes` in @watermark/core/feeds — kept local so the script stays dependency-light. */
  const formatBytes = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    const units = ["KB", "MB", "GB", "TB"];
    let value = bytes / 1024;
    let unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit += 1;
    }
    return `${value < 10 ? value.toFixed(1) : Math.round(value)} ${units[unit]}`;
  };

  const relOf = (row: CatalogRow): string =>
    [row.c, row.k, row.f, row.n].filter((part) => part !== "").join("/");

  /** The document's permalink — the handle is derived, so no lookup table rides along. */
  const pagePath = (rel: string): string => `${table.dataset.docBase ?? ""}${documentId(rel)}/`;

  /** Where a row's single record renders (#1898); `r` is stored relative to the site root. */
  const recordPath = (row: CatalogRow): string => `${table.dataset.siteBase ?? "/"}${row.r ?? ""}`;

  const renderRow = (row: CatalogRow): HTMLTableRowElement => {
    const rel = relOf(row);
    const tr = document.createElement("tr");
    Object.assign(tr.dataset, {
      name: row.n.toLowerCase(),
      size: String(row.s),
      type: row.t,
      access: row.a,
      extraction: row.e ? "extracted" : "catalogued",
    });
    const chip = row.a === "published" || row.a === "dev-only" ? ACCESS_CHIP[row.a] : ACCESS_CHIP.absent;

    const file = document.createElement("td");
    file.className = "file";
    if (row.x && !features.docs) {
      file.textContent = row.n;
    } else {
      const link = document.createElement("a");
      link.textContent = row.n;
      link.href = row.x ? docApiUrl(rel) : pagePath(rel);
      file.appendChild(link);
    }
    if (row.x) {
      const mark = document.createElement("span");
      mark.className = "dchip dchip--lfs doccat-excluded";
      mark.textContent = EXCLUDED_LABEL[row.x] ?? row.x;
      file.appendChild(mark);
    }
    tr.appendChild(file);

    if (showFolder) {
      const folder = document.createElement("td");
      folder.className = "doccat-folder";
      folder.textContent = row.f || "—";
      tr.appendChild(folder);
    }

    const type = document.createElement("td");
    const typeChip = document.createElement("span");
    typeChip.className = "dchip dchip--type";
    typeChip.textContent = row.t;
    type.appendChild(typeChip);
    tr.appendChild(type);

    const size = document.createElement("td");
    size.className = "num";
    size.textContent = formatBytes(row.s);
    tr.appendChild(size);

    const access = document.createElement("td");
    const accessChip = document.createElement("span");
    accessChip.className = `dchip ${chip.cls}`;
    accessChip.textContent = chip.label;
    access.appendChild(accessChip);
    tr.appendChild(access);

    // Extraction (#1898) — mirrors DocTable.astro: a chip linking to the record, or a bare dash.
    // With more than one record the chip lands on the reads section of the document's page, which
    // shows them all, rather than picking one of them and calling it the extraction.
    const extraction = document.createElement("td");
    if (row.e) {
      extraction.className = "doccat-extraction";
      const chipLink = document.createElement("a");
      chipLink.className = "dchip dchip--extracted";
      chipLink.textContent = row.e === 1 ? "extracted" : `extracted · ${row.e} records`;
      chipLink.href = row.r ? recordPath(row) : `${pagePath(rel)}#${READS_ANCHOR}`;
      extraction.appendChild(chipLink);
    } else {
      extraction.className = "doccat-none";
      extraction.textContent = "—";
    }
    tr.appendChild(extraction);

    return tr;
  };

  const currentFilters = (): { query: string; filters: DocFilters; folder: string } => {
    const filters: DocFilters = {};
    let folder = "";
    for (const select of selects) {
      const key = select.dataset.filter;
      if (key === "folder") folder = select.value;
      else if (key) filters[key as keyof DocFilters] = select.value;
    }
    return { query: search?.value ?? "", filters, folder };
  };

  const isActive = (): boolean => {
    const { query, filters, folder } = currentFilters();
    return query.trim() !== "" || folder !== "" || Object.values(filters).some((v) => v);
  };

  /** Restore the untouched SSR page — the pager is meaningful again. */
  const reset = (): void => {
    tbody.replaceChildren(...ssrRows);
    for (const row of ssrRows) row.hidden = false;
    if (pager) pager.hidden = false;
    if (count) count.textContent = "";
    if (empty) empty.hidden = true;
  };

  let revision = 0;
  const apply = async (): Promise<void> => {
    const request = ++revision;
    const active = isActive();
    if (clear) clear.hidden = !active;
    if (!active) {
      for (const cell of headers) cell.setAttribute("aria-sort", "none");
      reset();
      return;
    }
    const { query, filters, folder } = currentFilters();
    if (count && !listing) count.textContent = "Searching files…";
    const rows = await loadListing();
    if (request !== revision) return;
    if (rows.length === 0 && listing === null) {
      // Couldn't load the index — degrade to filtering what's on screen and say so.
      let shown = 0;
      tbody.replaceChildren(...ssrRows);
      for (const row of ssrRows) {
        // The folder trail isn't duplicated into a data attribute (it runs ~200 bytes on a deep
        // production), so read it from its own cell rather than silently dropping the facet.
        const cell = showFolder ? (row.querySelector(".doccat-folder")?.textContent ?? "") : "";
        const inFolder =
          !folder ||
          cell === folder.replace(/\//g, " / ") ||
          cell.startsWith(`${folder.replace(/\//g, " / ")} / `);
        const visible = inFolder && matchesDoc(row.dataset, query, filters);
        row.hidden = !visible;
        if (visible) shown += 1;
      }
      sortRows();
      if (count) count.textContent = `${shown} of ${ssrRows.length} on this page`;
      if (empty) empty.hidden = shown !== 0;
      return;
    }

    const matches = rows.filter((row) => matchesCatalogRow(row, query, filters, folder));

    tbody.replaceChildren(...matches.map(renderRow));
    sortRows();
    // Filtering spans the whole listing, so the page's pager no longer describes what's shown.
    if (pager) pager.hidden = true;
    if (count) count.textContent = `${matches.length} of ${rows.length}`;
    if (empty) empty.hidden = matches.length !== 0;
  };

  function sortRows() {
    const header = headers.find((cell) => cell.getAttribute("aria-sort") !== "none");
    const key = header?.dataset.sort;
    if (!header || !key) return;
    const sign = header.getAttribute("aria-sort") === "ascending" ? 1 : -1;
    const numeric = header.hasAttribute("data-numeric");
    // Folder trails are long. Read the visible column once per row instead of duplicating it in HTML.
    const rows = Array.from(tbody.rows, (row) => ({
      row,
      data: key === "folder" ? { folder: row.cells[header.cellIndex].textContent ?? "" } : row.dataset,
    }));
    rows.sort((a, b) => sign * compareDocs(a.data, b.data, key, numeric));
    tbody.replaceChildren(...rows.map(({ row }) => row));
  }

  clear?.addEventListener("click", () => {
    if (search) search.value = "";
    for (const select of selects) select.value = "";
    void apply();
    search?.focus();
  });
  search?.addEventListener("input", () => void apply());
  for (const select of selects) select.addEventListener("change", () => void apply());
  for (const header of headers) {
    if (!header.dataset.sort) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = header.textContent;
    button.addEventListener("click", () => {
      const dir = header.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
      for (const cell of headers) cell.setAttribute("aria-sort", "none");
      header.setAttribute("aria-sort", dir);
      sortRows();
    });
    header.replaceChildren(button);
  }
  if (isActive()) void apply();
}
