/** §301.32 enhanced agreement only. Neither IT load nor backup MW sets the tax. */
export const MINIMUM_RATE = 25_000;

export function fundingScenario(peak: number, years: number) {
  const annual = peak * MINIMUM_RATE;
  const total = annual * years;
  if (!(peak > 25) || !Number.isInteger(years) || years < 1 || !(total <= Number.MAX_SAFE_INTEGER)) {
    return null;
  }
  return { annual, total };
}

export const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});
