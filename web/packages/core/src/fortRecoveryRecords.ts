import type { DocumentCollectionItem } from "./feeds";

export const fortRecoverySite = "fort-recovery";

const filings = [
  ["oepa/fort-recovery/stormwater/edoc-4362715.pdf", "Notice of intent"],
  ["oepa/fort-recovery/stormwater/edoc-4362716.pdf", "Site map"],
  ["oepa/fort-recovery/stormwater/edoc-4362721.pdf", "Approval"],
] as const;

export function fortRecoveryRecords(feed: DocumentCollectionItem[]) {
  const published = new Set(
    feed
      .flatMap((c) => c.entries)
      .filter((e) => e.published && e.redaction?.role !== "original")
      .map((e) => e.rel),
  );
  return filings.filter(([rel]) => published.has(rel));
}
