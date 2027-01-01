/**
 * StoryReader (#1097) — the page-level reader island: the Story's title chrome (owner eyebrow, title,
 * dek, byline) over the shared `StoryRenderer`. Both Story owners render through here — the only
 * difference is the eyebrow + byline note (a reader Story vs a site-authored one).
 *
 * Two modes:
 *  - **preview** (`preview="reader"|"editorial"`) — renders a bundled fixture Story with no store/auth,
 *    so the design renders full-fidelity in the static build and in review.
 *  - **live** — reads `?id=` from the URL, fetches the owner's Story (`GET /api/stories/:id`) and the
 *    render-catalog asset, and renders. Handles loading / not-enabled / sign-in / not-found honestly.
 */
import { useEffect, useState } from "react";
import { currentUser } from "@watermark/viz/auth";
import type { StoryDocument } from "@watermark/core/sdm";
import type { HydratedCatalog } from "@watermark/core/storyAtoms";
import {
  FIXTURE_CATALOG,
  FIXTURE_EDITORIAL_STORY,
  FIXTURE_READER_STORY,
} from "@watermark/core/storyAtoms.fixture";
import ReportControl from "./ReportControl";
import StoryRenderer from "./StoryRenderer";
import { getPublicStory, getStory, loadRenderCatalog } from "./client";
import { withBase } from "@watermark/core/base";

interface Loaded {
  ownerKind: "site" | "user";
  title: string;
  dek: string;
  author: string;
  updated: string;
  doc: StoryDocument;
  atoms: HydratedCatalog;
  /** A public (shared) read — shows the archive disclosure + a report control (#1098). */
  isPublic?: boolean;
  shareId?: string;
}

export interface StoryReaderProps {
  siteSlug: string;
  sampleOnly: boolean;
  /** Render a bundled fixture Story instead of fetching (design preview). */
  preview?: "reader" | "editorial";
  /** The per-site render-catalog asset URL (built via `withSite` on the page). */
  atomsUrl?: string;
}

