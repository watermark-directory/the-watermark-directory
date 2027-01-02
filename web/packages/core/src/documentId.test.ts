import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it } from "vitest";
import {
  DOCUMENT_ID_LENGTH,
  DOCUMENT_ID_PINS,
  docPermalink,
  docPermalinkForRel,
  documentId,
  isDocumentId,
} from "./documentId";
import type { DocumentCollectionItem } from "./feeds";

const HERE = fileURLToPath(new URL(".", import.meta.url));

interface VectorFile {
  algorithm: string;
  vectors: Array<{ rel: string; id: string; note: string }>;
}
const GOLDEN = JSON.parse(
  readFileSync(resolve(HERE, "__fixtures__/document-id-vectors.json"), "utf-8"),
) as VectorFile;

/** Every rel in the committed Lima bundle — the corpus this scheme actually has to address. */
function limaRels(): string[] {
  const feed = JSON.parse(
    readFileSync(resolve(HERE, "../../../sites/lima/feeds/documents.json"), "utf-8"),
  ) as DocumentCollectionItem[];
  return feed.flatMap((c) => c.entries.map((e) => e.rel));
}

describe("documentId — golden vectors", () => {
  // THE parity guard. `tests/test_site_document_id.py` asserts this same file against the Python
  // transcription. A drift between the two runtimes doesn't raise anywhere — it silently 404s
  // every document citation — so if this fails, fix the implementation, never the fixture.
  it.each(GOLDEN.vectors)("$note", ({ rel, id }) => {
    expect(documentId(rel)).toBe(id);
  });

  it("covers the encodings that actually break cross-runtime hashes", () => {
    const notes = GOLDEN.vectors.map((v) => v.note).join(" ");
    expect(notes).toMatch(/2-byte UTF-8/);
    expect(notes).toMatch(/3-byte UTF-8/);
    expect(notes).toMatch(/4-byte UTF-8/); // JS iterates surrogate pairs; TextEncoder must flatten
  });
});

describe("documentId — shape", () => {
  it("is always DOCUMENT_ID_LENGTH characters of lower-case Crockford base32", () => {
    for (const rel of limaRels()) {
      expect(documentId(rel)).toMatch(/^[0-9a-hjkmnp-tv-z]{8}$/);
    }
  });

  it("excludes the ambiguous glyphs i, l, o and u", () => {
    const alphabet = new Set(limaRels().flatMap((rel) => [...documentId(rel)]));
    for (const forbidden of ["i", "l", "o", "u"]) {
      expect(alphabet.has(forbidden)).toBe(false);
    }
  });

  it("is deterministic", () => {
    expect(documentId("aedg/PRR-01-bundle.ocr.pdf")).toBe(documentId("aedg/PRR-01-bundle.ocr.pdf"));
  });

  it("takes the rel verbatim — case is significant, since the corpus never renames", () => {
    expect(documentId("A/B.pdf")).not.toBe(documentId("a/b.pdf"));
  });

  it("does not normalize away the characters that made the old routes fragile", () => {
    // Each of these is a real as-received shape; none may collapse onto another.
    const rels = ["a/b c.pdf", "a/b%20c.pdf", "a/b&c.pdf", "a/b#c.pdf", "a/bc.pdf"];
    expect(new Set(rels.map(documentId)).size).toBe(rels.length);
  });
});

