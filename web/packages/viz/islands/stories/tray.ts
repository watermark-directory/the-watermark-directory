/**
 * The Story "in-progress" tray (#1096) — the non-modal handoff between the grab affordance (a reader
 * grabbing atoms while reading site content) and the editor. Grabbed atoms are held in
 * `sessionStorage` as thin snapshots (`handle` + `kind` + `title`), so opening the editor seeds the
 * canvas with exactly what was grabbed. Snapshots only — the live payload is resolved at render time
 * (chain of custody), never copied here.
 */
import type { CatalogKind } from "@watermark/core/catalog";

export interface TrayItem {
  handle: string;
  kind: CatalogKind;
  title: string;
}

const TRAY_KEY = "watermark_story_tray";
const SAMPLE_KEY = "watermark_story_sample_tray";

export function readTray(sample = false): TrayItem[] {
  try {
    const raw = sessionStorage.getItem(sample ? SAMPLE_KEY : TRAY_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as TrayItem[]) : [];
  } catch {
    return [];
  }
}

function writeTray(items: TrayItem[], sample: boolean): void {
  try {
    sessionStorage.setItem(sample ? SAMPLE_KEY : TRAY_KEY, JSON.stringify(items));
  } catch {
    // storage full / disabled (private mode) — the tray degrades to in-memory for this turn;
    // toggleTray still returns the computed next tray so the grab-pin flow keeps working.
  }
}

/** Toggle an atom in the tray by handle; returns the new tray. */
export function toggleTray(item: TrayItem, sample = false): TrayItem[] {
  const items = readTray(sample);
  const idx = items.findIndex((i) => i.handle === item.handle);
  const next = idx >= 0 ? items.filter((i) => i.handle !== item.handle) : [...items, item];
  writeTray(next, sample);
  return next;
}

export function inTray(handle: string): boolean {
  return readTray().some((i) => i.handle === handle);
}

export function clearTray(): void {
  sessionStorage.removeItem(TRAY_KEY);
}
