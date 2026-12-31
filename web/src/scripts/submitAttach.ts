import {
  ATTACH_MAX_BYTES,
  ATTACH_MAX_COUNT,
  ATTACH_MIME_ALLOWLIST,
} from "@watermark/functions/api/_lib/attachments";

export function fileError(files: File[]): string {
  if (files.length > ATTACH_MAX_COUNT) return "Choose up to three files.";
  for (const file of files) {
    if (!file.size || file.size > ATTACH_MAX_BYTES)
      return `${file.name} must be nonempty and no larger than 10 MB.`;
    if (!ATTACH_MIME_ALLOWLIST.some((type) => type === file.type))
      return `Choose a JPEG, PNG, GIF, WebP, PDF or plain text file instead of ${file.name}.`;
  }
  return "";
}

// Keep successful uploads through a failed POST or a partial batch retry.
const uploaded = new WeakMap<File, string>();
export async function uploadFiles(files: File[]): Promise<string[]> {
  const keys: string[] = [];
  for (const file of files) {
    let key = uploaded.get(file);
    if (!key) {
      const body = new FormData();
      body.append("file", file);
      const res = await fetch("/api/attach", { method: "POST", body });
      const result = (await res.json().catch(() => null)) as { key?: string } | null;
      if (!res.ok || !result?.key)
        throw new Error(`Could not upload ${file.name}. Retry or remove the files.`);
      key = result.key;
      uploaded.set(file, key);
    }
    keys.push(key);
  }
  return keys;
}
