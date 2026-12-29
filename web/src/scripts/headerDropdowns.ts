// Astro runs the shared header module once per document. Native disclosures and
// their links still work without this enhancement (#1319, #2574).
export function initHeaderDropdowns() {
  const dropdowns = document.querySelectorAll<HTMLDetailsElement>("details.site-switcher, details.nav-dd");
  if (!dropdowns.length) return;

  // Section disclosures control an adjacent panel shared with the mobile sheet.
  const region = (menu: HTMLDetailsElement) => menu.closest<HTMLElement>(".nav-fold") ?? menu;

  function closeOutside(target: EventTarget | null) {
    for (const menu of dropdowns) {
      if (menu.open && target instanceof Node && !region(menu).contains(target)) menu.open = false;
    }
  }

  for (const menu of dropdowns) {
    menu.addEventListener("toggle", () => {
      if (menu.open) closeOutside(menu);
    });
    region(menu).addEventListener("focusout", ({ relatedTarget }) => {
      // Clicking a non-focusable label or legend can produce a null target.
      // Only close when focus actually moves outside this disclosure.
      if (menu.open && relatedTarget instanceof Node && !region(menu).contains(relatedTarget))
        menu.open = false;
    });
  }

  document.addEventListener("click", (event) => closeOutside(event.target));
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    for (const menu of dropdowns) {
      if (!menu.open) continue;
      menu.open = false;
      menu.querySelector("summary")?.focus();
    }
  });
}
