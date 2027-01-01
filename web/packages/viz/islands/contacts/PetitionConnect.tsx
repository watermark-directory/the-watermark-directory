/**
 * PetitionConnect — the "connect me with this petitioner" affordance on a contact card. The platform's
 * job here is to CONNECT a potential signer with the petitioner, not to warehouse a signature: the
 * reader leaves a private routing email (+ an optional public display name and note), and it lands on
 * the petitioner's hand-off queue. The public surface is only a running count + the opt-in names.
 *
 * Public (no account). Server-authoritative: the count shown is the server's tally, refreshed after a
 * successful submit. Turnstile is rendered only when a site key is configured (the server enforces it
 * only when its secret is set), so the widget is absent in the dark-launch state.
 */
import { useEffect, useState } from "react";
import { type ConnectTally, getConnectTally, submitConnect } from "./client";
import { useTurnstile } from "./useTurnstile";

interface Props {
  site: string;
  contactId: string;
  contactName: string;
  turnstileSiteKey?: string;
}

export default function PetitionConnect({ site, contactId, contactName, turnstileSiteKey }: Props) {
  const [open, setOpen] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [revision, setRevision] = useState(0);
  const turnstile = useTurnstile(turnstileSiteKey);
  const [tally, setTally] = useState<ConnectTally | null>();
  useEffect(() => {
    let live = true;
    setTally(undefined);
    getConnectTally(site, contactId)
      .then((r) => {
        if (live) setTally(r.ok ? r.value : null);
      })
      .catch(() => {
        if (live) setTally(null);
      });
    return () => {
      live = false;
    };
  }, [site, contactId, revision]);

  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fields = new FormData(e.currentTarget);
    setError("");
    setSending(true);
    const result = await submitConnect({
      site,
      contactId,
      email: String(fields.get("email")),
      message: String(fields.get("message")),
      displayName: String(fields.get("displayName")),
      turnstileToken: turnstile.token,
    }).catch(() => null);
    setSending(false);
    if (result?.ok && result.value) {
      setDone(true);
      setOpen(false);
      setRevision((n) => n + 1);
    } else {
      setError(
        (result && !result.ok && result.error) ||
          "We couldn’t confirm your submission. Check your connection and try again.",
      );
      turnstile.reset();
    }
  };
  return (
    <div className="contact-connect">
      {tally === undefined ? (
        <p role="status">Loading connections…</p>
      ) : tally === null ? (
        <p>
          Connections unavailable.{" "}
          <button type="button" onClick={() => setRevision((n) => n + 1)}>
            Retry
          </button>
        </p>
      ) : (
        <p>
          {tally.count} {tally.count === 1 ? "person wants" : "people want"} to connect
          {tally.names.length > 0 && (
            <>
              {" "}
              · {tally.names.slice(0, 6).join(" · ")}
              {tally.names.length > 6 && " …"}
            </>
          )}
        </p>
      )}
      {done ? (
        <p role="status">Request received. We’ll pass your interest on to {contactName}.</p>
      ) : (
        !open && (
          <button type="button" onClick={() => setOpen(true)}>
            Connect with {contactName} →
          </button>
        )
      )}
      {open && (
        <form onSubmit={submit}>
          <p>
            We’ll share your email and note with {contactName}. Only the count and any display name you choose
            are public.
          </p>
          <label>
            Email
            <input name="email" required type="email" maxLength={254} />
          </label>
          <label>
            Display name (optional, public)
            <input name="displayName" maxLength={120} />
          </label>
          <label>
            Private note (optional)
            <textarea name="message" maxLength={1000} rows={4} />
          </label>

          {turnstileSiteKey && <div ref={turnstile.ref} />}
          {error && <p role="alert">{error}</p>}
          <div className="contact-actions">
            <button type="submit" disabled={sending}>
              {sending ? "Sending…" : "Send request"}
            </button>
            <button
              type="button"
              disabled={sending}
              onClick={() => {
                setOpen(false);
                setError("");
              }}
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
