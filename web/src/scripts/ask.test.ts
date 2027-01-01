import { afterEach, expect, it, vi } from "vitest";
import { frame } from "@watermark/functions/api/_lib/sse";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

class Control extends EventTarget {
  hidden = true;
  readOnly = false;
  textContent = "";
  innerHTML = "";
  value = "";
  dataset = { q: "Who signed the agreement?" };
  focus = vi.fn();
  querySelector = () => null;
  requestSubmit = () => this.dispatchEvent(new Event("submit"));
}

async function openAsk(search = "") {
  const controls = new Map<string, Control>();
  const get = (id: string) => {
    const el = controls.get(id) ?? new Control();
    controls.set(id, el);
    return el;
  };
  const example = new Control();
  const reset = vi.fn();
  const fetch = vi.fn<typeof globalThis.fetch>();
  vi.stubGlobal("document", { getElementById: get, querySelectorAll: () => [example] });
  vi.stubGlobal("window", { location: { search }, turnstile: { reset } });
  vi.stubGlobal(
    "FormData",
    class {
      get() {
        return "test-token";
      }
    },
  );
  vi.stubGlobal("fetch", fetch);
  await import("./ask");
  return { get, example, fetch, reset, input: get("ask-question"), form: get("ask-form") };
}

it("lets the reader edit Search handoffs and examples before asking", async () => {
  const { input, example, fetch, get } = await openAsk("?q=water+use");
  expect(input.value).toBe("water use");
  expect(get("ask-length").textContent).toBe("9 / 1,000");
  example.dispatchEvent(new Event("click"));
  expect(input.value).toBe(example.dataset.q);
  expect(fetch).not.toHaveBeenCalled();
});

it("keeps the submitted question with the cited answer while editing a new draft", async () => {
  const { input, form, fetch, reset, get } = await openAsk("?q=water");
  const citations = [{ marker: 1, id: "test", feed: "records", url: "/record/", title: "Agreement" }];
  const body =
    frame("meta", { candidates: citations }) +
    frame("delta", { text: "See [1]." }) +
    frame("done", { citations });
  fetch.mockResolvedValue(new Response(body, { headers: { "content-type": "text/event-stream" } }));
  form.requestSubmit();
  await vi.waitFor(() => expect(reset).toHaveBeenCalledOnce());
  expect(get("ask-answer").innerHTML).toContain('href="/record/"');
  expect(get("ask-sources").innerHTML).toContain("Agreement");
  expect(get("ask-retry").hidden).toBe(false);
  input.value = "another question";
  input.dispatchEvent(new Event("input"));
  expect(get("ask-retry").hidden).toBe(true);
  expect(get("ask-submitted").textContent).toBe("water");
});

it("labels an interrupted stream as partial and keeps its text", async () => {
  const { form, fetch, reset, get } = await openAsk("?q=water");
  fetch.mockResolvedValue(
    new Response(frame("delta", { text: "Partial text" }), {
      headers: { "content-type": "text/event-stream" },
    }),
  );
  form.requestSubmit();
  await vi.waitFor(() => expect(reset).toHaveBeenCalledOnce());
  expect(get("ask-response-heading").textContent).toBe("Partial answer");
  expect(get("ask-answer").innerHTML).toContain("Partial text");
  expect(get("ask-status").dataset).toMatchObject({ kind: "err" });
});

it("can stop a pending request and prevents duplicate submissions", async () => {
  const { form, input, fetch, reset, get } = await openAsk("?q=water");
  fetch.mockImplementation(
    (_url, options) =>
      new Promise<Response>((_, reject) => {
        options?.signal?.addEventListener("abort", () => reject(new Error("stopped")));
      }),
  );
  form.requestSubmit();
  form.requestSubmit();
  expect(fetch).toHaveBeenCalledOnce();
  expect(get("ask-stop").hidden).toBe(false);
  get("ask-stop").dispatchEvent(new Event("click"));
  await vi.waitFor(() => expect(reset).toHaveBeenCalledOnce());
  expect(input.readOnly).toBe(false);
  expect(get("ask-retry").hidden).toBe(false);
  expect(get("ask-status").textContent).toContain("Stopped");
});

it("clears a previous answer and its sources when the record cannot support a reply", async () => {
  const { form, fetch, reset, get } = await openAsk("?q=water");
  get("ask-sources").innerHTML = "Old sources";
  fetch.mockResolvedValue(Response.json({ refused: true, answer: "Old answer" }));
  form.requestSubmit();
  await vi.waitFor(() => expect(reset).toHaveBeenCalledOnce());
  expect(get("ask-answer").innerHTML).not.toContain("Old answer");
  expect(get("ask-sources").innerHTML).toBe("");
  expect(get("ask-copy").hidden).toBe(true);
  expect(get("ask-retry").hidden).toBe(false);
});
