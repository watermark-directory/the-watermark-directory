/**
 * BulletinBoard — the public community board for a site. Anyone can read the posts and add one; the
 * author's reply-to is private (never returned by the public read). Server-authoritative: a new post
 * appears only after the server accepts it (the list is re-fetched). Admin takedown lives server-side
 * (/api/admin/contacts). Turnstile renders only when a site key is configured.
 */
import { useEffect, useState } from "react";
import { type BulletinPost, listBulletin, submitBulletin } from "./client";
import { useTurnstile } from "./useTurnstile";

interface Props {
  site: string;
  turnstileSiteKey?: string;
}

export default function BulletinBoard({ site, turnstileSiteKey }: Props) {
  const [open, setOpen] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [revision, setRevision] = useState(0);
  const turnstile = useTurnstile(turnstileSiteKey);
  const [posts, setPosts] = useState<BulletinPost[] | null>();
  useEffect(() => {
    let live = true;
    setPosts(undefined);
    listBulletin(site)
      .then((r) => {
        if (live) setPosts(r.ok ? (r.value?.posts ?? null) : null);
      })
      .catch(() => {
        if (live) setPosts(null);
      });
    return () => {
      live = false;
    };
  }, [site, revision]);

  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fields = new FormData(e.currentTarget);
    setError("");
    setSending(true);
    const result = await submitBulletin({
      site,
      authorName: String(fields.get("authorName")),
      authorContact: String(fields.get("authorContact")),
      title: String(fields.get("title")),
      body: String(fields.get("body")),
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
    <section className="contact-board">
      <div className="directory-head">
        <h2>Community board</h2>
        {!open && (
          <button
            type="button"
            onClick={() => {
              setDone(false);
              setOpen(true);
            }}
          >
            Post a notice →
          </button>
        )}
      </div>
      {done && <p role="status">Your notice has been posted.</p>}
      {open && (
        <form onSubmit={submit}>
          <p>Your name, title and notice will be public. Leave private details out of your notice.</p>
          <label>
            Your name
            <input name="authorName" required maxLength={120} />
          </label>
          <label>
            Reply address (optional, private)
            <input name="authorContact" maxLength={254} />
          </label>
          <label>
            Title
            <input name="title" required maxLength={160} />
          </label>
          <label>
            Notice
            <textarea name="body" required maxLength={4000} rows={6} />
          </label>

          {turnstileSiteKey && <div ref={turnstile.ref} />}
          {error && <p role="alert">{error}</p>}
          <div className="contact-actions">
            <button type="submit" disabled={sending}>
              {sending ? "Sending…" : "Publish notice"}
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
      {posts === undefined ? (
        <p role="status">Loading notices…</p>
      ) : posts === null ? (
        <p>
          Notices unavailable.{" "}
          <button type="button" onClick={() => setRevision((n) => n + 1)}>
            Retry
          </button>
        </p>
      ) : posts.length === 0 ? (
        <p>No notices yet.</p>
      ) : (
        posts.map((post) => (
          <article key={post.id}>
            <h3>{post.title}</h3>
            <div className="contact-source">
              {post.author_name} · {post.created_at.slice(0, 10)}
            </div>
            <p>{post.body}</p>
          </article>
        ))
      )}
    </section>
  );
}
