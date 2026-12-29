import { describe, expect, it } from "vitest";
import { decodePassageVectors, encodePassageVectors, PASSAGE_DIMENSIONS } from "./passageVectors";

describe("static passage vectors", () => {
  const embedding = Array.from({ length: PASSAGE_DIMENSIONS }, (_, i) => Math.fround(Math.sin(i) / 20));
  const rows = Array.from({ length: 10365 }, (_, i) => ({ id: `permits/河.pdf#p${i + 1}`, embedding }));

  it("fits an over-limit JSON corpus in one asset without changing float32 values or ids", () => {
    const cap = 25 * 1024 * 1024;
    expect(JSON.stringify(rows[0]).length * rows.length).toBeGreaterThan(cap);
    const packed = encodePassageVectors(rows);
    expect(packed.byteLength).toBeLessThan(cap);
    const decoded = decodePassageVectors(packed);
    expect(decoded.map((row) => row.id)).toEqual(rows.map((row) => row.id));
    expect(Array.from(decoded[9999].embedding)).toEqual(embedding);
    expect((decoded[9999].embedding as Float32Array).buffer).toBe(packed);
  });

  it("fails the build before emitting an oversized or malformed index", () => {
    expect(() => encodePassageVectors([...rows, ...rows])).toThrow("25 MiB");
    expect(() => encodePassageVectors([{ id: "short", embedding: [1] }])).toThrow("short");
  });
});
