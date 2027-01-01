import { NARRATIVE, type NarrativeDoc } from "@watermark/core/narrative";

// Each group has its own reading sequence.
function group(kind: NarrativeDoc["kind"], id: string, title: string) {
  return { kind, id, title, items: NARRATIVE.filter((doc) => doc.kind === kind) };
}

export const essays = group("essay", "reports", "Essays");
export const researchGroups = [
  group("note", "notes", "Working notes"),
  group("background", "background", "Background"),
];

// Estimate at 220 words per minute, using the same Markdown body in both views.
export function readingMinutes(body = ""): number {
  return Math.max(1, Math.round((body.match(/\S+/g)?.length ?? 0) / 220));
}
