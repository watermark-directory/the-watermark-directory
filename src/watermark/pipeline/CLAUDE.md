# CLAUDE.md — `watermark.pipeline`

The ingest → extract → analyze stages plus the cross-document layers. Defers to the
root [`CLAUDE.md`](../../../CLAUDE.md).

- **Stages:** `ingest.py` (inventory `data/documents`, no parsing) → `extract.py`
  (hybrid vision read → Pydantic `Estimate`) → `analyze.py` (deterministic
  `reconcile` **and** the agentic `research_question`).
- **`extract.py` dispatches by document `kind`** (`opc` today) via `EXTRACTORS`, and
  within OPC by **`Profile`** (`watermark.profiles`). Keep it contractor-agnostic: section
  taxonomy and markup rate come from the data/profile — **don't add fixed section
  fields**. Add a contractor by registering a `Profile`, not by editing models here.
- **`analyze.reconcile_*` is format-agnostic** (line item → subtotal → total, markup
  convention from the profile). The legacy `reconcile`/`OPCSummary` path (25%
  convention) still covers the assembled summary artifact — leave it intact.
- `corpus.py`, `entities.py`, `timeline.py`, `hydrology.py` build the cross-document
  layers the site/agent read. They consume **committed `data/extracted/**` +
  `data/reference/**`** — never re-read raw documents or fabricate links.
- **A per-site builder takes `Settings`; it must not call `get_settings()` for the active
  profile.** `get_settings()` is `lru_cache`d on the process-global site, and an export is
  routinely handed a *different* one (`export_bundle(Settings(site=…))` — how the whole test
  suite builds peer bundles). `build_timeline` read its corridor vocabulary that way and
  filtered a peer's own meeting indices through the default site's subjects (#2025); the
  `settings or get_settings()` idiom used everywhere else is the fix. Passing `scope` alone
  is not enough — scope picks the files, the profile picks what they're read *for*.
- Figures come from the image, never the garbled OCR digits.

## The extract stage

Moved from the root `CLAUDE.md`.

The extract stage is **implemented as a hybrid, profile-driven read**
(`watermark.pipeline.extract`): OCR text layer (pypdf, hint only) + 300 DPI render
(pypdfium2) → resolve a format `Profile` (`watermark.profiles`, auto-detected from the
OCR text or `--profile`) → forced-tool-use vision extraction
(`watermark.agent.extractor.StructuredExtractor`) → Pydantic-validated, contractor-
agnostic `Estimate` (dynamic `sections` + `markups`) with provenance
(`PageExtraction`). The OCR text layer is badly garbled (e.g. `$109,307.69` →
`$108.307.89`); **never trust its digits — figures come from the image.**

**Generality (important):** the extract entrypoint is not tied to one contractor.
`extract_page(doc, i, kind="opc", profile="auto", detail=...)` dispatches by
document kind, and within OPC by `Profile` (Tetra Tech is profile #1; `generic`
is the fallback). The `Estimate` model and `analyze.reconcile_estimate` are
format-agnostic — section taxonomy and markup rate come from the data/profile,
**not hardcoded**. Add a contractor by registering a `Profile`; don't add fixed
section fields. `watermark extract --detail` adds per-section `LineItem`s (rolled up
by `reconcile_estimate`). `Number` (`models._coerce_number_keep`) preserves
int-vs-float for quantities/rates and tolerates the `~` marker. `watermark reconcile`
(legacy `OPCSummary`, 25% convention) still covers the assembled summary artifact.

## What produced an extraction, and re-running one

Decided 2026-12-24 (#2469): **a reviewed extraction may be re-run under a newer model.** It is
not final once reviewed. Three rules follow, and the first two are enforced.

**Every new extraction says what produced it.** The extract stage writes a `producer` block on
`PageExtraction` and `DocExtraction`: `model` (the id the request asked for), `run_on` (the UTC
date), and `response_model` where the API's response named a different id. An extraction with
no producer is **refused at the write** (`save_extraction` / `save_doc_extraction`).

- The producer is what the extractor was given. **Never fill one in from
  `Settings.extract_model`**: the configured default is what would have been asked for, not a
  record of what was.
- **A session that reads the pages itself** and writes the render envelope by hand, instead
  of going through `watermark extract`, records itself: its own model id and the date. A read
  with no model in it has no producer to record and does not wear a render envelope
  (`TranscribedExtraction` and `ManualReadExtraction` carry no render receipt).

**What was committed before is marked unrecorded, with nothing invented.**
`data/producer-unrecorded.yaml` lists the 270 render extractions that predate the field. No
model id is attached to any of them. Some were never model output and say so in a `method` or
`read_method` key, which stands as written. **The list only shrinks, and nothing regenerates
it.** An entry leaves when its file is re-run or removed, and `UNRECORDED_CEILING`
(`producers.py`) is lowered to match. `watermark corpus producers --check` and
`tests/test_producers.py` hold both directions: a new file with no producer fails, and so does
an entry left behind.

**The re-run rule.**

- A re-run is a new extraction and goes through review like any other. **It never silently
  replaces a reviewed file.** `watermark extract --write` overwrites in place, so the re-run
  lands as its own change, and **the diff against the reviewed version is the thing
  reviewed**. Do not fold a re-run into other work.
- Where a reviewed file was corrected by hand, the re-run will show that correction as a
  difference. The correction stands unless the source says otherwise. Figures come from the
  image.
- Registers, ledgers, watches, filename maps and declared transcriptions are hand-authored.
  They are not model output and are never re-run.
- **Two things trigger a re-run, and nothing else does.** A retirement date announced for a
  model that committed extractions name as their producer (or for the pinned
  `extract_model`), which also means moving the pin. Or a measured gain on the reference
  target: a candidate model's read of the pages behind
  `data/extracted/aedg/roundabouts.*.opc.yaml` differs from the reviewed files in fewer
  places than the current model's does, counted, with the counts in the change. A newer
  model existing is not a trigger.
- A defect found in one extraction is fixed the way it always was. That is a correction, not
  a re-run, and needs no trigger.
