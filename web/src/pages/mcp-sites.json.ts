import type { APIRoute } from "astro";
import { LIMA_SLUG } from "@watermark/core/routes";
import { mcpPeerSlugs } from "~/lib/mcpPeers";

// Static endpoint: `/mcp-sites.json`, the sites whose MCP assets this build emits — Lima (the root
// `/ask-index.json` + `/feeds/*`) and every peer with its own `/network/<id>/` copy. A
// `search_corpus` call with no `site` fans out over exactly this list, so "which sites a blank
// search spans" is the same build-time decision (`mcpPeerSlugs` → `searchShardRefs`) that emitted
// the shards, never a second list in the Function that could name a shard the build never wrote.
export const GET: APIRoute = () =>
  new Response(JSON.stringify({ sites: [LIMA_SLUG, ...mcpPeerSlugs()] }), {
    headers: { "content-type": "application/json; charset=utf-8" },
  });
