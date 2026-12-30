import { contactsUiEnabled } from "@watermark/core/contactsFlag";
import { storiesUiEnabled } from "@watermark/core/storiesFlag";
import type { Plugin } from "vite";

// Astro discovers client:only components statically, even on routes with no
// getStaticPaths results. Drop only the disabled features' client entry points.
// Rollup still follows every static and dynamic import from the retained roots,
// including shared code that happens to live inside a gated feature directory.
export function featureIslands(): Plugin {
  return {
    name: "watermark:feature-islands",
    apply: "build",
    configResolved({ build, env }) {
      const { rollupOptions } = build;
      if (build.ssr || !Array.isArray(rollupOptions.input)) return;

      const stories = storiesUiEnabled(env);
      const contacts = contactsUiEnabled(env);
      rollupOptions.input = rollupOptions.input.filter((id) => {
        if (id.includes("/viz/islands/stories/")) return stories;
        if (id.includes("/viz/islands/contacts/")) return contacts;
        return true;
      });
    },
  };
}
