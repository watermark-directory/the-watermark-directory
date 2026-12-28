import { LIMA_SLUG } from "@watermark/core/routes";
import { searchShardRefs } from "@watermark/core/search";

/**
 * The peers whose MCP assets this build emits: exactly the sites that publish a search
 * shard of their own (`searchShardRefs`), so "the reader's search box can find it" and "an agent
 * can read it over MCP" are one decision, not two lists that drift. Lima is excluded — its assets
 * are the root `/feeds/*` and `/ask-index.json`.
 */
export function mcpPeerSlugs(): string[] {
  return searchShardRefs()
    .map((r) => r.slug)
    .filter((slug) => slug !== LIMA_SLUG);
}
