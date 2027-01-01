/**
 * MyStories (#1096) — a reader's account view of their own Stories, surfaced under the site chrome
 * ("Your stories"). Owner-scoped by construction (`GET /api/stories` returns only the caller's), so
 * this never lists anyone else's. Lists by status with edit / share / delete and an honest empty
 * state; `?preview` renders a bundled sample so the design shows without auth.
 *
 * Chain of custody framing carried through: a reader's prose is plainly theirs; every cited record
 * keeps its own source + evidence tag and is never forked here.
 */
import { useEffect, useState } from "react";
import { currentUser } from "@watermark/viz/auth";
import { type StorySummary, deleteStory, listStories } from "./client";
import { withBase } from "@watermark/core/base";

const base = { catalog_version: "", published_at: null, created_at: "", stale: false };
const PREVIEW: StorySummary[] = [
  {
    ...base,
    id: "draft-1",
    site: "lima",
    slug: "whos-paying",
    title: "Who's actually paying for water here?",
    dek: "",
    status: "draft",
    share_id: null,
    updated_at: new Date().toISOString(),
  },
  {
    ...base,
    id: "pub-1",
    site: "lima",
    slug: "parcels-nobody-named",
    title: "The parcels nobody named",
    dek: "",
    status: "published",
    share_id: "s7k2-9pxq",
    published_at: new Date(Date.now() - 5 * 86400000).toISOString(),
    // a cited record was renamed in the corpus — the author is nudged to re-check (#1099).
    stale: true,
    updated_at: new Date(Date.now() - 3 * 86400000).toISOString(),
  },
  {
    ...base,
    id: "draft-2",
    site: "lima",
    slug: "untitled",
    title: "",
    dek: "",
    status: "draft",
    share_id: null,
    updated_at: new Date(Date.now() - 14 * 86400000).toISOString(),
  },
];

export interface MyStoriesProps {
  siteSlug: string;
  sampleOnly: boolean;
  composeHref: string;
  readHref: string;
}

export default function MyStories({ siteSlug, sampleOnly, composeHref, readHref }: MyStoriesProps) {
  const [state, setState] = useState<{
    status: "loading" | "ready" | "error";
    stories?: StorySummary[];
    message?: string;
  }>({ status: "loading" });
  const [actionError, setActionError] = useState<string | null>(null);

  const preview = sampleOnly || new URLSearchParams(location.search).has("preview");
  const signedIn = Boolean(currentUser());
  useEffect(() => {
    let live = true;

    if (preview) {
      setState({ status: "ready", stories: PREVIEW });
      return;
    }
    if (!signedIn) {
      setState({ status: "error", message: "Sign in to see your stories." });
      return;
    }
    (async () => {
      const res = await listStories().catch(() => null);
      if (!live) return;
      if (res?.ok)
        setState({ status: "ready", stories: res.value.stories.filter((s) => s.site === siteSlug) });
      else
        setState({
          status: "error",
          message: res?.status === 503 ? "Stories aren't enabled yet." : "Couldn't load your stories.",
        });
    })();
    return () => {
      live = false;
    };
  }, [preview, siteSlug, signedIn]);

  async function onDelete(id: string) {
    if (!window.confirm("Delete this story? This can't be undone.")) return;
    setActionError(null);
    const res = await deleteStory(id).catch(() => null);
    // Optimistic removal only on success; on failure keep the story and surface the error (the same
    // kind of feedback the editor's save flow gives) rather than silently leaving the list unchanged.
    if (res?.ok) {
      setState((s) => ({ ...s, stories: (s.stories ?? []).filter((x) => x.id !== id) }));
    } else {
      setActionError(
        res?.status === 401 ? "Sign in to delete this story." : "Couldn't delete the story. Try again.",
      );
    }
  }

  const stories = state.stories ?? [];
  const editHref = (id: string) =>
    preview ? composeHref + "?preview=1" : composeHref + "?id=" + encodeURIComponent(id);
  return (
    <section className="story-library">
      <header>
        <div>
          <h1>Your stories</h1>
          <p>
            Connect public records with your own writing. Each citation keeps its source and evidence label.
          </p>
        </div>
        {!preview && signedIn && (
          <a className="story-action" href={composeHref}>
            New story →
          </a>
        )}
      </header>
      {preview && (
        <p className="story-note">
          Sample library · Explore the <a href={composeHref + "?preview=1"}>editor</a> or{" "}
          <a href={readHref + "?preview=editorial"}>editorial example</a> without saving changes.
        </p>
      )}
      {actionError && <p role="alert">{actionError}</p>}
      {state.status === "loading" && <p role="status">Loading stories…</p>}
      {state.status === "error" && (
        <div className="story-note">
          <p>{state.message}</p>
          {!signedIn && (
            <a
              className="story-action"
              href={withBase("/account/login") + "?next=" + encodeURIComponent(location.pathname)}
            >
              Sign in →
            </a>
          )}
        </div>
      )}
      {state.status === "ready" &&
        (stories.length ? (
          <ul className="story-list">
            {stories.map((story) => {
              const published = story.status === "published";
              const read = preview
                ? readHref + "?preview=reader"
                : readHref + "?id=" + encodeURIComponent(story.id);
              return (
                <li key={story.id}>
                  <div>
                    <div className="story-meta">
                      {published ? "Published" : "Draft"} · Updated {relDay(story.updated_at)}
                    </div>
                    <h2>
                      <a href={published ? read : editHref(story.id)}>{story.title || "Untitled draft"}</a>
                    </h2>
                    {story.dek && <p>{story.dek}</p>}
                    {story.stale && (
                      <p className="story-review">Check citations · A source changed in the archive.</p>
                    )}
                  </div>
                  <div className="story-links">
                    {preview ? (
                      <a href={published ? read : editHref(story.id)}>
                        {published ? "Read sample" : "Try editor"} →
                      </a>
                    ) : (
                      <>
                        <a href={editHref(story.id)}>Edit</a>
                        {published && story.share_id && (
                          <a href={readHref + "?share=" + encodeURIComponent(story.share_id)}>Share link ↗</a>
                        )}
                        <button type="button" onClick={() => onDelete(story.id)}>
                          Delete
                        </button>
                      </>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        ) : (
          <div className="story-note">
            <h2>Start your first story</h2>
            <p>Choose New story to write a draft and add sources from this site’s record.</p>
          </div>
        ))}
    </section>
  );
}

function relDay(iso: string): string {
  const then = Date.parse(iso);
  if (Number.isNaN(then)) return "recently";
  const days = Math.floor((Date.now() - then) / 86400000);
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 30) return `${days} days ago`;
  return new Date(then).toISOString().slice(0, 10);
}
