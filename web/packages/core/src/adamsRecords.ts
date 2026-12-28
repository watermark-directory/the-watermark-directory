import type { DocumentCollectionItem } from "./feeds";

// This network research page draws from a queued site's bundle. Only these exact editions
// can appear, and a later withhold in the documents feed takes effect on the next build.
export const adamsSite = "west-union";

const sections: [string, [string, string][]][] = [
  [
    "Hecate Energy and Diamond Capital",
    [
      ["west-union/recorder-redacted/2024-756.redacted.pdf", "Killen option memorandum · 2024-756"],
      ["west-union/recorder-redacted/2024-757.redacted.pdf", "Stuart option memorandum · 2024-757"],
      ["west-union/recorder-redacted/2026-2657.redacted.pdf", "Killen option release · 2026-2657"],
      ["west-union/recorder-redacted/2026-4269.redacted.pdf", "Diamond Capital assignment · 2026-4269"],
    ],
  ],
  [
    "Property and financing",
    [
      ["west-union/recorder-redacted/2023-1027.redacted.pdf", "High Table deed · 2023-1027"],
      ["west-union/recorder-redacted/2024-1261.redacted.pdf", "Hamerkop right of first refusal · 2024-1261"],
      ["west-union/recorder-redacted/2024-1262.redacted.pdf", "Energy Strike deed · 2024-1262"],
      [
        "west-union/recorder-redacted/2024-1263.redacted.pdf",
        "High Table and Energy Strike mortgage · 2024-1263",
      ],
    ],
  ],
  [
    "Regulatory filings",
    [
      ["west-union/diamond-capital-redacted/USAL_BC_2685577_2023.redacted.pdf", "USAL Bancorp 2023"],
      ["west-union/diamond-capital/USAL_BC_2685577_2024.pdf", "USAL Bancorp 2024"],
      ["west-union/diamond-capital/USAL_BC_2685577_2025.pdf", "USAL Bancorp 2025"],
      ["west-union/diamond-capital/celanese-ltd.pdf", "Celanese permit notice"],
    ],
  ],
  [
    "Ohio EPA records",
    [
      ["oepa/west-union/0IB00022.fs.pdf", "Killen discharge fact sheet"],
      ["oepa/west-union/0IB00022.pdf", "Killen discharge permit"],
      ["oepa/west-union/0IB00049.fs.pdf", "Stuart discharge fact sheet"],
      ["oepa/west-union/0IB00049.pdf", "Stuart discharge permit"],
      ["oepa/west-union/2019_SO2_annual_emissions_final.pdf", "Ohio SO₂ annual review"],
      ["oepa/west-union-redacted/edoc-1663359.redacted.pdf", "Modified orders and prior orders"],
      ["oepa/west-union/edoc-1756014.pdf", "Carter Hollow revocation"],
      ["oepa/west-union/edoc-3073264.pdf", "Killen technical review"],
      ["oepa/west-union/edoc-3074514.pdf", "Killen ash pond closure approval"],
      ["oepa/west-union-redacted/edoc-4072280.redacted.pdf", "Stuart Pond 5 inspection"],
      ["oepa/west-union/edoc-4185790.pdf", "Ginger Ridge water main approval"],
      ["oepa/west-union/edoc-4185792.pdf", "Ginger Ridge water main application"],
      ["oepa/west-union/edoc-4210457.pdf", "Stuart stormwater inspection"],
      ["oepa/west-union/edoc-4390366.pdf", "Buck Canyon wetland transfer"],
      ["oepa/west-union-redacted/edoc-4399374.redacted.pdf", "Stuart schedule modification request"],
      ["oepa/west-union-redacted/edoc-4399376.redacted.pdf", "Kingfisher annual schedule update"],
      ["oepa/west-union/edoc-4413867.pdf", "Buck Canyon water quality application completeness"],
      ["oepa/west-union/edoc-4414521.pdf", "Buck Canyon stormwater transfer"],
      ["oepa/west-union-redacted/edoc-4463820.redacted.pdf", "Buck Canyon wetlands annual report"],
    ],
  ],
];

export function adamsRecords(feed: DocumentCollectionItem[]) {
  const publicFiles = new Map(
    feed
      .flatMap((c) => c.entries)
      .filter((e) => e.published && e.redaction?.role !== "original")
      .map((e) => [e.rel, e]),
  );
  return sections
    .map(([heading, files]) => ({
      heading,
      records: files.flatMap(([rel, title]) => {
        const entry = publicFiles.get(rel);
        return entry ? [{ title, entry }] : [];
      }),
    }))
    .filter((section) => section.records.length > 0);
}
