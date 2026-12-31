import { afterEach, expect, it, vi } from "vitest";
import { readTray, toggleTray, clearTray } from "./tray";

afterEach(() => {
  vi.unstubAllGlobals();
});

it("keeps practice selections out of a real draft and preserves the real tray", () => {
  const storage = new Map<string, string>();
  vi.stubGlobal("sessionStorage", {
    getItem: (key: string) => storage.get(key),
    setItem: (key: string, value: string) => storage.set(key, value),
    removeItem: (key: string) => storage.delete(key),
  });
  const item = { kind: "record" as const, handle: "record:example:1", title: "Test" };
  const sample = { ...item, handle: "record:example:2" };
  toggleTray(item);
  toggleTray(sample, true);
  expect(readTray()).toEqual([item]);
  expect(readTray(true)).toEqual([sample]);
  clearTray();
  expect(readTray(true)).toEqual([sample]);
  expect(toggleTray(sample, true)).toEqual([]);
});