describe("documentId — the corpus it has to address", () => {
  // 3,251 -> 3,254 (#2048): three H.B. 646 witness submissions added to
  // `legal/select-committee-2026/witnesses/`. They arrived inside an ADAMS COUNTY records
  // production but land in the LIMA bundle, and correctly so — `legal/` is network-global,
  // while the other 48 files of that production stay peer-scoped under `west-union/` and
  // `usace/west-union/` and are subtracted from the reference build's corpus scope.
  // 3,348 -> 3,350 (#2088): the two Bistrozzi eDocuments of the 2026-08-14 BOSC-1A sanitary PTI
  // Rev. 1 — `permits/bistrozzi-permits/4230060.pdf` (the issued DSWPTI-260597) and `4230068.pdf`
  // (its approved ePlan application). `permits/` is one of Lima's own prefixes, so they land here
  // directly. The same permit action served two MORE eDocs — `4230061` (23.95 MB site plan) and
  // `4230062` (14.45 MB sanitary plan & profile) — deliberately NOT committed on Git-LFS budget
  // and recorded by sha256 in `data/documents/permits/bistrozzi-permits/filename-map.yaml`.
  // Committing either moves this number again and SHOULD.
  it("mints a distinct handle for all 3,628 committed Lima rels", () => {
    const rels = limaRels();
    // 3,350 -> 3,362 (#2089): the twelve committed eDocuments of the 2DP00130 / APP285104563
    // indirect-discharge application package under `oepa/lima/`. The portal serves 23 rows; the
    // other eleven are exact or text-identical duplicates, pinned by sha256 in
    // `data/documents/oepa/lima/2dp00130-app285104563-manifest.yaml` rather than committed.
    // 3,362 -> 3,382 (City of Lima PRR, #1536): the twenty committed files of the City's first
    // public-records production, under `legal/prr-mandamus/prr-production-2026-08-{22,24}-lima/`.
    // `legal/` is network-global, so they reach the reference build. Twenty-two files were
    // DELIVERED: the issued permit and the July 2026 NOV are byte-identical to records the
    // corpus already holds from Ohio EPA and were not re-committed — both are pinned by sha256
    // under `cross_corpus_duplicates` in
    // `data/extracted/legal/prr-mandamus/bosc-prr-production-2026-08-lima.custody-manifest.yaml`.
    // 3,382 -> 3,394 (the §401 backfill): twelve documents from the two Project BOSC
    // water-quality certifications that the *BOSC* portal sweep listed in August and nobody had
    // fetched. The sweep named 18 rows; they are 12 distinct byte-streams, and the six duplicate
    // docids are recorded in the shelf's filename-map rather than committed twice.
    // 3,394 -> 3,396 (the Lima data-center moratorium): the City of Lima council AGENDA and PACKET
    // for the regular meeting of 2026-09-14, carrying Ordinance 198-26 at packet pp. 154-156. They
    // open a NEW `lima/council/` sub-collection — NOT `lima/meetings/`, which is the civic loader's
    // manifest-managed subtree for body slug `lima`, and which is fed by a route that has stopped
    // producing: the CivicPlus Agenda Center's City Council category ends at 2024-05-06 and the
    // live portal is PrimeGov.
    // 3,396 -> 3,397 (the American Township conditional-use permit): the Board of Zoning Appeals'
    // Case #BZA 2024-12 decision packet — Conditional Use Permit No. 103, the instrument that
    // permits the Project BOSC campus at 4110 N. Cole Street. It opens a NEW
    // `american-township/zoning/` sub-collection beside the civic loader's
    // `american-township/meetings/` trustee-minutes tree, because the BZA is a DIFFERENT BODY
    // whose minutes that manifest has never pulled — the corpus held the application and no
    // record of the decision. ONE file, not two: the 2018 warranty deed at pp. 11-14 is a second
    // INSTRUMENT inside the same PDF, extracted separately, not a second byte-stream.
    // Reviewed: 3,397 rels, 3,397 distinct rels, 3,397 distinct handles — the new handle is
    // `rfgm705j`. Checked as a set, not inferred from the delta.
    // 3,422 -> 3,424 (#2090): the two DEFERRED BOSC-1A plan sets are now committed —
    // `permits/bistrozzi-permits/4230061.pdf` (17 pp, plan sheets) and `4230062.pdf` (13 pp,
    // profiles, details and the temporary lift station). The vault retired the Git-LFS budget that
    // deferred them; the re-fetched bytes match the sha256 recorded at deferral. Committed, NOT
    // published — the shelf is default-deny and sheet 1A-C-0001 carries an R.C. 149.433 legend.
    // Reviewed: 3,424 rels, 3,424 distinct rels, 3,424 distinct handles — the new handles are
    // `dvdk7ns0` (4230061) and `n8yqfhra` (4230062). Checked as a set, not inferred from the delta.
    // 3,424 -> 3,425: the OCRF / SRC EvalMetrics "State of Ohio Data Centers 2026" report, shelved
    // `legal/datacenter-policy/`. A third-party study held to read and cite: committed, NOT published
    // (vault `redistributable: false`); an ordinary routable PDF.
    // Reviewed: 3,425 rels, 3,425 distinct rels, 3,425 distinct handles — the new handle is
    // `n0b6ad7n`. Checked as a set, not inferred from the delta.
    // 3,425 -> 3,426: Google LLC's initial comments in PUCO 26-1165-EL-PIP, shelved
    // `grid/puco-26-1165-el-pip/`. Reviewed: 3,426 rels, 3,426 distinct rels, 3,426 distinct
    // handles — the new handle is `azxa8pkm`. Checked as a set, not inferred from the delta.
    // 3,426 -> 3,431: five sources of the network incentive registers that reach the Lima bundle —
    // two Apollo Career Center board proceedings (`lima/apollo-career-center/`) and three Ohio Tax
    // Credit Authority minutes (`odd/tca/`). Committed, NOT published; ordinary routable PDFs.
    // Reviewed: 3,431 rels, 3,431 distinct rels, 3,431 distinct handles — the new handles are
    // `12emwx6e`, `3avybtjy`, `f5p6m0n3`, `ngj2ka35` and `tx2w8x4p`. Checked as a set.
    // 3,431 -> 3,430: Tilted Gate LLC's SOS registration is read as Portsmouth's record (its campus
    // holder), so the PDF left Lima's catalog with its extraction.
    // Lima adds 171 Ohio EPA PDFs after duplicate review (9 initial, 14 compliance, 148 historical).
    // Ten Lyka sources, including two distinct PJM posting paths with identical bytes.
    // Two statewide Ohio EPA stormwater lists have inventory entries with downloads withheld.
    expect(rels.length).toBe(3628); // a corpus change should surface here, not a silent collision
    const ids = new Set(rels.map(documentId));
    expect(ids.size).toBe(rels.length);
  });

  it("keeps ample headroom at 40 bits for the network's growth", () => {
    // 21 sites at Lima's scale is ~68k documents. Birthday collision probability at 2^40 is
    // ~n^2/2^41 — well under 1% there. If this corpus ever approaches 10^6, widen the handle
    // (and pin every existing id) rather than letting the first collision decide it.
    const ids = new Set(limaRels().map(documentId));
    expect(ids.size).toBeGreaterThan(3000);
    expect(DOCUMENT_ID_LENGTH * 5).toBe(40);
  });
});

