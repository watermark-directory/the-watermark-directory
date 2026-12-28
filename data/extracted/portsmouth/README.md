# Portsmouth · Green Twp (portsmouth) — extractions

Per-site extraction tree for the Portsmouth · Green Twp watershed point (basin: little-scioto-tygarts), scaffolded empty by `watermark onboard portsmouth` (#326). It holds **reviewed** artifacts, not connector outputs: the data-center activity register (`data-centers.md`), the onboarding review gate (`ONBOARDING.md`, written once by `onboard` and then checked off by hand), and structured extractions from this site's source documents as they land. Nothing here is fabricated; every figure is cited to its source or marked `[open]`.

## Source

- `data-centers.md` — a hand-maintained register from the data-center-sweep method: public records and press, cited by URL and tagged `[verified]`/`[reference]`/`[inference]`/`[open]` under the evidentiary discipline.
- Structured extractions — the ingest→extract corpus pipeline over source documents filed under `data/documents/**/portsmouth/`, mirroring their collection.

## Known gaps & caveats

- **Review every value against its cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- Press and tracker items are leads (`[reference]`), never findings, until the instrument itself is read.

## Update

Not regenerable by `onboard`. Edit the register by hand when a new record is read: re-check each entry against its source, move the status date, and keep the tags honest. Extractions are re-run from their source documents with `watermark extract` and reviewed like any extraction.
