// Wire format for the static MiniLM index. Node (build) and Workers both use
// little-endian float32. Keep explicit ids so a partial index cannot shift citations.
export const PASSAGE_DIMENSIONS = 384;
const LIMIT = 25 * 1024 * 1024;

interface Row {
  id: string;
  embedding: number[] | Float32Array;
}

// A 4-byte header length, UTF-8 JSON ids padded to a word boundary, then dense rows.
// The exporter emits float32 values as decimal JSON. Repacking restores the original bits.
export function encodePassageVectors(rows: Row[]): ArrayBuffer {
  const ids = new TextEncoder().encode(JSON.stringify(rows.map((r) => r.id)));
  const offset = 4 + Math.ceil(ids.length / 4) * 4;
  const size = offset + rows.length * PASSAGE_DIMENSIONS * 4;
  if (size > LIMIT) throw new Error(`Passage vectors exceed the Pages 25 MiB limit (${size} bytes)`);
  const buffer = new ArrayBuffer(size);
  new DataView(buffer).setUint32(0, ids.length, true);
  new Uint8Array(buffer, 4, ids.length).set(ids);
  const values = new Float32Array(buffer, offset);
  for (const [index, row] of rows.entries()) {
    if (row.embedding.length !== PASSAGE_DIMENSIONS || !row.embedding.every(Number.isFinite)) {
      throw new Error(`Invalid passage vector for ${row.id}`);
    }
    values.set(row.embedding, index * PASSAGE_DIMENSIONS);
  }
  return buffer;
}

export function decodePassageVectors(buffer: ArrayBuffer): Row[] {
  const length = new DataView(buffer).getUint32(0, true);
  const ids: unknown = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, length)));
  const offset = 4 + Math.ceil(length / 4) * 4;
  const values = new Float32Array(buffer, offset);
  if (
    !Array.isArray(ids) ||
    !ids.every((id) => typeof id === "string") ||
    values.length !== ids.length * PASSAGE_DIMENSIONS
  ) {
    throw new Error("Invalid passage vector index");
  }
  // Views share the response buffer instead of allocating millions of JS numbers.
  return ids.map((id, i) => ({
    id,
    embedding: values.subarray(i * PASSAGE_DIMENSIONS, (i + 1) * PASSAGE_DIMENSIONS),
  }));
}
