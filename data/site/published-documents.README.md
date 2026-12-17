# The public document publish policy

`published-documents.yaml` is the gate that decides which source documents the **public**
site serves. It governs both public surfaces:

- the **portal**: the `/api/doc` byte path, and the `published` flag on every catalog entry;
- the **web MCP corpus**: the `search_passages` index (`passages.ndjson`) and the document
  readers.

The in-app research agent and the yidam corpus mirror read the whole corpus regardless.

## The model: publish by default (2026-12-17)

**Every document is public.** There are three exceptions:

1. **A new document with detected citizen PII.** "New" means it has no entry at its current
   sha256 in [`pii-screen.yaml`](pii-screen.yaml). The screen
   (`watermark documents pii-screen`, `src/watermark/documents/pii_screen.py`) records `pii`
   and the document stays private.
2. **A new document nobody could read.** The screen records `unreadable`: the text layer was
   blank and OCR returned nothing, or it is audio, video or an archive. It stays private until a
   person reads it and records an `override`. An unread page is not a clean page; the Van Wert
   and Ottawa cases were both regex-clean scans that carried home addresses.
3. **A `withhold:` entry.** The manual opt-out. Today it holds only the two licence-limited
   (`redistributable: false`) files.

A document never screened at all is also private. The screen is what makes it eligible, so a
missing entry fails safe.

Everything in the corpus at the cutover is recorded `baseline` and published without a screen.
That includes the four documents formerly withheld for personal contact details. This was the
operator's decision: public records are not excluded for PII; only a **new** document is held
back, and only when PII is detected.

## What counts as citizen PII

A private individual's:

- Social Security number;
- date of birth;
- personal (free-mail) email;
- phone labelled cell, mobile, home or personal;
- a roster of home addresses (three or more non-institutional street addresses beside an
  Ohio/Indiana ZIP, or a `Name … Address … City … Zip` table).

A **name alone is not PII**: public records are made of names. Agency, firm and institutional
contact details are not flagged.

## Landing a new document

```sh
watermark documents manifest      # record the bytes in the vault
watermark documents pii-screen    # screen what is new (bytes must be hydrated)
watermark passages                # rebuild the search_passages index
watermark export                  # rebuild the bundles (portal + /published-documents.json)
```

`watermark documents pii-screen --check` runs in `mise run check` and in CI. It needs no bytes
and fails when any catalogued document is unscreened.

## Overriding the screen

The detectors are heuristics. To release a false positive, or to withhold something the screen
missed, add an `override` to the document's ledger entry. The generator preserves it for as long
as the bytes are unchanged:

```yaml
  some/collection/file.pdf:
    sha256: …
    result: pii
    override: { result: publish, by: <reviewer>, date: 2026-12-17, basis: false-positive-form-number }
```

## The discipline (still load-bearing)

Chain of custody holds: the source bytes are immutable and the store serves them verbatim. The
gate is **exposure control, not byte redaction**. The ledger records only page, detector and
count, never the matched text, so the record of a withhold does not republish what it withholds.

A `withhold` rel is `data/documents`-relative and collection-prefixed (`oepa/ottawa/…`). A rule
that matches nothing fails open, so verify a new entry against the built
`/published-documents.json`.

The previous default-deny model, its cleared boundaries and their per-boundary review notes are
in git history at commit `0e30e1c3`.
