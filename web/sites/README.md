# `sites/` — the offline per-site content bundles (generated)

Each subdirectory is one network site's **content bundle**: a lean `watermark export` for every
registered site in `watermark.sites.SITES`. It is what the web gate builds and tests against, so
the Astro build, the vitest suite and the `dist/` guards never shell out to Python per site. The
frontend resolves a site's bundle by registry slug (`bundleDir(slug)` in
`packages/core/src/bundle.ts`), so the directories are keyed the same way:

```
sites/
  README.md             # this file — the only tracked thing here
  lima/                 # the Lima reference site (WATERMARK_SITE default)
    manifest.json
    feeds/**
  fort-wayne/
  van-wert/
  …                     # one dir per slug in watermark.sites.SITES
```

**Everything but this README is generated and git-ignored.** Do not commit a bundle, and do not
hand-edit one: the next build replaces it.

## Building them

```
mise run //web:bundles                        # the whole network — a few seconds
uv run watermark export --offline --all       # the same thing, spelled out
uv run watermark --site <slug> export --offline   # one site
```

`mise run //web:check` runs `bundles` first, every time, so the gate always reads a tree it
just built. A bare `pnpm test` reads whatever is here; on a fresh checkout it stops with the
command above instead of failing file by file. After changing `data/**` or the exporter,
rebuild before trusting a bare `pnpm test` or `pnpm run build`.

Each export lands in a temp dir and replaces `sites/<slug>/` only once it has succeeded, so a
failed run leaves the previous bundle intact, and a feed the exporter no longer produces is
retired rather than left behind.

## How the offline build finds these

`//web:check` sets `WATERMARK_BUNDLE_DIR=sites` (and `WATERMARK_SKIP_EXPORT=1`), so `bundle.ts`
resolves `sites/<slug>/` instead of running the per-site Vite export. It is an explicit opt-in,
not a silent fallback, and it is exclusive: with the override set, a real bundle at
`../data/site/bundles/<slug>/` is not consulted.

CI builds the tree once in the `bundles` job and hands it to the two frontend jobs as an
artifact, so those stay pure Node.

## What "lean" means

An offline bundle is a raw export minus two things:

- **No `schemas/`** — the site-agnostic JSON Schemas live once at `data/site/bundle/schemas/`,
  and the frontend never reads a per-site copy.
- **No embedding vectors** — exported with embeddings skipped, so no ~80 MB model is downloaded.
  `ask-embeddings.json` and `passage-embeddings.ndjson` are still emitted, empty, so the feed set
  is the one production has; hybrid retrieval degrades to BM25-only over these bundles.

Everything else — the `passages` index included, for every site that publishes documents — is
what a deploy of the same commit would publish.

## Why this tree is not committed

It was, from when one Lima export took ~50 s and the network ~13 min. A committed build artifact
is recomputed by nothing, so it lagged the corpus silently — three times inside epic #1265 alone
— and keeping it honest took a byte-for-byte drift gate on every data PR (#2165), a weekly
re-export workflow (#2025), an exemption for `corpus-index.updated` (a git date the merge itself
rewrites, so no pre-merge export could carry the right value), and a re-export in roughly three
of every four commits.

The exporter now reads YAML through libyaml and the whole network exports in well under a
minute. A tree that is rebuilt cannot drift, so all of that machinery is gone.

Nothing here was ever a record. Production has always deployed from a fresh export
(`.github/workflows/pages.yml`), never from this directory, and every byte reproduces from the
commit. Older notes under `data/extracted/**` that cite `web/sites/<slug>/manifest.json` are
dated observations of a tree that was committed at the time; the same file is in git history at
that date, and `watermark --site <slug> export --offline` rebuilds it from any commit.
