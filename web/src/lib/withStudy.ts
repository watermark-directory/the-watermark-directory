import { activeSite } from "@watermark/core/bundle";
import { withBase } from "@watermark/core/site";
import { studyHref } from "@watermark/core/study";

/** Links from the full study, its narrative and its data annexes. */
export function withStudy(chapter?: string): string {
  return withBase(studyHref(activeSite(), chapter));
}
