// Only the published content-addressed namespace is readable. No paths supplied by clients.
interface Context {
  request: Request;
  params: { hash: string };
  env: {
    SIMULATIONS?: {
      get(
        key: string,
      ): Promise<{ body: ReadableStream; size: number; customMetadata?: Record<string, string> } | null>;
    };
  };
  waitUntil(task: Promise<unknown>): void;
}

export async function onRequest({ request, params, env, waitUntil }: Context): Promise<Response> {
  const error = (status: number) => new Response(null, { status, headers: { "Cache-Control": "no-store" } });
  if (request.method !== "GET" && request.method !== "HEAD") return error(405);
  const hash = params.hash;
  if (!/^[a-f0-9]{64}$/.test(hash)) return error(404);
  if (!env.SIMULATIONS) return error(503);
  const url = new URL(request.url);
  url.search = "";
  const cache = (globalThis.caches as (CacheStorage & { default?: Cache }) | undefined)?.default;
  try {
    let response = await cache?.match(url.href);
    if (!response) {
      const object = await env.SIMULATIONS.get(`v1/objects/sha256/${hash.slice(0, 2)}/${hash}.bin`);
      if (!object) return error(404);
      if (object.customMetadata?.sha256 !== hash) return error(502);
      response = new Response(object.body, {
        headers: {
          "Cache-Control": "public, max-age=31536000, immutable",
          "Content-Type": "application/octet-stream",
          "Content-Length": String(object.size),
          "X-Content-Type-Options": "nosniff",
          "Content-Disposition": `attachment; filename="${hash}.bin"`,
          ETag: `"${hash}"`,
        },
      });
      if (cache && request.method === "GET")
        waitUntil(cache.put(url.href, response.clone()).catch(() => undefined));
    }
    return request.method === "HEAD" ? new Response(null, { headers: response.headers }) : response;
  } catch {
    return error(503);
  }
}
