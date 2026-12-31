// Client-side logic for /account (profile + notification preferences).
// On load: verify session token → redirect to login if absent/expired.
// Fetches /api/account/profile + /api/account/notifications and populates the form.
// Handles PATCH on form submit for each section independently.

import { withBase } from "@watermark/core/base";

const PROFILE_URL = "/api/account/profile";
const NOTIF_URL = "/api/account/notifications";
// Use the Astro build-time base so redirects work regardless of deploy base path.
const LOGIN_PATH = `${withBase("/account/login")}?next=${encodeURIComponent(location.pathname + location.hash)}`;

function getToken(): string | null {
  const token = sessionStorage.getItem("watermark_id_token");
  if (!token) return null;
  try {
    const [, payloadB64] = token.split(".");
    const payload = JSON.parse(atob(payloadB64.replace(/-/g, "+").replace(/_/g, "/"))) as {
      exp?: unknown;
    };
    if (typeof payload.exp === "number" && payload.exp > Math.floor(Date.now() / 1000)) return token;
  } catch {
    // malformed
  }
  return null;
}

function bearer(token: string): Record<string, string> {
  return { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
}

function setText(id: string, value: string): void {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function setStatus(id: string, msg: string, kind: "ok" | "err" | "info"): void {
  const el = document.getElementById(id) as HTMLElement | null;
  if (!el) return;
  el.textContent = msg;
  el.dataset.kind = kind;
}

function setLoadError(id: string, msg: string): void {
  const el = document.getElementById(id) as HTMLElement | null;
  if (!el) return;
  el.textContent = msg;
  el.dataset.kind = "err";
}

async function loadProfile(token: string): Promise<void> {
  const res = await fetch(PROFILE_URL, { headers: bearer(token) }).catch(() => null);
  if (!res) {
    setLoadError("profile-loading", "Unable to load profile. Please try again.");
    return;
  }
  if (res.status === 401) {
    window.location.href = LOGIN_PATH;
    return;
  }
  if (!res.ok) {
    setLoadError("profile-loading", "Account profile is temporarily unavailable.");
    return;
  }
  const data = (await res.json()) as {
    display_name: string | null;
    email: string;
    role: string;
  };
  const nameInput = document.getElementById("profile-display-name") as HTMLInputElement | null;
  if (nameInput && data.display_name) nameInput.value = data.display_name;
  setText("profile-email", data.email);
  const roles: Record<string, string> = {
    standard: "Member",
    "early-access": "Early access",
    "site-admin": "Site administrator",
    admin: "Administrator",
  };
  setText("profile-role", roles[data.role] ?? data.role);
  const admin = document.getElementById("account-admin");
  if (admin) admin.hidden = data.role !== "admin" && data.role !== "site-admin";
  const loading = document.getElementById("profile-loading");
  const form = document.getElementById("profile-form-wrap");
  if (loading) loading.hidden = true;
  if (form) form.hidden = false;
}

async function loadNotifications(token: string): Promise<void> {
  const res = await fetch(NOTIF_URL, { headers: bearer(token) }).catch(() => null);
  if (!res) {
    setLoadError("notif-loading", "Unable to load notification preferences. Please try again.");
    return;
  }
  if (res.status === 401) {
    window.location.href = LOGIN_PATH;
    return;
  }
  if (!res.ok) {
    setLoadError("notif-loading", "Notification preferences are temporarily unavailable.");
    return;
  }
  const data = (await res.json()) as {
    sites: string[];
    categories: string[];
    frequency: string;
    email_verified: boolean;
  };

  for (const slug of data.sites) {
    const cb = document.getElementById(`notif-site-${slug}`) as HTMLInputElement | null;
    if (cb) cb.checked = true;
  }
  for (const cat of data.categories) {
    const cb = document.getElementById(`notif-cat-${cat}`) as HTMLInputElement | null;
    if (cb) cb.checked = true;
  }
  const freqEl = document.getElementById(`notif-freq-${data.frequency}`) as HTMLInputElement | null;
  if (freqEl) freqEl.checked = true;

  const filter = document.querySelector<HTMLInputElement>("#site-filter");
  const sites = Array.from(document.querySelectorAll<HTMLInputElement>("#notif-sites input"));
  const updateCount = () =>
    setText("site-count", `${sites.filter((site) => site.checked).length} of ${sites.length} selected`);
  function filterSites() {
    const query = filter?.value.trim().toLowerCase() || "";
    let matches = 0;
    for (const site of sites) {
      const label = site.closest("label");
      if (!label) continue;
      // Keep checked sites in FormData even when the filter hides their labels.
      label.hidden = !label.textContent?.toLowerCase().includes(query);
      if (!label.hidden) matches++;
    }
    const empty = document.getElementById("no-sites");
    if (empty) empty.hidden = matches > 0;
  }
  filter?.addEventListener("input", filterSites);
  filter?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") e.preventDefault();
  });
  document.getElementById("notif-sites")?.addEventListener("change", updateCount);
  filterSites();
  updateCount();

  const emailNote = document.getElementById("notif-email-note");
  if (emailNote) {
    emailNote.textContent = data.email_verified
      ? "Email verified"
      : "Verify your email address to receive notifications.";
  }

  const loading = document.getElementById("notif-loading");
  const form = document.getElementById("notif-form-wrap");
  if (loading) loading.hidden = true;
  if (form) form.hidden = false;
}

function init(): void {
  const token = getToken();
  if (!token) {
    window.location.href = LOGIN_PATH;
    return;
  }

  // Bind before either independent request can reveal a live form.
  for (const section of ["profile", "notif"]) {
    const form = document.querySelector<HTMLFormElement>(`#${section}-form`);
    if (!form) continue;
    const status = `${section}-status`;
    const button = form.querySelector<HTMLButtonElement>('button[type="submit"]')!;
    let revision = 0;
    form.addEventListener("input", (event) => {
      if (!(event.target as HTMLInputElement).name) return;
      revision++;
      setStatus(status, "Unsaved changes", "info");
    });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (button.disabled) return;
      const current = getToken();
      if (!current) {
        location.href = LOGIN_PATH;
        return;
      }
      const data = new FormData(form);
      const profile = section === "profile";
      const payload = profile
        ? { display_name: String(data.get("display_name") || "").trim() || null }
        : {
            sites: data.getAll("sites"),
            categories: data.getAll("categories"),
            frequency: data.get("frequency"),
          };
      const saving = revision;
      button.disabled = true;
      setStatus(status, "Saving…", "info");
      try {
        const res = await fetch(profile ? PROFILE_URL : NOTIF_URL, {
          method: "PATCH",
          headers: bearer(current),
          body: JSON.stringify(payload),
        });
        if (res.status === 401) {
          location.href = LOGIN_PATH;
          return;
        }
        if (!res.ok) {
          const out = (await res.json().catch(() => null)) as { error?: string } | null;
          setStatus(status, out?.error || "Could not save. Please try again.", "err");
        } else if (saving === revision) {
          setStatus(status, profile ? "Profile saved." : "Preferences saved.", "ok");
        }
      } catch {
        setStatus(status, "Network error. Please try again.", "err");
      } finally {
        button.disabled = false;
      }
    });
  }

  void loadProfile(token).catch(() =>
    setLoadError("profile-loading", "Could not read your profile. Reload to retry."),
  );
  void loadNotifications(token).catch(() =>
    setLoadError("notif-loading", "Could not read preferences. Reload to retry."),
  );
}

init();
