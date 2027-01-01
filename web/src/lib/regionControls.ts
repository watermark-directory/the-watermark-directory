import { regionalSelection, setRegionContext } from "./networkFilters";
import { comparisonSlots, placeKeys, setPlaces } from "./comparePlaces";
import { regionalCoverage, type RegionPlace } from "./regionCoverage";

function count(n: number, singular: string, plural: string) {
  return `${n} ${n === 1 ? singular : plural}`;
}

for (const root of document.querySelectorAll<HTMLElement>("[data-regions]")) {
  const places: RegionPlace[] = JSON.parse(root.dataset.regions!);
  const names = new Map(places.map((place) => [place.slug, place.name]));
  const allowed = new Set(names.keys());
  const topic = root.querySelector<HTMLSelectElement>('[name="topic"]')!;
  const kind = root.querySelector<HTMLSelectElement>('[name="kind"]')!;
  const stage = root.querySelector<HTMLSelectElement>('[name="stage"]')!;
  const choices = [kind, stage].map((control) => ({
    control,
    options: new Map([...control.options].filter((o) => o.value).map((o) => [o.value, o.text])),
  }));
  const tools = root.querySelector<HTMLElement>(".tools")!;
  const boxes = root.querySelectorAll<HTMLInputElement>("input");
  const selected = root.querySelector<HTMLElement>("[data-chosen]")!;
  const open = root.querySelector<HTMLAnchorElement>("[data-open]")!;
  const allTopics = open.href;
  let chosen: string[] = [];

  function update() {
    const url = new URL(location.href);
    setPlaces(url.searchParams, chosen);
    for (const control of [kind, stage, topic]) {
      if (control.value) url.searchParams.set(control.name, control.value);
      else url.searchParams.delete(control.name);
    }
    history.pushState(null, "", url);
    render();
  }

  function render() {
    const params = new URLSearchParams(location.search);
    topic.value = params.get("topic") ?? "";
    if (topic.selectedIndex < 0) topic.selectedIndex = 0;
    for (const { control, options } of choices) {
      control.querySelector("[data-custom]")?.remove();
      const { value, label } = regionalSelection(params.get(control.name), options);
      if (value && !options.has(value)) {
        const option = new Option(label, value);
        option.dataset.custom = "";
        control.add(option);
      }
      control.value = value;
    }
    for (const column of root.querySelectorAll<HTMLElement>("[data-column]"))
      column.hidden = column.dataset.column !== topic.value;
    for (const gloss of root.querySelectorAll<HTMLElement>("[data-gloss]"))
      gloss.hidden = gloss.dataset.gloss !== topic.value;
    const summary = root.querySelector("summary");
    root.style.setProperty(
      "--cols",
      String(summary?.querySelectorAll("[data-column]:not([hidden])").length ?? 5),
    );
    chosen = comparisonSlots(params, allowed).filter(Boolean);
    let n = 0;
    let sites = 0;
    let facilities = 0;
    for (const section of root.querySelectorAll("section")) {
      let visible = false;
      for (const row of section.querySelectorAll("details")) {
        const meters = row.querySelectorAll("meter");
        const result = regionalCoverage(
          places.filter((p) => p.basin === row.dataset.basin),
          meters.length,
          kind.value,
          stage.value,
        );
        const total = result.matches.length;
        row.hidden = !total;
        if (!total) continue;
        visible = true;
        n++;
        sites += total;
        facilities += result.facilities;
        row.querySelector("small")!.textContent =
          `${count(total, "place", "places")} · ${count(result.facilities, "facility", "facilities")}`;
        meters.forEach((meter, i) => {
          meter.max = total;
          meter.value = result.counts[i];
          meter.previousElementSibling!.textContent = `${result.counts[i]} of ${total}`;
        });
        for (const place of row.querySelectorAll<HTMLElement>("[data-place]")) {
          place.hidden = !result.matches.some((p) => p.slug === place.dataset.place);
        }
        const link = row.querySelector<HTMLAnchorElement>("[data-map]")!;
        const url = new URL(link.href);
        for (const control of [kind, stage]) {
          if (control.value) url.searchParams.set(control.name, control.value);
          else url.searchParams.delete(control.name);
        }
        link.href = url.href;
      }
      section.hidden = !visible;
    }
    root.querySelector("output")!.textContent = sites
      ? [
          count(sites, "place", "places"),
          count(facilities, "facility", "facilities"),
          count(n, "watershed", "watersheds"),
        ].join(" · ")
      : "No matching places. Try another facility type or stage.";
    for (const box of boxes) {
      box.hidden = false;
      box.checked = chosen.includes(box.value);
      box.disabled = !box.checked && chosen.length >= placeKeys.length;
    }
    selected.replaceChildren(
      ...chosen.map((slug) => {
        const button = document.createElement("button");
        button.textContent = `${names.get(slug)} ×`;
        button.setAttribute("aria-label", `Remove ${names.get(slug)}`);
        button.onclick = () => {
          chosen = chosen.filter((s) => s !== slug);
          update();
          (
            selected.querySelector("button") ?? root.querySelector<HTMLButtonElement>("[data-reset]")!
          ).focus();
        };
        return button;
      }),
    );
    root.querySelector('[role="status"]')!.textContent = chosen.length
      ? `${chosen.length} of 4 selected across filters`
      : "Choose two to four places across watersheds to compare.";
    open.href = topic.selectedOptions[0]?.dataset.href ?? allTopics;
    open.hidden = chosen.length < 2;
    for (const link of [open, root.querySelector<HTMLAnchorElement>("[data-back]")!]) {
      const url = new URL(link.href);
      setPlaces(url.searchParams, chosen);
      setRegionContext(url.searchParams, params);
      link.href = url.href;
    }
  }
  for (const box of boxes)
    box.onchange = () => {
      chosen = box.checked ? [...chosen, box.value] : chosen.filter((s) => s !== box.value);
      update();
    };
  topic.onchange = kind.onchange = stage.onchange = update;
  root.querySelector<HTMLButtonElement>("[data-reset]")!.onclick = () => {
    topic.value = kind.value = stage.value = "";
    update();
  };
  function restore() {
    render();
    const basin = new URLSearchParams(location.search).get("basin");
    for (const row of root.querySelectorAll("details")) {
      if (row.dataset.basin === basin && !row.hidden) row.open = true;
    }
  }
  window.addEventListener("popstate", restore);
  restore();
  tools.hidden = false;
}
