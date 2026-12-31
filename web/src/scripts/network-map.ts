/**
 * The network locator map's enhancer — progressive, plain DOM, no framework.
 *
 * `NetworkMap.astro` is a complete map without this: every marker and cluster square is a link.
 * Progressive enhancements include a live count for combined filters and:
 *
 * - basin previews and selection through the existing filter radios;
 * - a **site card** on hover / focus (place, basin, phase, "open to read" only when it is);
 * - **touch**: a first tap on a marker shows its card, a second tap on the same marker follows it;
 * - **cluster zoom**: a click on a numbered square tweens the viewBox to its members and reveals
 *   them; Esc or "Whole network" goes back. Glyphs are counter-scaled through `--nmap-k` so they
 *   keep their size while the hit targets (outside the glyph group) grow with the zoom.
 *
 * The card is `aria-hidden`: every mark's accessible name already carries what it shows, so a
 * screen reader would only hear it twice. The native `<title>` tooltips are removed for the same
 * reason in the visual channel — two tooltips over one marker name neither well.
 */

const MARK = ".nmap-marker, .nmap-cluster";
const TWEEN_MS = 250;
const reduced = (): boolean => matchMedia("(prefers-reduced-motion: reduce)").matches;

type Box = [number, number, number, number];

function el(cls: string, text: string): HTMLDivElement {
  const d = document.createElement("div");
  d.className = cls;
  d.textContent = text;
  return d;
}

