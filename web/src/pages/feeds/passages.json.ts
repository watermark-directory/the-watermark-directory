import type { APIRoute } from "astro";
import { canonicalBody, feedShards, jsonResponse } from "~/lib/shardedFeed";

// Static endpoint: emits `/feeds/passages.json` at build time (#1589) — the page-level excerpt
// index over the published source PDFs the search_passages MCP tool reads. `loadFeed` reads the
// NDJSON on-disk form; a feed over the per-file limit is served as a shard index pointing at
// `/feeds/passages/<n>.json` (see ~/lib/shardedFeed). Empty when the feed is absent.
export const GET: APIRoute = () => jsonResponse(canonicalBody(feedShards("passages"), "/feeds/passages"));
