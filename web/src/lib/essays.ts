import { NARRATIVE } from "@watermark/core/narrative";
import type { SectionId } from "@watermark/core/nav";

// Preserve the existing section fragments while giving the collection a reading order.
const sections: { id: SectionId; title: string }[] = [
  { id: "site", title: "The public record" },
  { id: "environment", title: "Water & economics" },
  { id: "reports", title: "Inside the project" },
  { id: "about", title: "Wider context" },
];

export const essayGroups = sections
  .map((section) => ({
    ...section,
    essays: NARRATIVE.filter((doc) => doc.section === section.id),
  }))
  .filter((group) => group.essays.length);
export const readingOrder = essayGroups.flatMap((group) => group.essays);

// Estimate at 220 words per minute, using the same Markdown body in both views.
export function readingMinutes(body = ""): number {
  return Math.max(1, Math.round((body.match(/\S+/g)?.length ?? 0) / 220));
}
