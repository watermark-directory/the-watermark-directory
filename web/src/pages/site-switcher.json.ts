import type { APIRoute } from "astro";
import { experimental_AstroContainer as AstroContainer } from "astro/container";
import SwitcherPanel from "../components/SwitcherPanel.astro";

// Render once per build with the same escaping, status labels and base-aware links as the index.
// A JSON asset keeps this fragment out of the routable HTML pages and the sitemap.
export const GET: APIRoute = async () => {
  const container = await AstroContainer.create();
  return Response.json({ html: await container.renderToString(SwitcherPanel) });
};
