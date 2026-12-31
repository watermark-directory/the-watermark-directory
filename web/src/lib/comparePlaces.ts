export function comparisonPair(params: URLSearchParams, allowed: ReadonlySet<string>) {
  const [left, right] = ["left", "right"].map((key) => {
    const slug = params.get(key);
    return slug && allowed.has(slug) ? slug : "";
  });
  return [left, right === left ? "" : right];
}
