import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import type { AstroIntegration } from "astro";
import { checkFeatures } from "./check-features";
import { parse } from "yaml";

const flags = [
  "ask",
  "submissions",
  "docs",
  "mcp",
  "auth",
  "stories",
  "contacts",
  "rum",
  "preLaunch",
] as const;
type Flag = (typeof flags)[number];
export type Features = Record<Flag, boolean>;

// Vite builds the browser and static pages before Wrangler starts. Resolve the
// same switches once, including prerequisites for interactive UI.
export function resolveFeatures(
  config: Record<string, unknown>,
  env: Record<string, string | undefined>,
): Features {
  const disabled = new Set(env.WATERMARK_DISABLE_FEATURES?.split(","));
  const enabled = (key: Flag) => {
    if (typeof config[key] !== "boolean") throw new Error(`Invalid feature: ${key}`);
    return config[key] && !disabled.has(key);
  };
  const result = Object.fromEntries(flags.map((key) => [key, enabled(key)])) as Features;
  result.ask &&= Boolean(env.PUBLIC_TURNSTILE_SITE_KEY?.trim());
  result.submissions &&= Boolean(env.PUBLIC_TURNSTILE_SITE_KEY?.trim());
  result.auth &&= Boolean(env.PUBLIC_COGNITO_DOMAIN && env.PUBLIC_COGNITO_CLIENT_ID);
  result.stories &&= result.auth;
  return result;
}

export function featureRoutes(env: NodeJS.ProcessEnv): AstroIntegration {
  const config = parse(readFileSync(new URL("../../deploy/features.yaml", import.meta.url), "utf8"));
  const features = resolveFeatures(config, env);
  for (const flag of flags) {
    const name = flag === "preLaunch" ? "PRE_LAUNCH" : flag.toUpperCase();
    env[`PUBLIC_${name}_ENABLED`] = String(features[flag]);
  }
  return {
    name: "watermark:features",
    hooks: {
      "astro:config:setup"({ injectRoute }) {
        function page(pattern: string, file = pattern) {
          injectRoute({ pattern, entrypoint: `./src/optional${file}.astro` });
        }
        if (features.ask) page("/ask");
        if (features.submissions) page("/submit");
        if (features.mcp) {
          page("/network/connect");
          page("/research/playground");
        }
        if (features.auth) {
          page("/account", "/account/index");
          for (const name of ["admin", "callback", "login", "logout"]) page(`/account/${name}`);
        }
      },
      "astro:build:done"({ dir }) {
        const publish = (file: string) => {
          mkdirSync(new URL(".", new URL(file, dir)), { recursive: true });
          copyFileSync(new URL(`../discovery/${file}`, import.meta.url), new URL(file, dir));
        };
        if (features.mcp) publish(".well-known/mcp.json");
        if (features.ask) {
          publish(".well-known/ai-plugin.json");
          publish("openapi.yaml");
        }
        checkFeatures(dir, features);
      },
    },
  };
}
