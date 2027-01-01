import { comparePlants, matchesReport } from "../lib/plantComparison";

const root = document.querySelector<HTMLElement>("[data-directory]")!;
const form = root.querySelector("form")!;
const periods = [...form.querySelectorAll<HTMLInputElement>("[name=year]")];
const defaultYear = periods.find((period) => period.defaultChecked)!.value;
const query = form.querySelector<HTMLInputElement>("[name=q]")!;
const filter = form.querySelector<HTMLSelectElement>("[name=filter]")!;
const sort = form.querySelector<HTMLSelectElement>("[name=sort]")!;
const actions = root.querySelector<HTMLElement>(".actions")!;
const compare = actions.querySelector<HTMLButtonElement>("[data-compare]")!;
const count = root.querySelector<HTMLElement>("[role=status]")!;
const empty = root.querySelector<HTMLElement>("[data-empty]")!;
const url = new URL(location.href);

const requested = periods.find((period) => period.value === url.searchParams.get("year"));
if (requested) requested.checked = true;
for (const select of [filter, sort]) {
  const value = url.searchParams.get(select.name);
  if (value && [...select.options].some((option) => option.value === value)) select.value = value;
}
query.value = url.searchParams.get("q") ?? "";

const body = root.querySelector("tbody")!;
const cells = root.querySelectorAll<HTMLElement>("[data-period]");
const rows = [...body.rows].map((row) => {
  const box = row.querySelector("input")!;
  const readings = new Map(
    [...row.querySelectorAll<HTMLElement>("[data-status]")].map(
      ({ dataset: data }) =>
        [
          data.period!,
          {
            flags: data.flags ? Number(data.flags) : null,
            months: data.months ? Number(data.months) : null,
            flow: data.flow ? Number(data.flow) : null,
            status: data.status === "yes",
          },
        ] as const,
    ),
  );
  return { row, box, place: row.dataset.place!, search: row.dataset.search!.toLowerCase(), readings };
});
const known = new Set(rows.map(({ box }) => box.value));
const selected = new Set((url.searchParams.get("plants") ?? "").split(",").filter((id) => known.has(id)));
let comparing = selected.size > 0;

function render() {
  const term = query.value.trim().toLowerCase();
  let visible = 0;
  const year = periods.find((period) => period.checked)!.value;
  // The comparison keeps both columns visible and applies numeric controls to the latest year.
  const basis = year === "yoy" ? defaultYear : year;
  if (root.dataset.view !== year) {
    root.dataset.view = year;
    for (const cell of cells) cell.hidden = year !== "yoy" && cell.dataset.period !== year;
  }
  const order = `${basis}:${sort.value}`;
  const active = rows.map((item) => ({ ...item, ...item.readings.get(basis)! }));
  for (const item of active.sort((a, b) => comparePlants(a, b, sort.value))) {
    const { row, box } = item;
    box.hidden = false;
    box.checked = selected.has(box.value);
    row.hidden = comparing ? !box.checked : !item.search.includes(term) || !matchesReport(item, filter.value);
    if (!row.hidden) visible++;
    if (body.dataset.sort !== order) body.append(row);
  }
  body.dataset.sort = order;
  count.textContent = `${visible} of ${known.size} plants shown`;
  empty.hidden = visible > 0;
  compare.disabled = !selected.size;
  compare.textContent = comparing ? "Show all plants" : `Compare selected (${selected.size})`;
  if (year === defaultYear) url.searchParams.delete("year");
  else url.searchParams.set("year", year);
  for (const field of [query, filter, sort]) {
    if (field.value) url.searchParams.set(field.name, field.value);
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
