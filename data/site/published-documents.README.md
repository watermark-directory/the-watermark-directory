# The public document publish policy

`published-documents.yaml` is the gate that decides which source documents the **public**
site may serve (epic #274 / #280). It is the demand-side peer of `exhibits.yaml`: where
exhibits are a handful of curated downloads, this governs the whole `/api/doc` byte path.

The policy is **publishable-by-default within reviewed scope, withhold declaratively**: a
rel is public **iff** it falls inside a **cleared** boundary *and* is not on the
**withhold** denylist.

## The model: dev-full, public policy-gated

The object store (R2) holds the **entire** corpus, and in **dev / preview** the `/api/doc`
Function serves all of it so the viewer works on everything. On the **public** production
site, `/api/doc` serves a file **only** if this policy clears it. The same flag is carried
on every `DocumentItem.published` in the content bundle — and the build emits the resolved
public rel set to `/published-documents.json`, which the `/api/doc` Function reads — so the
catalog UI and the server-side gate always agree (both derive from this file).

## Cleared scope — the fail-safe eligibility gate

A boundary is cleared with the same three rule kinds; a rel *inside* a cleared boundary
publishes by default, so you no longer restate each file:

- **`collections:`** — whole `data/documents/<slug>` trees (matched on the first path
  segment).
- **`globs:`** — `fnmatch` patterns over the `data/documents` rel.
- **`documents:`** — exact rels.
- **Exhibits** (`exhibits.yaml`) are **auto-included** — they're already published
  downloads, so the existing links keep working without restating them here.

A file in **no** cleared boundary is **never** public — an unreviewed document stays
private by default. This is what keeps the flip safe: clearing is still a deliberate,
reviewed act; only the *within-boundary* default changed from opt-in to opt-out.

## Withhold — the declarative opt-out

The `withhold:` block carves specific rels back out of the cleared scope. It accepts the
same three rule kinds (mapping form: `collections` / `globs` / `documents`) or a bare list
of exact rels as shorthand. **Withhold wins over everything, including the auto-included
exhibits** — so it is the authoritative way to keep one file (a CBI page, a PII-bearing
recorded instrument, a captured page that turned out to carry a live secret) off the public
surface without un-clearing its whole boundary. Record the reason with each withhold entry,
as with a clear.

## Redacted copies: publish a page without what is on it

When one part of a document can't be published and the rest is worth publishing, declare a
redacted copy in [`redactions.yaml`](redactions.yaml) instead of only withholding the file:

- **The entry withholds its source**, ahead of any clearance or exhibit, with no `withhold` rule
  needed. A malformed manifest stops the export, because skipping it would publish the original.
- **`watermark documents redact` makes the copy** in a `<dir>-redacted/` sibling. Each redacted
  page becomes a flat image with the areas painted out and a printed notice below it. The original
  page is not in the file. Every other page is carried over and checked to render the same.
- **Look at every redacted page** before you record the copy's hash. The tool proves that the boxes
  are black. It cannot know whether they cover the right thing.
- **The copy still goes through the cleared scope above**, and the site labels it as ours.
- `watermark documents redact --check` verifies the committed entries against the vault record.

## The discipline (load-bearing)

Chain of custody holds: the source bytes are immutable and the store serves them
verbatim. The public gate is **not** byte redaction — it is *exposure control* (a redacted copy is
a separate file, never an edit to the source). A boundary
is cleared in this file **only after a completed
[document publication review](../../docs/legal/document-publication-review.md)** (#281)
has confirmed the source and redistribution rights and isolated high-risk exceptions.
Ordinary public-record names, signatures and meeting-minute addresses need no individual
sign-off. Run `uv run watermark documents review-exceptions --base origin/main` before
pushing a batch. Keep existing withholds until a specific decision replaces them. **Every cleared boundary must be traceable to that review** — record
the reviewer + date with the entry. Because clearing now publishes a whole boundary by
default, the review is a review of the **boundary**, not one file: clear a `collection` or
`glob` only when you're satisfied every file it covers (including files that land in it
later) is safe, and reach for `withhold` the moment one is not. Captured third-party web
evidence may embed secrets/tokens — that is *evidence*, not a leak to redact (see the root
`CLAUDE.md`); the policy (a `withhold` rule, not deletion) is how such a document is kept
off the public surface.

**Clearing a file does not upload it.** The public download also needs the bytes in the site's own
bucket, which the artifact vault does not fill. Run `watermark objectstore sync --target remote
--paths-from list.txt` for the files you cleared, before the deploy that publishes them. See
[Clearing a document is not enough](../../docs/object-store.md#clearing-a-document-is-not-enough-upload-it-here-too).

When in doubt, leave it out: an uncleared file is never public, and dev/preview still serve
it.
