import { simulationPath } from "@watermark/core/airWindows";
import type { WindowIndex } from "@watermark/core/feeds";
export function simulationUrl(src: string, hash: string) {
  return new URL(simulationPath(hash), new URL(src, location.href));
}

export async function loadWindowBuffer(
  src: string,
  index: Pick<WindowIndex, "series_sha256">,
  signal: AbortSignal,
) {
  const response = await fetch(simulationUrl(src, index.series_sha256), {
    signal,
  });
  if (!response.ok) throw new Error("Missing series");
  const bytes = await response.arrayBuffer();
  if (!crypto.subtle) throw new Error("Secure context required to verify simulation");
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  if (Array.from(hash, (x) => x.toString(16).padStart(2, "0")).join("") !== index.series_sha256)
    throw new Error("Series checksum failed");
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
  const decoded = await new Response(stream).arrayBuffer();
  signal.throwIfAborted();
  return decoded;
}
