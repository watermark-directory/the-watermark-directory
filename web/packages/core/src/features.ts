// Values are resolved by the Astro integration before Vite compiles either target.
export const features = {
  ask: import.meta.env.PUBLIC_ASK_ENABLED === "true",
  submissions: import.meta.env.PUBLIC_SUBMISSIONS_ENABLED === "true",
  auth: import.meta.env.PUBLIC_AUTH_ENABLED === "true",
  docs: import.meta.env.PUBLIC_DOCS_ENABLED === "true",
  mcp: import.meta.env.PUBLIC_MCP_ENABLED === "true",
  preLaunch: import.meta.env.PUBLIC_PRE_LAUNCH_ENABLED === "true",
};