function enhance(fig: HTMLElement): void {
  const canvas = fig.querySelector<HTMLElement>(".nmap-canvas");
  const svg = canvas?.querySelector<SVGSVGElement>("svg");
  if (!canvas || !svg || fig.dataset.enhanced) return;
  fig.dataset.enhanced = "";

  const form = fig.querySelector<HTMLFormElement>(".nmap-filters");
  const basins = svg.querySelectorAll<SVGUseElement>(".nmap-basin-target");
  const basinInput = (target: SVGUseElement) =>
    form?.querySelector<HTMLInputElement>(`#${CSS.escape(target.dataset.filterId!)}`);
  const result = form?.querySelector<HTMLOutputElement>(".nmap-result");
  const previews = new Map<SVGElement, string[]>();
  if (form && result) {
    const view = form.querySelector<HTMLElement>(".nmap-view")!;
    const markers = [...svg.querySelectorAll<SVGElement>(".nmap-marker")].map((mark) => ({
      mark,
      label: mark.getAttribute("aria-label") ?? "",
      empty: mark.querySelector<SVGElement>(".nmap-empty")!,
      groups: [...mark.querySelectorAll<SVGElement>("[data-records]")].map((element) => ({
        element,
        kind: element.dataset.kind!,
        stage: element.dataset.stage!,
        records: JSON.parse(element.dataset.records!) as string[],
      })),
    }));
    const axes = [...form.querySelectorAll<HTMLFieldSetElement>("[data-axis]")];
    const selected = (layer: string) =>
      new Set(
        [...form.querySelectorAll<HTMLInputElement>(`[data-layer="${layer}"] input:checked`)].map(
          (input) => input.value,
        ),
      );
    const countMatches = (): void => {
      for (const basin of basins) {
        basin.setAttribute("aria-pressed", String(!!basinInput(basin)?.checked));
      }
      const facilities = !!view.querySelector('[value="Facilities"]:checked');
      fig.classList.toggle("is-facilities", facilities);
      const filters = axes
        .map((axis) => ({
          key: axis.dataset.axis!,
          value: axis.querySelector<HTMLInputElement>("input:checked")?.value,
        }))
        .filter(({ key }) => !facilities || key !== "phase");
      const kinds = selected("kind");
      const stages = selected("stage");
      let sites = 0;
      let rows = 0;
      previews.clear();
      for (const { mark, label, empty, groups } of markers) {
        const inArea = filters.every(({ key, value }) => !value || mark.dataset[key] === value);
        if (!facilities) {
          mark.setAttribute("aria-label", label);
          if (inArea) sites++;
          continue;
        }
        const matches = groups.filter((g) => kinds.has(g.kind) && stages.has(g.stage));
        const records = matches.flatMap((g) => g.records);
        if (inArea && records.length) {
          sites++;
          rows += records.length;
        }
        for (const g of groups) {
          const index = matches.indexOf(g);
          g.element.style.display = index < 0 ? "none" : "";
          g.element.setAttribute("transform", `translate(${(index - (matches.length - 1) / 2) * 16} 0)`);
        }
        empty.style.display = records.length ? "none" : "";
        mark.classList.toggle("is-muted", !records.length && groups.length > 0);
        const lines = records.length
          ? records
          : [groups.length ? "No matching facilities" : mark.dataset.disclosure!];
        previews.set(mark, lines);
        mark.setAttribute(
          "aria-label",
          [
            mark.dataset.cardTitle,
            mark.dataset.basinLabel,
            ...lines,
            mark.dataset.open !== undefined ? "Open to read" : "",
          ]
            .filter(Boolean)
            .join(", "),
        );
      }
      result.textContent = facilities
        ? `${rows} ${rows === 1 ? "facility" : "facilities"} across ${sites} ${sites === 1 ? "site" : "sites"}`
        : sites
          ? `${sites} of ${markers.length} sites highlighted`
          : "No matching sites";
    };
    form.addEventListener("change", countMatches);
    form.addEventListener("reset", () =>
      requestAnimationFrame(() => {
        hide();
        countMatches();
      }),
    );
    countMatches();
    result.hidden = false;
    view.hidden = false;
  }

  const vb = svg.viewBox.baseVal;
  const home: Box = [vb.x, vb.y, vb.width, vb.height];
  let view: Box = [...home];

  const card = document.createElement("div");
  card.className = "nmap-card";
  card.hidden = true;
  card.setAttribute("aria-hidden", "true");
  const zoomOut = document.createElement("button");
  zoomOut.type = "button";
  zoomOut.className = "nmap-zoomout";
  zoomOut.textContent = "← Whole network";
  zoomOut.hidden = true;
  canvas.append(card, zoomOut);

  for (const t of svg.querySelectorAll(`:is(${MARK}) > title, .nmap-basins title`)) t.remove();

  let shown: SVGElement | null = null;
  let expanded: SVGElement | null = null;
  let pointer = "mouse";
  let tapped: SVGElement | null = null;

  function show(a: SVGElement): void {
    hide();
    const d = a.dataset;
    card.replaceChildren(
      el("nmap-card-place", d.cardTitle ?? ""),
      el("nmap-card-meta", d.basinLabel ?? ""),
      ...(previews.get(a) ?? [d.phaseLabel ?? ""]).map((line) => el("nmap-card-meta", line)),
    );
    if (d.open !== undefined) card.append(el("nmap-card-go", "Open to read →"));
    card.hidden = false;
    shown = a;
    placeAt(a);
  }

  /** Put the card beside a mark, or at the middle of a basin, which has no single point. */
  function placeAt(a: SVGElement): void {
    const glyph =
      a.querySelector<SVGGraphicsElement>(previews.has(a) ? ".nmap-layer" : ".nmap-dot, .nmap-cluster-sq") ??
      a;
    const r = glyph.getBoundingClientRect();
    const middle = r.top + r.height / 2;
    if (a.classList.contains("nmap-basin-target")) positionCard(r.left + r.width / 2, middle, middle + 10);
    else positionCard(r.left + r.width / 2, r.top, r.bottom);
  }

  /**
   * Focusing a mark outside a zoomed view scrolls it in, and that scroll arrives just after its
   * card opened. So a card opened by keyboard follows its mark, and steps aside only while the
   * mark is out of view. A card under a pointer still closes: the mark has moved away from it.
   */
  function followScroll(): void {
    if (!shown?.matches(":focus-visible")) {
      hide();
      return;
    }
    const r = shown.getBoundingClientRect();
    const v = canvas!.parentElement!.getBoundingClientRect();
    card.hidden = r.right <= v.left || r.left >= v.right || r.bottom <= v.top || r.top >= v.bottom;
    if (!card.hidden) placeAt(shown);
  }

  function positionCard(x: number, y: number, bottom: number): void {
    const c = canvas!.getBoundingClientRect();
    const viewport = canvas!.parentElement!.getBoundingClientRect();
    const leftEdge = viewport.left - c.left;
    const topEdge = viewport.top - c.top;
    const cx = x - c.left;
    let left = cx + 10;
    let top = y - c.top - card.offsetHeight - 6;
    if (left + card.offsetWidth > leftEdge + viewport.width) left = cx - card.offsetWidth - 10;
    if (top < topEdge) top = bottom - c.top + 6;
    card.style.left = `${Math.max(leftEdge, Math.min(left, leftEdge + viewport.width - card.offsetWidth))}px`;
    card.style.top = `${Math.max(topEdge, Math.min(top, topEdge + viewport.height - card.offsetHeight))}px`;
  }

  function hide(): void {
    shown?.classList.remove("is-preview");
    card.classList.remove("is-basin");
    card.hidden = true;
    shown = null;
    tapped = null;
  }

  for (const basin of basins) {
    const preview = (x: number, y: number) => {
      if (shown !== basin) {
        hide();
        shown = basin;
        basin.classList.add("is-preview");
        card.classList.add("is-basin");
        card.textContent = basin.getAttribute("aria-label");
        card.hidden = false;
      }
      positionCard(x, y, y + 10);
    };
    const select = () => {
      hide();
      const input = basinInput(basin);
      // Refit a previously selected basin after a manual pan or zoom.
      if (input?.checked) input.dispatchEvent(new Event("change", { bubbles: true }));
      else input?.click();
    };

    basin.addEventListener("pointermove", (event) => {
      if (event.pointerType !== "touch" && !event.buttons) preview(event.clientX, event.clientY);
    });
    basin.addEventListener("pointerleave", () => {
      if (shown === basin) hide();
    });
    basin.addEventListener("focus", () => {
      if (!basin.matches(":focus-visible")) return;
      const r = basin.getBoundingClientRect();
      preview(r.left + r.width / 2, r.top + r.height / 2);
    });
    basin.addEventListener("click", select);
    basin.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        if (!event.repeat) select();
      }
    });
  }

  function setView(v: Box): void {
    view = v;
    svg!.setAttribute("viewBox", v.join(" "));
    svg!.style.setProperty("--nmap-k", String(v[2] / home[2]));
  }

  function tween(to: Box): void {
    if (reduced()) {
      setView(to);
      return;
    }
    const from = view;
    const t0 = performance.now();
    const step = (now: number): void => {
      const t = Math.min(1, (now - t0) / TWEEN_MS);
      const e = 1 - (1 - t) ** 3; // ease-out cubic
      setView(from.map((f, i) => f + (to[i] - f) * e) as Box);
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function members(id: string): NodeListOf<SVGElement> {
    return svg!.querySelectorAll<SVGElement>(`.nmap-marker[data-cluster="${id}"]`);
  }

  function collapse(): void {
    if (!expanded) return;
    expanded.classList.remove("is-expanded");
    for (const m of members(expanded.dataset.cluster ?? "")) m.classList.remove("is-expanded");
  }

  function zoomInto(c: SVGElement): void {
    const [x0, y0, x1, y1] = (c.dataset.bbox ?? "").split(" ").map(Number);
    const aspect = home[2] / home[3];
    // Pad the members' extent, keep the map's aspect, and never zoom past 3× — far enough to
    // separate the members, near enough to keep a neighbouring town or river in frame.
    let w = Math.max(x1 - x0 + 60, home[2] / 3);
    let h = Math.max(y1 - y0 + 60, home[3] / 3);
    if (w / h < aspect) w = h * aspect;
    else h = w / aspect;
    const x = Math.min(Math.max((x0 + x1) / 2 - w / 2, home[0]), home[0] + home[2] - w);
    const y = Math.min(Math.max((y0 + y1) / 2 - h / 2, home[1]), home[1] + home[3] - h);

    hide();
    collapse();
    expanded = c;
    c.classList.add("is-expanded");
    const ms = members(c.dataset.cluster ?? "");
    for (const m of ms) m.classList.add("is-expanded");
    zoomOut.hidden = false;
    tween([x, y, w, h]);
    ms[0]?.focus({ preventScroll: true });
    // Focus moved for keyboard users; a card for a site nobody pointed at would only be noise.
    hide();
  }

  function reset(): void {
    if (!expanded) return;
    const was = expanded;
    hide();
    collapse();
    expanded = null;
    zoomOut.hidden = true;
    tween(home);
    was.focus({ preventScroll: true });
  }

  const markOf = (t: EventTarget | null): SVGElement | null =>
    t instanceof Element ? t.closest<SVGElement>(MARK) : null;

  svg.addEventListener("pointerover", (e) => {
    pointer = e.pointerType;
    const a = markOf(e.target);
    if (a && pointer !== "touch" && a !== shown) show(a);
  });
  svg.addEventListener("pointerout", (e) => {
    if (pointer === "touch") return;
    const a = markOf(e.target);
    if (a && !a.contains(e.relatedTarget as Node | null)) hide();
  });
  svg.addEventListener("pointerdown", (e) => {
    pointer = e.pointerType;
    if (shown?.classList.contains("is-preview")) hide();
  });
  svg.addEventListener("focusin", (e) => {
    const a = markOf(e.target);
    if (a?.matches(":focus-visible")) show(a);
  });
  svg.addEventListener("focusout", hide);

  svg.addEventListener("click", (e) => {
    const a = markOf(e.target);
    if (!a) return hide();
    // A modified click keeps its native meaning (new tab, new window) on every mark.
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
    if (a.classList.contains("nmap-cluster")) {
      e.preventDefault();
      zoomInto(a);
    } else if (e.detail !== 0 && pointer === "touch" && tapped !== a) {
      // First tap previews; the second tap on the same marker follows the link.
      e.preventDefault();
      show(a);
      tapped = a;
    }
  });

  fig.addEventListener("change", hide);
  canvas.parentElement?.addEventListener("scroll", followScroll);
  zoomOut.addEventListener("click", reset);
  fig.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (expanded) reset();
    else hide();
  });
}

for (const fig of document.querySelectorAll<HTMLElement>("figure.nmap")) enhance(fig);
