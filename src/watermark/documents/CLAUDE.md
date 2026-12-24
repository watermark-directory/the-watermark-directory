# CLAUDE.md — `watermark.documents`

Read-only source-document access. Defers to the root [`CLAUDE.md`](../../../CLAUDE.md).

- **Read-only.** Nothing here writes to `data/documents/**` (immutable evidence). The one
  writer in the corpus tree is `watermark.text_sidecars`, and it writes only into a `-text`
  sibling directory — never a source byte, never inside an as-received tree.
- `pdf.py` — two licence-clean backends: **pypdf** (BSD) for the OCR text layer
  (cheap structural hint; digits unreliable on degraded scans) and **pypdfium2**
  (PDFium) to render a page raster at a DPI for authoritative vision reading. Pages
  are **0-based**; printed `pdf_page == index + 1`.
- `odg.py` — OpenDocument Drawing (a zip of XML). Here the relationship inverts:
  **text leads, the preview thumbnail hints** (the scan hybrid is the opposite).
  Reads are deliberately CRC-tolerant — engineering exports can exceed 70 MB and
  ship a bad CRC on `content.xml`; salvage what decompresses rather than failing.
- `office.py` — the corpus' **native** Office/browser formats (#1757), split by whether the
  bytes are readable without an external converter. **Native** (`NATIVE_TEXT_SUFFIXES`:
  `.txt/.htm/.html/.docx/.xlsx`) are read here, in process, at index time — a `.docx` is its
  `<w:t>` runs (concatenated within a `<w:p>`, so no phantom spaces), an `.xlsx` is its cells
  tab-joined per sheet, an `.htm` is its markup with `<style>`/`<script>`/comments dropped first
  (Word's "web page" export is mostly MSO stylesheet). **Legacy binary** (`.doc/.dot/.xls/.rtf`)
  have no in-process reader and are served by the committed sidecars in
  `watermark.text_sidecars` — this module never produces one. Two cross-cutting rules: text is
  decoded **by evidence** (declared charset → BOM → strict UTF-8 → cp1252; a third of the
  sanitary production's `.txt`/`.htm` is cp1252, and guessing UTF-8 shreds it), and
  `detect_suffix` sniffs magic bytes for the extensionless files the corpus keeps as-received.
  An unreadable file returns `""` — a gap the caller reports, never an exception.
- `image.py` — raster scans (`.png/.jpg/.tif`) with **no text layer** (#703):
  decode + re-encode to PNG (the extractor pins `image/png`) and hand the single
  image straight to the vision model, no OCR hint. The document *kind* dispatch is
  unchanged — an image source flows through the same `extract_<kind>` as a PDF; it's
  an alternate *source format*, not a new kind (`_read_doc` branches on `is_image`).
- `vault.py` / `store.py` — the vault record and its store (epic #2141). `store.py` asks the R2
  store about every recorded address (`manifest --check --remote`) and pulls into the yidam
  cache (`watermark documents pull`). It writes **only** to the cache, hashing each object before
  it becomes reachable, and never writes under `data/documents/**`.
- New backends should stay permissively licensed (this is a proprietary project).

## The artifact vault

Moved from the root `CLAUDE.md`, whose Data discipline section keeps the rules for
`data/documents/**`.

- **The corpus bytes live in a yidam artifact vault** (epic #2141, RFC-0023): one content-addressed
  store, `.yidam/config.toml`'s lone `[vault.default]`, holding 3,662 files at 3,186 distinct
  addresses. The load-bearing equivalence is that **a Git-LFS oid IS the sha256 of the content**,
  so `data/*/*/vault.yaml` (`watermark documents manifest`) is derivable without materializing
  3.5 GiB — which is what lets the record be written and checked on an `lfs: false` checkout.
  `watermark documents pull` fills the local cache from the store and `watermark documents hydrate`
  restores bytes into the working tree. `pull` reads `vault.yaml`, not yidam's catalog:
  `yidam vault pull` is a silent no-op until `watermark corpus-mirror` has projected `.yidam/catalog/`
  (#2267). ⚠️ **A committed record does not prove the bytes were pushed.** #2267 found 14 recorded
  addresses the store lacked. After recording a new document, run
  `watermark documents manifest --check --remote`, which HEADs every address (not gated in CI).
  ⚠️ **BOSC declines `yidam vault materialize`, and this is the one upstream capability it
  refuses.** That command writes `.yidam/vault/<entry-slug>/<slug>-<hash8>.<ext-from-media_type>`,
  which is right for its question — give a person a real file to open — and wrong here, where the
  **filename is evidence**: three sources carry no extension and several carry upper-case ones
  because a received name is never "fixed". Measured on `cli/v0.8.0`, `1-12-26 minutes.docx`
  materialized as `multi-527ba1ba.bin`. So `hydrate` places files under their as-received names,
  and **refuses to overwrite anything that disagrees with the record** — a tool that settled a
  divergence by writing over it would destroy the evidence there was one.
  ⚠️ **`VAULTED_SUFFIXES` is the definition of what belongs in the vault, and `.gitattributes` is
  its second copy only until #2147 deletes those lines.** A test proves the two agree while git can
  still answer. `check` reads the filesystem *and* Git-LFS for the same reason: an LFS-only
  inventory does not degrade at the untrack, it **inverts** — `tracked - recorded` goes empty and
  the gate reports a clean corpus because nobody was asked.
