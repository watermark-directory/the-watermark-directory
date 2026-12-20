/**
 * The network locator map's enhancer — progressive, plain DOM, no framework.
 *
 * `NetworkMap.astro` is a complete map without this: every marker and cluster square is a link.
 * This adds three things where it runs:
 *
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

  for (const t of svg.querySelectorAll(`:is(${MARK}) > title`)) t.remove();

  let shown: SVGElement | null = null;
  let expanded: SVGElement | null = null;
  let pointer = "mouse";

  function show(a: SVGElement): void {
    const d = a.dataset;
    card.replaceChildren(
      el("nmap-card-place", d.cardTitle ?? ""),
      el("nmap-card-meta", d.basinLabel ?? ""),
      el("nmap-card-meta", d.phaseLabel ?? ""),
    );
    if (d.open !== undefined) card.append(el("nmap-card-go", "Open to read →"));
    card.hidden = false;
    shown = a;

    const glyph = a.querySelector<SVGGraphicsElement>(".nmap-dot, .nmap-cluster-sq") ?? a;
    const r = glyph.getBoundingClientRect();
    const c = canvas!.getBoundingClientRect();
    const cx = r.left - c.left + r.width / 2;
    let left = cx + 10;
    let top = r.top - c.top - card.offsetHeight - 6;
    if (left + card.offsetWidth > c.width) left = cx - card.offsetWidth - 10;
    if (top < 0) top = r.bottom - c.top + 6;
    card.style.left = `${Math.max(0, left)}px`;
    card.style.top = `${Math.max(0, top)}px`;
  }

  function hide(): void {
    card.hidden = true;
    shown = null;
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
  });
  svg.addEventListener("focusin", (e) => {
    const a = markOf(e.target);
    if (a) show(a);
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
    } else if (pointer === "touch" && shown !== a) {
      // First tap previews; the second tap on the same marker follows the link.
      e.preventDefault();
      show(a);
    }
  });

  zoomOut.addEventListener("click", reset);
  fig.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (expanded) reset();
    else hide();
  });
}

for (const fig of document.querySelectorAll<HTMLElement>("figure.nmap")) enhance(fig);
