import { fileError, uploadFiles } from "./submitAttach";

const form = document.getElementById("submit-form") as HTMLFormElement | null;
const statusEl = document.getElementById("submit-status");

if (form && statusEl) {
  const endpoint = form.dataset.endpoint || "/api/submit";

  const setStatus = (msg: string, kind: "ok" | "err" | "info"): void => {
    statusEl.textContent = msg;
    statusEl.dataset.kind = kind;
  };

  const turnstile = (): { reset: () => void } | undefined =>
    (window as unknown as { turnstile?: { reset: () => void } }).turnstile;

  const fields = form.querySelector<HTMLFieldSetElement>("#submit-fields")!;
  const send = form.querySelector<HTMLButtonElement>("button[type=submit]")!;
  const banner = document.getElementById("submit-ref");
  const unlink = document.querySelector<HTMLButtonElement>("#submit-ref-clear");
  const body = form.querySelector<HTMLTextAreaElement>("#f-body")!;
  const attach = form.querySelector<HTMLInputElement>("#f-attach")!;
  const clear = form.querySelector<HTMLButtonElement>("#attach-clear")!;
  const params = new URLSearchParams(location.search);
  const options = Array.from(form.querySelectorAll<HTMLInputElement>('input[name="kind"]'));
  const kind = params.get("kind");
  const selected =
    options.find((input) => input.id === `k-${kind}` || input.value === kind) ??
    options.find((input) => input.value === "correction" && params.get("ref_kind") && params.get("ref_id")) ??
    options[0];
  function showPrompt(input: HTMLInputElement) {
    document.getElementById("submit-question")!.textContent = input.dataset.prompt ?? "";
    document.getElementById("submit-hint")!.textContent = input.dataset.hint ?? "";
  }
  selected.checked = true;
  showPrompt(selected);
  for (const input of options) input.addEventListener("change", () => showPrompt(input));
  const count = () => {
    document.getElementById("submit-length")!.textContent =
      `${body.value.length.toLocaleString("en-US")} / 4,000`;
  };
  body.addEventListener("input", count);
  count();
  const files = () => Array.from(attach.files ?? []);
  const updateFiles = () => {
    const list = files();
    const error = fileError(list);
    attach.setCustomValidity(error);
    clear.hidden = !list.length;
    document.getElementById("attach-status")!.textContent = error || list.map((file) => file.name).join(", ");
  };
  attach.addEventListener("change", updateFiles);
  clear.addEventListener("click", () => {
    attach.value = "";
    updateFiles();
    attach.focus();
  });
  send.disabled = false;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (send.disabled) return;
    const data = new FormData(form);
    const token = data.get("cf-turnstile-response");
    if (!body.value.trim()) {
      setStatus("Add a description before sending.", "err");
      body.focus();
      return;
    }
    const evidence = String(data.get("evidence_url") || "").trim();
    if (evidence && !/^https?:\/\//i.test(evidence)) {
      setStatus("Use an http or https link for evidence.", "err");
      form.querySelector<HTMLInputElement>("#f-evidence")?.focus();
      return;
    }
    if (!token) {
      setStatus("Please complete the verification challenge.", "err");
      return;
    }
    const payload: Record<string, unknown> = {
      kind: data.get("kind"),
      body: body.value.trim(),
      turnstile_token: token,
      page_url: location.origin + location.pathname,
    };
    if (evidence) payload.evidence_url = evidence;
    const contact = String(data.get("contact") || "").trim();
    if (contact) payload.contact = contact;
    if (banner && !banner.hidden) {
      const { refKind, refId, refLabel } = banner.dataset;
      // Directory entries have page targets in the submissions API.
      const directory = refKind === "person" ? "people" : refKind === "place" ? "places" : null;
      payload.target = {
        ref_kind: directory ? "page" : refKind,
        ref_id: directory
          ? location.pathname.replace(/submit\/?$/, "") +
            `record/${directory}/${encodeURIComponent(refId ?? "")}/`
          : refId,
        ref_label: refLabel?.slice(0, 200),
      };
    }
    const list = files();
    send.disabled = fields.disabled = true;
    if (unlink) unlink.disabled = true;
    let posted = false;
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (form.dataset.auth === "true") {
        const idToken = sessionStorage.getItem("watermark_id_token");
        if (!idToken) throw new Error("Sign in again before sending.");
        headers.Authorization = `Bearer ${idToken}`;
      }
      if (list.length) {
        setStatus("Uploading files…", "info");
        payload.attachment_keys = await uploadFiles(list);
      }
      setStatus("Sending…", "info");
      posted = true;
      const res = await fetch(endpoint, { method: "POST", headers, body: JSON.stringify(payload) });
      const out = (await res.json().catch(() => null)) as {
        issue_url?: string;
        error?: string;
        deduped?: boolean;
      } | null;
      if (!res.ok || !out?.issue_url)
        throw new Error(out?.error || "Could not send your submission. Please retry.");
      form.reset();
      form.hidden = true;
      if (banner) banner.hidden = true;
      setStatus(out.deduped ? "Already tracked" : "Submitted for review", "ok");
      if (out.issue_url.startsWith("https://github.com/")) {
        const issue = document.createElement("a");
        issue.href = out.issue_url;
        issue.textContent = "View public issue →";
        statusEl.append(issue);
      }
      const another = document.createElement("a");
      another.href = location.pathname;
      another.textContent = "Send another";
      statusEl.append(another);
      statusEl.focus();
    } catch (error) {
      setStatus(
        error instanceof Error && !(error instanceof TypeError)
          ? error.message
          : "Network error. Please retry.",
        "err",
      );
      send.disabled = fields.disabled = false;
      if (unlink) unlink.disabled = false;
      if (posted) turnstile()?.reset();
    }
  });
}
