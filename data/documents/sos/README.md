# Ohio Secretary of State business filings (original records)

**Collection:** `sos/` · immutable source evidence

Ohio Secretary of State **business-entity filings**: domestic formation, foreign
qualification, statutory-agent appointment or change, name change, merger, and
dissolution. These are the filings that tie a single-purpose LLC to its registered agent,
its formation date, and its home jurisdiction (see the [SOS concept](../../concepts/sos.md)).
The SOS **Elections** division is a different office and is out of scope here (#1430).

Raw bytes are never edited. Structured reads live in the mirrored
`data/extracted/sos/` as `*.sos.yaml` (`watermark extract --kind sos`
→ `watermark.models.SosExtraction`). The corpus loader routes them to `corpus.filings` and on
into the entity graph and the `entities` / `relationships` feeds.

## Route

The route and the operator runbook are [`docs/sos-runbook.md`](../../../docs/sos-runbook.md)
(#1951). Scripted clients get **HTTP 403** from `businesssearch.ohiosos.gov`, and
`businesssearch.ohiosos.com` no longer resolves. That makes the search a verified negative
**route**, not a verified absence. A registration nobody could search for is *unsearched*, never
*missing*. A person in a browser gets through, so every pull is a hand session.

Every entity awaiting a pull is listed in [`pull-manifest.yaml`](pull-manifest.yaml) (#1953);
`watermark documents sos-manifest` counts them, and `--check` fails on an unresolved SOS line
anywhere in the record that the manifest does not cite.

## Layout — the site subdirectory is the attribution

```text
sos/<site-slug>/<entity-slug>-sos-<doc_id>.pdf
```

- **`<site-slug>`** is a registered site in `watermark.sites.SITES` (`van-wert`, `urbana`,
  `bowling-green`, …). It is the **only** thing that attributes a filing to a site. Since #1405
  a site's corpus scope is derived from its slug (`watermark.sites._eponymous_prefixes`), and
  the `*/<slug>` rule claims `sos/<slug>/` automatically, with no `corpus_relpaths` entry. The
  extract stage mirrors that segment (`pipeline/extract.py::_collection_dir`), so the
  extraction lands in `data/extracted/sos/<slug>/`. A filing shelved flat at `sos/` (or under
  any collection without a site segment) lands in **Lima's** reference record. That is the
  exact failure #1405 and #1505 fixed. Don't do it.
- **One shelf per filing.** A filing that matters to two sites is shelved once, under the site
  whose record first cites it, and cross-cited from the other. It is never duplicated.
  `data/corpus-attribution.yaml` is only for a source the *agency* misfiled, not for sharing.
- **Filename:** `<entity-slug>-sos-<doc_id>.pdf`. `<doc_id>` is the SOS's own 12-digit
  **DOC ID** (the `DOC ID ----> 202527204518` stamp on every page). It is the office's
  identifier, so it survives a re-pull, and two filings for one entity never collide. Keep
  the as-received name when the portal supplies one. Either way, the shelf's
  `filename-map.yaml` records the canonical name.
- **`filename-map.yaml`** (one per site shelf) carries a row per filing: `doc_id`, `filename`,
  `canonical`, `fetched_at` (ISO retrieval date), `sha256`, the route used, and a
  **content-verified** filing date read off the document itself. The filename and outside
  knowledge are never used for the date. A search that runs and finds nothing is committed
  there as a **dated negative**, not left as silence.

## The split convention (read this before you look for a filing)

Two earlier sets of SOS filings predate this collection and **stay where they are**. Moving
committed source bytes is a chain-of-custody action with no evidentiary benefit, and both sets
are already scoped correctly:

| Where | What | Scope |
|---|---|---|
| `permits/bistrozzi-permits/sos-<entity>-<filing-date>.pdf` | The three LLC filings received with the Lima pull (Tilted Gate, Magenta Capital, Bistrozzi Addition) | Magenta Capital and Bistrozzi Addition: Lima (reference build). **Tilted Gate: Portsmouth** |
| `legal/web-vendor-audit/vendor-records/<vendor>-sos-*.pdf` | Allen County web-vendor corporate records | Lima (reference build) |

Tilted Gate LLC is Portsmouth's campus holder (Project Dazzler), not a Lima entity, so its
registration is read as Portsmouth's record and not Lima's. The PDF stays where it was received.
The extraction's exact path, `permits/sos-tilted-gate-llc-2025-09-29.sos.yaml`, is listed in
Portsmouth's `corpus_relpaths`, which also takes it out of Lima's whole-tree scope. Lima's
register still names Tilted Gate as a sibling shell; that is a cross-citation, not a share.

Every **new** pull lands here under `sos/<slug>/`, Lima's included (`sos/lima/`). Lima reads
the whole tree minus its peers' prefixes, so `sos/lima/` reaches Lima exactly as the legacy
shelves do.

## Publication

The collection is **not** in the cleared scope of `data/site/published-documents.yaml`, so
its files are private by default. A site shelf is cleared by hand only after the redaction /
PII review (#280).

## Vault

PDFs are vaulted (`VAULTED_SUFFIXES`), not committed. After shelving, run
`watermark documents manifest` to write `data/documents/sos/vault.yaml`, and
`watermark documents hydrate` to restore bytes into a working tree.
