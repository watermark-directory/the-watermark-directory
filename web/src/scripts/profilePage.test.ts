import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

function environment(token: string | null) {
  const location = { pathname: "/account/", hash: "#notifications", href: "" };
  vi.stubGlobal("window", { location });
  vi.stubGlobal("location", location);
  vi.stubGlobal("sessionStorage", { getItem: () => token });
  return location;
}

it("returns to the requested account section after sign-in", async () => {
  const location = environment(null);
  await import("./profilePage");
  const url = new URL(location.href, "https://example.invalid");
  expect(url.pathname).toBe("/account/login");
  expect(url.searchParams.get("next")).toBe("/account/#notifications");
});

it("allows independent profile saves and never marks newer edits saved", async () => {
  environment(`fixture.${btoa(JSON.stringify({ exp: Date.now() / 1000 + 60 }))}.fixture`);
  const button = { disabled: false };
  const profile = Object.assign(new EventTarget(), { querySelector: () => button, name: "display_name" });
  const status = { textContent: "", dataset: {} };
  vi.stubGlobal("document", {
    querySelector: (q: string) => (q === "#profile-form" ? profile : null),
    getElementById: (id: string) => (id === "profile-status" ? status : null),
  });
  vi.stubGlobal(
    "FormData",
    class {
      get() {
        return " Reader ";
      }
    },
  );
  let finish!: (res: Response) => void;
  const saving = new Promise<Response>((resolve) => {
    finish = resolve;
  });
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ role: "standard" }))
    .mockReturnValueOnce(new Promise(() => {}))
    .mockReturnValueOnce(saving);
  vi.stubGlobal("fetch", fetch);
  await import("./profilePage");
  profile.dispatchEvent(new Event("submit"));
  profile.dispatchEvent(new Event("submit"));
  expect(fetch).toHaveBeenCalledTimes(3);
  expect(fetch).toHaveBeenLastCalledWith(
    "/api/account/profile",
    expect.objectContaining({ method: "PATCH", body: JSON.stringify({ display_name: "Reader" }) }),
  );
  profile.dispatchEvent(new Event("input"));
  finish(Response.json({}));
  await vi.waitFor(() => expect(button.disabled).toBe(false));
  expect(status.textContent).toBe("Unsaved changes");
});
