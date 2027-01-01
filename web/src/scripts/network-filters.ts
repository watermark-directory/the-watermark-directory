import {
  type FilterAxis,
  filterUrl,
  facilityLink,
  setRegionContext,
  matchesFacility,
  matchesQuery,
  matchesSite,
  type NetworkFilters,
  readFilters,
  requiresFacility,
} from "~/lib/networkFilters";

type RecordLine = { location: string; kind: string; stage: string; description: string };
/** Bind the two forms to a single selection. Only user changes add history entries. */
export function bindNetworkFilters(
  form: HTMLFormElement,
  render: (
    filters: NetworkFilters,
    matches: Map<string, RecordLine[]>,
    geography: Map<string, string>,
  ) => void,
) {
  const root = form.closest<HTMLElement>(".nx")!;
  const directory = root.querySelector<HTMLFormElement>(".nx-controls")!;
  const rows = new Map([...root.querySelectorAll<HTMLElement>(".nx-row")].map((row) => [row.id, row]));
  const axes = new Map<string, FilterAxis>();
  const search = directory.querySelector<HTMLInputElement>('[name="q"]')!;
  axes.set("q", { values: [], initial: "", multiple: false });
  const quick = directory.querySelectorAll<HTMLSelectElement>("[data-quick]");
  const watershedList = root.querySelector<HTMLElement>(".nx-watersheds")!;
  const watersheds = watershedList.querySelectorAll<HTMLButtonElement>("[data-watershed]");
  const results = root.querySelector<HTMLElement>("#network-results")!;
  const table = root.querySelector<HTMLElement>(".nx-table")!;
  const projectList = root.querySelector<HTMLElement>(".nx-facility-list")!;
  const projects = projectList.querySelectorAll<HTMLAnchorElement>("[data-project]");
  const map = root.querySelector<HTMLElement>(".nx-map")!;
  const groups = [...root.querySelectorAll<HTMLElement>("[data-filter]")].map((group) => {
    const key = group.dataset.filter!;
    const inputs = [...group.querySelectorAll<HTMLInputElement>("input")];
    const multiple = inputs[0].type === "checkbox";
    const initial = inputs.find((input) => input.defaultChecked)?.value ?? "";
    const values = [...new Set([...(axes.get(key)?.values ?? []), ...inputs.map((i) => i.value)])];
    axes.set(key, { values, initial, multiple });
    return { key, inputs, group };
  });

  const regional = root.querySelector<HTMLAnchorElement>("[data-regions-link]")!;
  const note = root.querySelector<HTMLElement>("[data-region-note]")!;
  const picker = root.querySelector<HTMLSelectElement>("[data-location-picker]");
  const options = picker ? [...picker.options] : [];
  if (picker) {
    axes.set("location", { values: options.map((option) => option.value), initial: "", multiple: false });
    picker.addEventListener("change", () => apply({ ...current, location: picker.value }, true));
    const section = picker.closest("section")!;
    const locations = new Set(options.map((option) => option.value));
    for (const project of projects) {
      const id = project.dataset.project!;
      // Unmapped facilities retain the ordinary site link.
      if (!locations.has(id)) continue;
      project.dataset.anchor = section.id;
      project.addEventListener("click", (event) => {
        if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
        event.preventDefault();
        picker.value = id;
        picker.dispatchEvent(new Event("change", { bubbles: true }));
        picker.focus({ preventScroll: true });
        section.scrollIntoView({ block: "start" });
      });
    }
  }
  const summary = form.querySelector<HTMLAnchorElement>(".nmap-applied")!;
  const directoryOnly = groups.filter(
    ({ key, group }) =>
      directory.contains(group) && ["access", "tier", "state", "facility", "phase", "divide"].includes(key),
  );
  const output = directory.querySelector<HTMLOutputElement>("output")!;
  const advanced = directory.querySelector("summary")!;
  let current: NetworkFilters = {};
  function apply(filters: NetworkFilters, push: boolean | "replace" = false) {
    if (current.view !== filters.view || current.sort !== filters.sort || current.q !== filters.q)
      results.scrollTop = 0;
    const basinChanged = current.basin !== filters.basin || current.layout !== filters.layout;
    current = filters;
    if (push !== "replace") search.value = filters.q ?? "";
    for (const select of quick) {
      select.value = filters[select.dataset.quick!] ?? "";
      if (select.selectedIndex < 0) select.value = "_custom";
    }
    const byBasin = filters.view === "watersheds";
    const split = filters.layout !== "table";
    root.classList.toggle("nx-split", split);
    map.hidden = !split;
    const byProject = split && filters.view === "facilities";
    projectList.hidden = !byProject;
    table.hidden = byBasin || byProject;
    watershedList.hidden = !byBasin;
    for (const { key, inputs } of groups) {
      const value = filters[key];
      for (const input of inputs) {
        input.checked = !value ? input.defaultChecked : value.split(",").includes(input.value);
      }
    }
    const labels = directoryOnly.flatMap(({ inputs }) =>
      inputs.filter((i) => i.checked && i.value).map((i) => i.dataset.optionLabel),
    );
    summary.hidden = !labels.length;
    advanced.textContent = ["More filters and sorting", ...labels].join(" · ");
    summary.textContent = `Index filters · ${labels.join(" · ")}`;
    const facilities = filters.view === "facilities";
    const matches = new Map<string, RecordLine[]>();
    const totals = new Map<string, number>();
    let facilityCount = 0;
    for (const [slug, row] of rows) {
      const records: RecordLine[] = [];
      const placeMatch = matchesQuery(filters.q, row.dataset.place ?? "");
      for (const line of row.querySelectorAll<HTMLElement>("[data-kind]")) {
        const { kind, stage, status } = line.dataset;
        line.hidden =
          !matchesFacility(filters, kind!, stage!, status!) ||
          (!placeMatch && !matchesQuery(filters.q, line.dataset.description!));
        if (!line.hidden)
          records.push({
            location: line.dataset.location!,
            kind: kind!,
            stage: stage!,
            description: line.dataset.description!,
          });
      }
      row.hidden =
        !matchesSite(row.dataset, filters) || ((requiresFacility(filters) || !placeMatch) && !records.length);
      if (!row.hidden) {
        matches.set(slug, records);
        facilityCount += records.length;
        const basin = row.dataset.basin!;
        totals.set(basin, (totals.get(basin) ?? 0) + 1);
      }
    }
    for (const button of watersheds) {
      const count = totals.get(button.dataset.watershed!) ?? 0;
      button.hidden = !count;
      button.querySelector("span")!.textContent = count === 1 ? "1 place →" : `${count} places →`;
    }
    const ids = new Set([...matches.values()].flatMap((lines) => lines.map((line) => line.location)));
    if (picker) {
      if (!facilities || !ids.has(filters.location)) delete filters.location;
      const available = options.filter((option) => ids.has(option.value));
      picker.replaceChildren(...available);
      picker.value = filters.location ?? available[0]?.value ?? "";
      picker.closest("section")!.hidden = !facilities || !available.length;
      form.querySelector<HTMLElement>(".nmap-inspect")!.hidden = !facilities || !available.length;
      for (const card of root.querySelectorAll<HTMLElement>("[data-location-card]")) {
        card.hidden = card.dataset.locationCard !== picker.value;
      }
      for (const land of root.querySelectorAll<SVGElement>("[data-land]")) {
        land.classList.toggle("is-matched", ids.has(land.dataset.land!));
      }
    }
    const regionalUrl = new URL(regional.href);
    setRegionContext(regionalUrl.searchParams, new URLSearchParams(filters));
    regional.href = regionalUrl.href;
    note.hidden = !Object.keys(filters).some((key) => !["layout", "view", "sort", "location"].includes(key));
    const page = new URL(location.href);
    const geography = new Map<string, string>();
    for (const project of projects) {
      if (byProject && project.dataset.anchor && ids.has(project.dataset.project!)) {
        project.href = facilityLink(page, axes, filters, project.dataset.project!, project.dataset.anchor);
        geography.set(project.dataset.project!, project.href);
      }
      project.hidden = !ids.has(project.dataset.project!);
      if (project.dataset.project === picker?.value) project.setAttribute("aria-current", "true");
      else project.removeAttribute("aria-current");
    }
    const counts = [
      `${matches.size} ${matches.size === 1 ? "place" : "places"}`,
      `${facilityCount} ${facilityCount === 1 ? "facility" : "facilities"}`,
      `${totals.size} ${totals.size === 1 ? "watershed" : "watersheds"}`,
    ];
    output.textContent = matches.size
      ? counts.map((count) => count.replace(" ", "\u00a0")).join(" · ")
      : "No matches. Reset the filters to see all places.";
    render(filters, matches, geography);
    if (basinChanged) form.dispatchEvent(new Event("network-basin"));
    if (push) {
      const url = filterUrl(new URL(location.href), axes, filters);
      if (url.href !== location.href) {
        if (push === "replace") history.replaceState(null, "", url);
        else history.pushState(null, "", url);
      }
    }
  }

  directory.addEventListener("submit", (event) => event.preventDefault());
  search.addEventListener("input", () => {
    const params = new URLSearchParams(current);
    params.set("q", search.value);
    apply(readFilters(params, axes), "replace");
  });
  for (const select of quick) {
    select.addEventListener("change", () => {
      const params = new URLSearchParams(current);
      const key = select.dataset.quick!;
      params.set(key, select.value);
      apply(readFilters(params, axes), true);
    });
  }
  for (const button of watersheds) {
    button.addEventListener("click", () => {
      const params = new URLSearchParams(current);
      params.delete("view");
      params.set("basin", button.dataset.watershed!);
      apply(readFilters(params, axes), true);
      results.focus({ preventScroll: true });
    });
  }
  for (const { key, group, inputs } of groups) {
    group.addEventListener("change", () => {
      const axis = axes.get(key)!;
      const checked = inputs.filter((i) => i.checked).map((i) => i.value);
      const params = new URLSearchParams(current);
      params.set(key, checked.join(",") || (axis.multiple ? "none" : ""));
      apply(readFilters(params, axes), true);
    });
  }
  for (const controls of [form, directory]) {
    controls.addEventListener("reset", (event) => {
      event.preventDefault();
      if (!current.basin) form.dispatchEvent(new Event("network-basin"));
      apply({}, true);
    });
  }
  const restore = () => apply(readFilters(new URLSearchParams(location.search), axes));
  window.addEventListener("popstate", restore);
  restore();
  root.classList.add("nx-enhanced");
  for (const el of root.querySelectorAll<HTMLElement>("[data-sync]")) el.hidden = false;
  for (const button of root.querySelectorAll<HTMLButtonElement>("[data-copy-filters]")) {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(location.href);
        button.textContent = "Link copied";
        window.setTimeout(() => {
          button.textContent = "Copy link";
        }, 2000);
      } catch {
        window.prompt("Copy the link to this view", location.href);
      }
    });
  }
}
