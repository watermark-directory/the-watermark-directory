function enableFilter(panel: HTMLElement, input: HTMLInputElement) {
  const scroll = panel.querySelector<HTMLElement>(".switcher-scroll");
  if (!scroll) throw new Error("Missing site groups");
  input.addEventListener("input", () => {
    const query = input.value.toLowerCase().trim();
    // A region introduces all groups up to the next region. Reveal it on the first match.
    let region: HTMLElement | undefined;
    for (const item of scroll.querySelectorAll<HTMLElement>(".switcher-region, .switcher-group")) {
      if (item.classList.contains("switcher-region")) {
        region = item;
        region.hidden = true;
        continue;
      }
      item.hidden = true;
      for (const row of item.querySelectorAll<HTMLElement>(".switcher-row")) {
        row.hidden = !(row.dataset.place ?? "").toLowerCase().includes(query);
        if (!row.hidden) item.hidden = false;
      }
      if (!item.hidden && region) region.hidden = false;
    }
  });
}

export function initSiteSwitcher() {
  const details = document.querySelector<HTMLDetailsElement>("details.site-switcher");
  const fallback = details?.querySelector<HTMLElement>(".switcher-fallback");
  const src = details?.dataset.switcherSrc;
  if (!details || !fallback || !src) return;

  let loading = false;
  const load = async () => {
    if (!details.open || loading) return;
    loading = true;
    try {
      const response = await fetch(src, { mode: "same-origin" });
      if (!response.ok) throw new Error(`Site switcher returned ${response.status}`);
      // The build renders this fragment with Astro. Apply page state only after fetching.
      const template = document.createElement("template");
      template.innerHTML = (await response.json()).html;
      const panel = template.content.querySelector<HTMLElement>(".switcher-menu");
      const input = panel?.querySelector<HTMLInputElement>("#switcher-filter");
      if (!panel || !input || !panel.querySelector(".switcher-row")) throw new Error("Invalid site switcher");
      for (const row of panel.querySelectorAll<HTMLElement>(".switcher-row")) {
        if (row.dataset.site && row.dataset.site === details.dataset.currentSite) {
          row.classList.add("is-active");
          row.setAttribute("aria-current", "page");
        }
      }
      enableFilter(panel, input);
      const restore = details.open && fallback.contains(document.activeElement);
      fallback.replaceWith(panel);
      if (restore) input.focus();
      details.removeEventListener("toggle", load);
    } catch {
      // Leave the ordinary network link in place. Reopening retries a failed request.
      loading = false;
    }
  };
  details.addEventListener("toggle", load);
  // The native disclosure may already be open when this module arrives.
  void load();
}
