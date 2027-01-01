import { afterEach, expect, it, vi } from "vitest";
import { fileError, uploadFiles } from "./submitAttach";

const note = () => new File(["Evidence"], "note.txt", { type: "text/plain" });

afterEach(() => {
  vi.unstubAllGlobals();
});

it("rejects invalid selections without silently dropping evidence", () => {
  expect(fileError([note(), note(), note()])).toBe("");
  expect(fileError([note(), note(), note(), note()])).toMatch(/three/);
  expect(fileError([new File(["x"], "data.zip", { type: "application/zip" })])).toContain("data.zip");
  expect(fileError([new File([], "empty.txt", { type: "text/plain" })])).toContain("empty.txt");
  expect(
    fileError([new File([new Uint8Array(10 * 1024 * 1024 + 1)], "large.pdf", { type: "application/pdf" })]),
  ).toContain("10 MB");
});

it("stops on failure, reuses successful uploads and respects a changed selection", async () => {
  const request = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ key: "a" }))
    .mockResolvedValueOnce(new Response(null, { status: 503 }))
    .mockResolvedValueOnce(Response.json({ key: "b" }))
    .mockResolvedValueOnce(Response.json({ key: "c" }));
  vi.stubGlobal("fetch", request);
  const files = [note(), note()];
  await expect(uploadFiles(files)).rejects.toThrow("note.txt");
  expect(await uploadFiles(files)).toEqual(["a", "b"]);
  expect(await uploadFiles(files)).toEqual(["a", "b"]);
  expect(await uploadFiles([note()])).toEqual(["c"]);
  expect(request).toHaveBeenCalledTimes(4);
});