describe("DOCUMENT_ID_PINS", () => {
  const pins = DOCUMENT_ID_PINS as Record<string, string>;
  afterEach(() => {
    for (const key of Object.keys(pins)) delete pins[key];
  });

  it("ships empty, so every handle is reproducible from the corpus alone", () => {
    expect(Object.keys(DOCUMENT_ID_PINS)).toHaveLength(0);
  });

  it("wins over the derivation, so a moved document keeps its cited handle", () => {
    const rel = "oepa/van-wert/moved.pdf";
    const derived = documentId(rel);
    pins[rel] = "zzzzzzzz";
    expect(documentId(rel)).toBe("zzzzzzzz");
    expect(documentId(rel)).not.toBe(derived);
  });

  it("does not leak onto a neighbouring rel", () => {
    pins["oepa/a.pdf"] = "zzzzzzzz";
    expect(documentId("oepa/b.pdf")).not.toBe("zzzzzzzz");
  });
});

describe("isDocumentId", () => {
  it("accepts a minted handle", () => {
    expect(isDocumentId(documentId("aedg/PRR-01-bundle.ocr.pdf"))).toBe(true);
  });

  it("rejects the wrong length", () => {
    expect(isDocumentId("abc")).toBe(false);
    expect(isDocumentId("abcdefghi")).toBe(false);
  });

  it("rejects the excluded glyphs and upper case", () => {
    for (const bad of ["iiiiiiii", "llllllll", "oooooooo", "uuuuuuuu", "ABCDEFGH"]) {
      expect(isDocumentId(bad)).toBe(false);
    }
  });

  it("rejects a path masquerading as a handle", () => {
    expect(isDocumentId("../../etc")).toBe(false);
    expect(isDocumentId("a/b.pdf")).toBe(false);
  });
});

describe("docPermalink", () => {
  it("is flat, collection-free, and carries no site base", () => {
    expect(docPermalink("7k3m9qpb")).toBe("/doc/7k3m9qpb/");
  });

  it("keeps every permalink at two segments, whatever the rel's depth", () => {
    const deepest = GOLDEN.vectors.find((v) => v.note.includes("deepest"));
    if (!deepest) throw new Error("the deep-rel vector is the point of this assertion");
    const path = docPermalinkForRel(deepest.rel);
    expect(path.split("/").filter(Boolean)).toHaveLength(2);
    // For scale: the rel it replaces is 12 segments, and rendered at 16 in the old route.
    expect(deepest.rel.split("/")).toHaveLength(12);
  });
});
