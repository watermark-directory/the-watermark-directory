import { REPORT_PAGES } from "@watermark/core/reports";

// Keep the route registry authoritative. The balance sheet introduces the series.
const summaries: Record<string, string> = {
  "public-balance-sheet":
    "See how missing records affect estimates of public costs, electricity demand and river flow.",
  "end-use-and-workloads": "Compare four types of data center and who can use each one.",
  "defense-nexus": "Map the distance to the federal installation and examine what proximity can establish.",
  "the-economic-ledger": "Change the assumptions behind the 15-year estimate of public subsidies.",
  "toxics-and-the-corridor": "Vary river flow to see how much water is available to dilute discharges.",
  "the-load-and-the-grid": "Trace how backup generator ratings inform estimates of operating demand.",
  "opc-scenario": "Choose road projects and adjust the allowance for inflation and contingencies.",
};
export const reportGuide = REPORT_PAGES.map((entry) => ({
  ...entry,
  label: entry.slug === "opc-scenario" ? "Roadwork cost explorer" : entry.label,
  summary: summaries[entry.slug],
})).sort((a, b) => Number(b.slug === "public-balance-sheet") - Number(a.slug === "public-balance-sheet"));
