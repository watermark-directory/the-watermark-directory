import { withBase } from "@watermark/core/base";
import AuthShell from "@watermark/viz/islands/AuthShell.tsx";
import { createElement } from "react";
import { createRoot } from "react-dom/client";

export function mountAccount(root: HTMLElement): void {
  createRoot(root).render(
    createElement(AuthShell, {
      loginHref: withBase("/account/login"),
      logoutHref: withBase("/account/logout"),
    }),
  );
}
