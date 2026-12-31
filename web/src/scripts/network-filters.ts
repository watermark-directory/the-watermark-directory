import {
  type FilterAxis,
  filterUrl,
  matchesFacility,
  matchesSite,
  type NetworkFilters,
  readFilters,
} from "~/lib/networkFilters";

type RecordLine = { location: string; kind: string; stage: string; description: string };
/** Bind the two forms to a single selection. Only user changes add history entries. */
export function bindNetworkFilters(
  form: HTMLFormElement,
  render: (filters: NetworkFilters, matches: Map<string, RecordLine[]>) => void,
) {
  const root = form.closest<HTMLElement>(".nx")!;
  const directory = root.querySelector<HTMLFormElement>(".nx-controls")!;
  const rows = new Map([...root.querySelectorAll<HTMLElement>(".nx-row")].map((row) => [row.id, row]));
  const axes = new Map<string, FilterAxis>();
  const groups = [...root.querySelectorAll<HTMLElement>("[data-filter]")].map((group) => {
    const key = group.dataset.filter!;
    const inputs = [...group.querySelectorAll<HTMLInputElement>("input")];
    const multiple = inputs[0].type === "checkbox";
    const initial = inputs.find((input) => input.defaultChecked)?.value ?? "";
    const values = [...new Set([...(axes.get(key)?.values ?? []), ...inputs.map((i) => i.value)])];
    axes.set(key, { values, initial, multiple });
    return { key, inputs, group };
  });

  const picker = root.querySelector<HTMLSelectElement>("[data-location-picker]");
  const options = picker ? [...picker.options] : [];
  if (picker) {
    axes.set("location", { values: options.map((option) => option.value), initial: "", multiple: false });
    picker.addEventListener("change", () => apply({ ...current, location: picker.value }, true));
  }
  const summary = form.querySelector<HTMLAnchorElement>(".nmap-applied")!;
  const directoryOnly = groups.filter(({ key }) => ["access", "tier", "state", "facility"].includes(key));
  const output = directory.querySelector<HTMLOutputElement>("output")!;
  let current: NetworkFilters = {};
  function apply(filters: NetworkFilters, push = false) {
    const basinChanged = current.basin !== filters.basin;
    current = filters;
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
    summary.textContent = `Index filters · ${labels.join(" · ")}`;
    const facilities = filters.view === "facilities";
    root.classList.toggle("nx-facilities", facilities);
    const matches = new Map<string, RecordLine[]>();
    for (const [slug, row] of rows) {
      const records: RecordLine[] = [];
      for (const line of row.querySelectorAll<HTMLElement>("[data-kind]")) {
        const { kind, stage, status } = line.dataset;
        line.hidden = !matchesFacility(filters, kind!, stage!, status!);
        if (!line.hidden)
          records.push({
            location: line.dataset.location!,
            kind: kind!,
            stage: stage!,
            description: line.dataset.description!,
          });
      }
      row.hidden = !matchesSite(row.dataset, filters) || (facilities && !records.length);
      if (!row.hidden) matches.set(slug, records);
    }
    if (picker) {
      const ids = new Set([...matches.values()].flatMap((lines) => lines.map((line) => line.location)));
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
    output.textContent = matches.size
      ? `${matches.size} of ${rows.size} sites shown`
      : "No matching sites. Clear filters to see all sites.";
    render(filters, matches);
    if (basinChanged) form.dispatchEvent(new Event("network-basin"));
    if (push) {
      const url = filterUrl(new URL(location.href), axes, filters);
      if (url.href !== location.href) history.pushState(null, "", url);
    }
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
