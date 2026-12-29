import type { WindowIndex } from "@watermark/core/feeds";
export async function loadWindowBuffer(
  src: string,
  index: Pick<WindowIndex, "series_sha256">,
  signal: AbortSignal,
) {
  const response = await fetch(new URL(`${index.series_sha256}.bin`, new URL(src, location.href)), {
    signal,
  });
  if (!response.ok) throw new Error("Missing series");
  const bytes = await response.arrayBuffer();
  if (crypto.subtle) {
    const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
    if (Array.from(hash, (x) => x.toString(16).padStart(2, "0")).join("") !== index.series_sha256)
      throw new Error("Series checksum failed");
  }
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
  const decoded = await new Response(stream).arrayBuffer();
  signal.throwIfAborted();
  return decoded;
}
