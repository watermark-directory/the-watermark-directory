// Preserve existing two-place links, including a second-place-only selection.
export const placeKeys = ["left", "right", "third", "fourth"] as const;

export function comparisonSlots(params: URLSearchParams, allowed: ReadonlySet<string>) {
  const seen = new Set<string>();
  return placeKeys.map((key) => {
    const slug = params.get(key);
    if (!slug || !allowed.has(slug) || seen.has(slug)) return "";
    seen.add(slug);
    return slug;
  });
}

export function setPlaces(params: URLSearchParams, places: string[]) {
  placeKeys.forEach((key, i) => {
    if (places[i]) params.set(key, places[i]);
    else params.delete(key);
  });
}
