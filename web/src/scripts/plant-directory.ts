import { comparePlants, matchesReport } from "../lib/plantComparison";

const root = document.querySelector<HTMLElement>("[data-directory]")!;
const form = root.querySelector("form")!;
const year = form.querySelector<HTMLSelectElement>("[name=year]")!;
const query = form.querySelector<HTMLInputElement>("[name=q]")!;
const filter = form.querySelector<HTMLSelectElement>("[name=filter]")!;
const sort = form.querySelector<HTMLSelectElement>("[name=sort]")!;
const actions = root.querySelector<HTMLElement>(".actions")!;
const compare = actions.querySelector<HTMLButtonElement>("[data-compare]")!;
const count = root.querySelector<HTMLElement>("[role=status]")!;
const empty = root.querySelector<HTMLElement>("[data-empty]")!;
const url = new URL(location.href);

for (const select of [year, filter, sort]) {
  const value = url.searchParams.get(select.name);
  if (value && [...select.options].some((option) => option.value === value)) select.value = value;
}
query.value = url.searchParams.get("q") ?? "";

const tables = [...root.querySelectorAll<HTMLElement>("[data-year]")].map((section) => {
  const body = section.querySelector("tbody")!;
  const rows = [...body.rows].map((row) => {
    const data = row.dataset;
    const box = row.querySelector("input")!;
    return {
      row,
      box,
      place: data.place!,
      search: data.search!.toLowerCase(),
      flags: data.flags ? Number(data.flags) : null,
      months: data.months ? Number(data.months) : null,
      flow: data.flow ? Number(data.flow) : null,
      status: data.status === "yes",
    };
  });
  return { section, body, rows };
});
const known = new Set(tables[0].rows.map(({ box }) => box.value));
const selected = new Set((url.searchParams.get("plants") ?? "").split(",").filter((id) => known.has(id)));
let comparing = selected.size > 0;

function render() {
  const term = query.value.trim().toLowerCase();
  let visible = 0;
  for (const { section, body, rows } of tables) {
    section.hidden = section.dataset.year !== year.value;
    if (section.hidden) continue;
    for (const item of [...rows].sort((a, b) => comparePlants(a, b, sort.value))) {
      const { row, box } = item;
      box.hidden = false;
      box.checked = selected.has(box.value);
      row.hidden = comparing
        ? !box.checked
        : !item.search.includes(term) || !matchesReport(item, filter.value);
      if (!row.hidden) visible++;
      if (body.dataset.sort !== sort.value) body.append(row);
    }
    body.dataset.sort = sort.value;
  }
  count.textContent = `${visible} of ${known.size} plants shown`;
  empty.hidden = visible > 0;
  compare.disabled = !selected.size;
  compare.textContent = comparing ? "Show all plants" : `Compare selected (${selected.size})`;
  for (const field of [query, filter, sort, year]) {
    if (field.value && field.value !== field.getAttribute("data-default"))
      url.searchParams.set(field.name, field.value);
    else url.searchParams.delete(field.name);
  }
  if (comparing) url.searchParams.set("plants", [...selected].join(","));
  else url.searchParams.delete("plants");
  history.replaceState(null, "", url);
}

form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("input", (event) => {
  if (event.target === query || event.target === filter) comparing = false;
  render();
});
root.addEventListener("change", (event) => {
  const box = event.target;
  if (!(box instanceof HTMLInputElement) || box.type !== "checkbox") return;
  if (box.checked) selected.add(box.value);
  else selected.delete(box.value);
  if (!selected.size) comparing = false;
  render();
});
compare.addEventListener("click", () => {
  comparing = !comparing;
  query.value = "";
  filter.value = "";
  render();
  form.scrollIntoView({ block: "start" });
});
form.addEventListener("reset", () => {
  selected.clear();
  comparing = false;
  // A microtask can run before the browser restores the default form values.
  setTimeout(render, 0);
  form.scrollIntoView({ block: "start" });
});
actions.hidden = false;
form.hidden = false;
render();