export default function StoryReader({ preview, atomsUrl, sampleOnly, siteSlug }: StoryReaderProps) {
  const [state, setState] = useState<{
    status: "loading" | "ready" | "error";
    data?: Loaded;
    message?: string;
  }>({
    status: "loading",
  });

  useEffect(() => {
    let live = true;
    const params = new URLSearchParams(window.location.search);
    // `preview` can come from the prop (a dedicated preview page) or `?preview=` (the reader route).
    const mode = preview ?? (params.get("preview") as "reader" | "editorial" | null);
    if (mode || sampleOnly) {
      const fx = mode === "editorial" ? FIXTURE_EDITORIAL_STORY : FIXTURE_READER_STORY;
      setState({
        status: "ready",
        data: {
          ownerKind: fx.ownerKind,
          title: fx.title,
          dek: fx.dek,
          author: fx.author,
          updated: fx.updated,
          doc: fx.doc,
          atoms: FIXTURE_CATALOG,
        },
      });
      return;
    }
    // Public share read (#1098) — no auth; anyone with the `?share=` link may read a published story.
    const share = params.get("share");
    if (share) {
      (async () => {
        const [res, atoms] = await Promise.all([
          getPublicStory(share),
          loadRenderCatalog(atomsUrl ?? "/stories-atoms.json"),
        ]);
        if (!live) return;
        if (!res.ok) {
          setState({
            status: "error",
            message:
              res.status === 404
                ? "This story isn't shared, or has been taken down."
                : "Couldn't load this story.",
          });
          return;
        }
        if (atoms === null) {
          setState({
            status: "error",
            message: "Couldn't load this story's citations. Reload to try again.",
          });
          return;
        }
        const s = res.value.story;
        if (s.site !== siteSlug) {
          setState({
            status: "error",
            message: "This story belongs to another site. Check the original link.",
          });
          return;
        }
        setState({
          status: "ready",
          data: {
            ownerKind: "user",
            title: s.title,
            dek: s.dek,
            author: "A Watermark reader",
            updated: s.published_at ? `shared ${relTime(s.published_at)}` : "shared",
            doc: s.sdm,
            atoms,
            isPublic: true,
            shareId: share,
          },
        });
      })().catch(() => {
        if (live) setState({ status: "error", message: "Could not load this story. Reload to try again." });
      });
      return () => {
        live = false;
      };
    }

    const id = params.get("id");
    if (!id) {
      setState({ status: "error", message: "Open a story from your library or use a shared link." });
      return;
    }
    if (!currentUser()) {
      setState({ status: "error", message: "Sign in to read this story." });
      return;
    }
    (async () => {
      const [res, atoms] = await Promise.all([
        getStory(id),
        loadRenderCatalog(atomsUrl ?? "/stories-atoms.json"),
      ]);
      if (!live) return;
      if (!res.ok) {
        const msg =
          res.status === 404
            ? "This story doesn't exist, or isn't yours."
            : res.status === 503
              ? "Stories aren't enabled yet."
              : "Couldn't load this story.";
        setState({ status: "error", message: msg });
        return;
      }
      if (atoms === null) {
        // The Story loaded but its citations couldn't — don't render every atom as dangling.
        setState({ status: "error", message: "Couldn't load this story's citations. Reload to try again." });
        return;
      }
      const s = res.value.story;
      if (s.site !== siteSlug) {
        setState({
          status: "error",
          message: "This story belongs to another site. Check the original link.",
        });
        return;
      }
      setState({
        status: "ready",
        data: {
          ownerKind: "user",
          title: s.title,
          dek: s.dek,
          author: currentUser()?.email ?? "You",
          updated: `updated ${relTime(s.updated_at)}`,
          doc: s.sdm,
          atoms,
        },
      });
    })().catch(() => {
      if (live) setState({ status: "error", message: "Could not load this story. Reload to try again." });
    });
    return () => {
      live = false;
    };
  }, [preview, sampleOnly, atomsUrl, siteSlug]);

  if (state.status === "loading") return <Centered>Loading…</Centered>;
  if (state.status === "error" || !state.data)
    return (
      <Centered>
        <p>{state.message ?? "Could not load this story."}</p>
        {!currentUser() && new URLSearchParams(location.search).has("id") && (
          <a
            className="story-action"
            href={
              withBase("/account/login") + "?next=" + encodeURIComponent(location.pathname + location.search)
            }
          >
            Sign in →
          </a>
        )}
      </Centered>
    );

  const d = state.data;
  const isUser = d.ownerKind === "user";
  return (
    <article className="story-reading">
      <header>
        <div className="story-meta">
          {(sampleOnly || preview || new URLSearchParams(location.search).get("preview")) && "Sample · "}
          {isUser ? "Reader story" : "Editorial story"}
        </div>
        <h1>{d.title}</h1>
        {d.dek && <p>{d.dek}</p>}
        <div className="story-byline">
          <div>
            <strong>{d.author}</strong>
            <small>{d.updated}</small>
          </div>
          <p>
            {isUser
              ? "The author chose the sources and wrote the commentary. Evidence labels apply to the cited records."
              : "A guided reading of the public record by the Watermark team."}
          </p>
        </div>
      </header>
      <StoryRenderer doc={d.doc} atoms={d.atoms} />

      {d.isPublic && d.shareId && (
        <footer style={{ marginTop: 40, paddingTop: 20, borderTop: "1px solid var(--line-hair)" }}>
          <p
            style={{
              fontSize: 15,
              lineHeight: 1.55,
              color: "var(--ink-muted)",
              maxWidth: 620,
              margin: "0 0 14px",
            }}
          >
            The records cited here are drawn from the public archive and keep their own sources and evidence
            tags. The prose and the selection are this reader's own — a curated reading, not a statement of
            the record. Nothing here alters the underlying documents.
          </p>
          <ReportControl shareId={d.shareId} />
        </footer>
      )}
    </article>
  );
}

function Centered({ children }: { children: React.ReactNode }) {
  return (
    <div
      style={{
        maxWidth: 720,
        margin: "0 auto",
        padding: "60px 0",
        textAlign: "center",
        color: "var(--ink-muted)",
        fontSize: 14,
      }}
    >
      {children}
    </div>
  );
}

function relTime(iso: string): string {
  const then = Date.parse(iso);
  if (Number.isNaN(then)) return iso;
  const secs = Math.max(0, (Date.now() - then) / 1000);
  const day = 86400;
  if (secs < 3600) return "just now";
  if (secs < day) return `${Math.floor(secs / 3600)}h ago`;
  if (secs < day * 30) return `${Math.floor(secs / day)}d ago`;
  return new Date(then).toISOString().slice(0, 10);
}
