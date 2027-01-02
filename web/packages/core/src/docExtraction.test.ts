import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import {
  countExtracted,
  extractionIndex,
  extractionMark,
  extractionStatus,
  extractionStatusesIn,
  extractionSummary,
} from "./docExtraction";
import { docPermalinkForRel } from "./documentId";
import type { DocumentCollectionItem, DocumentEntry, RecordItem } from "./feeds";

const HERE = fileURLToPath(new URL(".", import.meta.url));

function limaFeed<T>(name: string): T {
  return JSON.parse(readFileSync(resolve(HERE, `../../../sites/lima/feeds/${name}.json`), "utf-8")) as T;
}

const record = (over: Partial<RecordItem> = {}): RecordItem =>
  ({
    rel: "permits/4132514.epa.yaml",
    group: "permits-epa",
    title: "PTI 4132514",
    source_doc_rel: "permits/4132514.pdf",
    ...over,
  }) as RecordItem;

const entry = (rel: string): DocumentEntry => ({ rel, name: rel.split("/").pop() }) as DocumentEntry;

describe("extractionIndex", () => {
  it("keys records by the document they were read from", () => {
    const index = extractionIndex([record()]);
    expect([...index.keys()]).toEqual(["permits/4132514.pdf"]);
    expect(index.get("permits/4132514.pdf")).toEqual([
      {
        rel: "permits/4132514.epa.yaml",
        group: "permits-epa",
        title: "PTI 4132514",
        href: "/record/records/permits-epa/permits-4132514-epa-yaml/",
        anchor: "permits-4132514-epa-yaml",
      },
    ]);
  });

  it("links a record to its anchor on the source's page when that page is built", () => {
    const routable = new Set(["permits/4132514.pdf"]);
    const refs = extractionIndex([record()], routable).get("permits/4132514.pdf") ?? [];
    expect(refs.map((r) => r.href)).toEqual([
      `${docPermalinkForRel("permits/4132514.pdf")}#permits-4132514-epa-yaml`,
    ]);
  });

  it("skips a record with no source document — a connector pull belongs to no file", () => {
    expect(extractionIndex([record({ source_doc_rel: null })]).size).toBe(0);
    expect(extractionIndex([record({ source_doc_rel: undefined })]).size).toBe(0);
  });

  it("collects every record read from the same document, in feed order", () => {
    const index = extractionIndex([
      record({ rel: "aedg/opc.a.yaml", source_doc_rel: "aedg/bundle.pdf" }),
      record({ rel: "aedg/opc.b.yaml", source_doc_rel: "aedg/bundle.pdf" }),
    ]);
    expect(index.get("aedg/bundle.pdf")?.map((r) => r.rel)).toEqual(["aedg/opc.a.yaml", "aedg/opc.b.yaml"]);
  });

  it("keeps a record on its own leaf when its source has no page — never a guessed link", () => {
    // No routable set given is the conservative default: every record on its leaf, which always
    // exists. A caller has to SAY a document page is built before anything links into one.
    const refs = extractionIndex([record()]).get("permits/4132514.pdf") ?? [];
    expect(refs.map((r) => r.href)).toEqual(["/record/records/permits-epa/permits-4132514-epa-yaml/"]);
  });
});

describe("extractionStatus / countExtracted / extractionStatusesIn", () => {
  const index = extractionIndex([record()]);
  const entries = [entry("permits/4132514.pdf"), entry("permits/unread.pdf")];

  it("classifies a document by whether the join names it", () => {
    expect(extractionStatus("permits/4132514.pdf", index)).toBe("extracted");
    expect(extractionStatus("permits/unread.pdf", index)).toBe("catalogued");
  });

  it("counts the extracted half of a listing", () => {
    expect(countExtracted(entries, index)).toBe(1);
    expect(countExtracted([], index)).toBe(0);
  });

  it("offers a facet only where both states are present", () => {
    expect(extractionStatusesIn(entries, index)).toEqual(["extracted", "catalogued"]);
    // `commissioners`: 995 files, none extracted — one option would select everything.
    expect(extractionStatusesIn([entry("commissioners/a.pdf")], index)).toEqual(["catalogued"]);
    expect(extractionStatusesIn([entry("permits/4132514.pdf")], index)).toEqual(["extracted"]);
    expect(extractionStatusesIn([], index)).toEqual([]);
  });
});

describe("extractionMark", () => {
  it("links a single extraction straight at its record", () => {
    const refs = extractionIndex([record()]).get("permits/4132514.pdf");
    expect(extractionMark("permits/4132514.pdf", refs)).toEqual({
      status: "extracted",
      label: "extracted",
      href: "/record/records/permits-epa/permits-4132514-epa-yaml/",
    });
  });

  it("sends a multi-record document to its reads section rather than picking one record", () => {
    const refs = extractionIndex([
      record({ rel: "aedg/opc.a.yaml", source_doc_rel: "aedg/bundle.pdf" }),
      record({ rel: "aedg/opc.b.yaml", source_doc_rel: "aedg/bundle.pdf" }),
    ]).get("aedg/bundle.pdf");
    const mark = extractionMark("aedg/bundle.pdf", refs);
    expect(mark.status).toBe("extracted");
    expect(mark.label).toBe("extracted · 2 records");
    expect(mark.href).toMatch(/^\/doc\/[0-9a-z]+\/#reads$/);
  });

  it("has nothing to open for a catalogued-only document", () => {
    expect(extractionMark("commissioners/a.pdf", undefined)).toEqual({
      status: "catalogued",
      label: "not extracted",
      href: null,
    });
    expect(extractionMark("commissioners/a.pdf", []).href).toBeNull();
  });
});

describe("extractionSummary", () => {
  it("reads as a ratio, grouped", () => {
    expect(extractionSummary(26, 35)).toBe("26 of 35 extracted");
    expect(extractionSummary(8, 1732)).toBe("8 of 1,732 extracted");
    expect(extractionSummary(0, 995)).toBe("0 of 995 extracted");
  });
});

// The acceptance assertion (#1898): the counts the landings print are the join, measured on the
// committed bundle. If a re-export moves them, this fails loudly rather than the site quietly
// reporting a stale rate — and the per-collection split IS the finding, so it is pinned per
// collection and not just in total.
describe("the join, against the committed Lima bundle", () => {
  const records = limaFeed<RecordItem[]>("records");
  const documents = limaFeed<DocumentCollectionItem[]>("documents");
  const index = extractionIndex(records);

  it("resolves every source document — no record cites a file outside the catalog", () => {
    const catalogued = new Set(documents.flatMap((c) => c.entries.map((e) => e.rel)));
    const dangling = [...index.keys()].filter((rel) => !catalogued.has(rel));
    expect(dangling).toEqual([]);
  });

  // 52 -> 68 at contract 2.1.0 (#1993). The classifier recognized 137 of 263 committed
  // extractions and missed 126; eight new genres publish 32 of them, and Lima holds most.
  // 3,251 -> 3,254 (#2048): three H.B. 646 witness submissions added to
  // `legal/select-committee-2026/witnesses/`. They arrived inside an ADAMS COUNTY records
  // production but land in the LIMA bundle, and correctly so — `legal/` is network-global,
  // while the other 48 files of that production stay peer-scoped under `west-union/` and
  // `usace/west-union/` and are subtracted from the reference build's corpus scope.
  // 3,254 -> 3,348 (#2072 follow-on): 93 `oepa/lima/edoc-*.pdf` — the enforcement, inspection and
  // permit-action tranche of the City of Lima WWTP's NPDES record on permit 2PE00000 — plus
  // `plans/4091285.pdf`. The portal pull resolved 261 documents and all were fetched, but the
  // repository had exceeded its Git-LFS budget, so 168 (1.35 GB of routine reports, monitoring and
  // application packages) were deliberately NOT committed; every deferred docid is recorded in
  // `data/research/oepa-portal-2pe00000-2026-08-22/manifest.yaml` and is re-fetchable. The comment
  // here said 3,516 for one release — the count as if all 261 had landed — while the assertion
  // below said 3,348. The assertion was right.
  // 68 -> 69 (#2075): `oepa/lima/edoc-412983.order.yaml`, the 2015 federal consent decree. The
  // first of the 93 to be read, and the first `order`-genre extraction Lima has.
  // 69 -> 85 (#2075 follow-on): the enforcement tranche — the 1994 DFFO, the 2005 U.S. EPA
  // administrative order, the 2016 NOV/ROV/incident-report burst, two City letters, the 2026 NOV,
  // and one misfiled Mansfield letter. Sixteen documents, all `order`.
  // 85 -> 115 (#2077): the 30 Ohio EPA inspection letters, under the `inspection` genre added for
  // them. They are 30 CAPTURES of 18 distinct inspections — the portal serves most of this plant's
  // inspections twice, once with a text layer and once as a scan — so the extracted COUNT is
  // captures, not inspections, and the twelve twin pairs are clustered in document-versions.yaml.
  // 115 -> 129 (#2078): the permit lifecycle — 2PE00000*MD/*ND/*OD/*PD across issued permits, draft
  // public notices and the 2023 fact sheet, plus seven permit ACTIONS and the 2022 renewal
  // application. Existing genres (`npdes`, `epa`); no contract change.
  // 129 -> 138 (#2079): the nine paragraph-33 semiannual progress reports, under the
  // `compliance-report` genre added for them. They are the decree's own measuring instrument.
  // 138 -> 155 (#2080): the tranche completes — 15 correspondence items, a mercury variance
  // application, three engineering drawings/reports, and City Ordinance 155-13 (hand-authored;
  // `resolution` has no extractor). Every Lima WWTP document that CAN be extracted now is.
  // ⚠️ 155 -> 153 (#2085), AND THE TWO ARE NOT UNREAD. Both are still committed, still extracted,
  // still catalogued; they are simply not LIMA's. Ohio EPA's portal indexes by permit, and the
  // 2PE00000 sweep returned two other facilities' records — a Mansfield WWTP letter carrying
  // Lima's permit number in its own reference block (`edoc-3063821`) and a Henry County spill
  // report naming no permit at all (`edoc-3296496`). `data/extracted` mirrors an immutable
  // `data/documents`, so neither byte moved: `data/corpus-attribution.yaml` re-attributes them at
  // the read layer, the letter into Mansfield's corpus scope and the IPIR into no registered
  // site's. This denominator counts what LIMA's bundle publishes, so it falls by two — a
  // correction, not a regression. The percentage is unchanged at 4.6%.
  // 3,348 -> 3,350 and 153 -> 154 (#2088): the two Bistrozzi eDocuments of the BOSC-1A sanitary
  // PTI Rev. 1. ⚠️ THE DENOMINATOR GAINS TWO AND THE NUMERATOR ONLY ONE, and that asymmetry is
  // real rather than a missed extraction — see the `counts.permits` note below. Two further eDocs
  // of the same permit action (`4230061`, `4230062`) are deliberately NOT committed on Git-LFS
  // budget and are recorded by sha256 in the shelf's `filename-map.yaml`.
  // 3,350 -> 3,362 and 154 -> 155 (#2089): the twelve eDocuments of the 2DP00130 / APP285104563
  // indirect-discharge application package (BISTROZZI LLC / "Project BOSC" to the American-Bath
  // POTW), shelved under `oepa/lima/`. ⚠️ THE PORTAL SERVES 23 ROWS AND THE DENOMINATOR MOVES BY
  // TWELVE: the package is the same bundle filed three times and resolves to 16 distinct
  // documents, of which eleven are exact byte-duplicates (7) or text-identical re-submissions
  // whose PDF bytes differ (4). All 23 docids are accounted for by sha256 in
  // `data/documents/oepa/lima/2dp00130-app285104563-manifest.yaml` — complete coverage, not a
  // deferral. ⚠️ THE NUMERATOR MOVES BY ONE, AND THAT IS A DECISION RATHER THAN A GAP: only the
  // application form has a fitting genre (`npdes`). The two sampling reports were read and left
  // UNEXTRACTED because no genre fits an Indirect Discharge Permit Sampling Report and their
  // Group A results table is blank, so a model fitted to them would bake in the wrong shape; the
  // four vendor SDSs, two lab certificates, flow schematic and site-plan exhibit are not agency
  // instruments and have no genre either. Their content lives in the reviewed artifact
  // `data/extracted/oepa/lima/2dp00130-surrogate-characterization.yaml`, which is deliberately
  // shaped so `corpus._classify` DECLINES it — it is a reading, not a record, and must never
  // count here.
  it("extracts 185 of 3,628 documents — 5.1% of the corpus", () => {
    const entries = documents.flatMap((c) => c.entries);
    // 3,362 -> 3,382 (City of Lima PRR, #1536): the twenty committed files of the City's first
    // public-records production, under `legal/prr-mandamus/prr-production-2026-08-{22,24}-lima/`.
    // Twenty-two were DELIVERED; the issued permit and the July 2026 NOV are byte-identical to
    // records already held from Ohio EPA and were not re-committed (pinned by sha256 in the
    // production's custody manifest).
    // The extracted count is UNCHANGED at 155, and honestly so: the join is per-`rel`, and the
    // City-of-Lima production's five extractions are production-level (a bench series, a
    // notification pair, an application, a letter series, an agreement) rather than one artifact
    // per source file. Those twenty documents are read and analysed; they are not per-document
    // joined, so they raise the denominator only.
    // 155 -> 157: two reads of documents the corpus already held. `maumee-tmdl/Appendix-4` (the
    // Maumee TMDL's individual NPDES wasteload allocations, extracted for Lima's own rows — it was
    // already read for FINDLAY's, but Findlay's artifact is outside Lima's scope) and
    // `oepa/lima/edoc-4116228.pdf` (the county Sanitary Engineer's discharge authorization).
    // 157 -> 158 (the §401 backfill): `permits/bosc-401-certifications.epa.yaml`, the read of the
    // two Project BOSC water-quality certifications. ⚠️ ONE extraction against TWELVE new
    // documents — it is a permit-sequence read across both certifications, not one artifact per
    // exhibit, so it joins on the withdrawal email alone and the other eleven raise only the
    // denominator. That is why the corpus moves by 12 and the numerator by 1.
    // ⚠️ The denominator does NOT move for the eleven text sidecars added under
    // `lima/meetings-text/` and `lacrpc/meetings-text/`: a `-text` tree is derived content and
    // `watermark.site.documents` excludes it by `in_sidecar_tree`.
    // 3,382 -> 3,394 (the §401 backfill): twelve documents from the two Project BOSC water-quality
    // certifications that the *BOSC* portal sweep listed in August and nobody had fetched. The
    // sweep named 18 rows; they are 12 distinct byte-streams, and the six duplicate docids are
    // recorded in the shelf's filename-map rather than committed twice.
    // 3,394 -> 3,396 (the moratorium acquisition): the City of Lima council AGENDA and PACKET for
    // the regular meeting of 2026-09-14, shelved under the NEW `lima/council/` sub-collection. They
    // came from a different portal than everything already under `lima/meetings/` — the CivicPlus
    // Agenda Center's City Council category stops at 2024-05-06 and the live route is PrimeGov — so
    // they are two documents from a route this corpus had never pulled.
    // 158 -> 159: ONE of the two joins. `lima/council/2026-09-14-ord-198-26-data-center-
    // moratorium.resolution.yaml` names the PACKET as its `source.file`, because the ordinance text
    // is printed at pp. 154-156 of the packet. The AGENDA is carried as `source.companion_file`,
    // which `_source_ref` does not read, so it raises the denominator only — the same
    // one-extraction-over-several-documents shape as the §401 backfill above.
    // 3,396 -> 3,397 (the American Township conditional-use permit): the Board of Zoning Appeals'
    // Case #BZA 2024-12 decision packet — Conditional Use Permit No. 103, the instrument that
    // permits the Project BOSC campus at 4110 N. Cole Street. It opens a NEW
    // `american-township/zoning/` sub-collection beside the civic loader's
    // `american-township/meetings/` trustee-minutes tree, because the BZA is a DIFFERENT BODY
    // whose minutes that manifest has never pulled — the corpus held the application and no
    // record of the decision. ONE file, not two: the 2018 warranty deed at pp. 11-14 is a second
    // INSTRUMENT inside the same PDF, extracted separately, not a second byte-stream.
    // 3,422 -> 3,424 (#2090): the two DEFERRED BOSC-1A plan sets are now committed —
    // `permits/bistrozzi-permits/4230061.pdf` (17 pp, plan sheets) and `4230062.pdf` (13 pp,
    // profiles, details and the temporary lift station). The vault retired the Git-LFS budget that
    // deferred them; the re-fetched bytes match the sha256 recorded at deferral. Committed, NOT
    // published — the shelf is default-deny and sheet 1A-C-0001 carries an R.C. 149.433 legend.
    // 3,424 -> 3,425: the OCRF / SRC EvalMetrics "State of Ohio Data Centers 2026" report, shelved
    // `legal/datacenter-policy/`. A third-party study held to read and cite: committed, NOT published
    // (vault `redistributable: false`); an ordinary routable PDF.
    // 3,425 -> 3,426: Google LLC's initial comments in PUCO 26-1165-EL-PIP (AEP Ohio's 2027 PIPP
    // Rider), shelved `grid/puco-26-1165-el-pip/`. A public docket filing; its read is a
    // `.google-comments.yaml`, not an extraction the join reads, so the numerator is unmoved.
    // 3,426 -> 3,431: five sources of the network incentive registers that reach the Lima bundle —
    // two Apollo Career Center board proceedings (`lima/apollo-career-center/`) and three Ohio Tax
    // Credit Authority minutes (`odd/tca/`). Committed, NOT published; ordinary routable PDFs.
    // 3,431 -> 3,430 and 184 -> 183 below: Tilted Gate LLC's SOS registration, document and read
    // together, is Portsmouth's record now (the campus holder's filing, received with the Lima pull).
    // Lima adds 171 Ohio EPA PDFs after duplicate review (9 initial, 14 compliance, 148 historical).
    // Ten Lyka sources, including two distinct PJM posting paths with identical bytes.
    // Two statewide Ohio EPA stormwater lists have inventory entries with downloads withheld.
    expect(entries.length).toBe(3628);
    // 159 -> 160 (the American Township CUP): ONE join, from TWO records. Both the BZA decision
    // and the 2018 deed name the SAME packet as their `source.file`, and the join is per-`rel`,
    // so the numerator moves by one while `records.length` moves by two. That asymmetry is the
    // honest shape of a compound document and not a miscount.
    // 160 -> 182 (#2175): the twenty-two extractions of the Lima WWTP pretreatment production —
    // fourteen industrial discharge permits, four permit-extension letters, three pretreatment
    // annual reports and the CY2025 CSO annual report. Denominator unmoved: those bytes were
    // catalogued at #2174 and this change only reads them, which is exactly the shape the note on
    // `counts.legal` below predicted when it landed.
    // 182 -> 184 (#2090): each plan set has its own `kind: plan` read naming its own source, so
    // the numerator moves with the denominator — one to one, unlike the `record:` reads of #2088.
    // 183 -> 185 (the Maumee TMDL reads): two documents the corpus already held, read for the
    // first time into `data/extracted/` — U.S. EPA's Decision Document
    // (`maumee-tmdl-usepa-approval.epa.yaml`) and the main TMDL report
    // (`maumee-tmdl-report-lima-loop.epa.yaml`). Denominator unmoved: no byte was added. Each
    // record also draws on companion documents (the transmittal letter and Attachment 1; the
    // Responsiveness Summary and Appendix 8), which `_source_ref` does not read, so those four
    // stay unjoined. The collection's `collection-index.yaml` is a read-status index, not a record.
    expect(countExtracted(entries, index)).toBe(185);
  });

  it("is near-complete on the small instrument collections, and thin across the big holdings", () => {
    const counts = Object.fromEntries(
      documents.map((c) => [c.slug, [countExtracted(c.entries, index), c.entries.length]]),
    );
    // The instrument collections — small, and read.
    // permits +2 (the two USACE wetland determination forms), recorder +1 (the R.C. 1311.04
    // Notice of Commencement), plans +1 (the SWP3, re-keyed `record:` -> `plan:`) — all #1993.
    // permits [28, 35] -> [29, 37] (#2088). ⚠️ +2 DOCUMENTS BUT ONLY +1 EXTRACTED, and BOTH are in
    // fact extracted — `4230060.epa.yaml` and `4230068.sanitary.yaml` are committed and catalogued.
    // The join counts what publishes into the RECORDS feed, and the engineering read's payload
    // block `record:` is UNCLAIMED in `_BLOCK_TO_GROUP` (src/watermark/site/records.py), so a
    // `kind=sanitary`/`engineering` artifact reaches no record group. This is PRE-EXISTING and
    // corpus-wide, not introduced here: the three `oepa/lima/edoc-18403xx.engineering.yaml` reads
    // are invisible to this join for the same reason. Giving `record:` a group is a taxonomy
    // decision of the kind the comments in that file take deliberately, and it is NOT made here.
    // permits [29, 37] -> [30, 49]: twelve §401 documents in, one extraction out. The read covers
    // all twelve — the delineation sheet, the Waters-of-the-US table, both ODNR letters and the
    // withdrawal email — but the join is per `source_path`, and that names only `4011312.pdf`, the
    // 2026-02-18 withdrawal. The other eleven are `companion_sources`: read, cited, not joined.
    // permits [30, 49] -> [32, 51] (#2090): the two BOSC-1A plan sets, both committed and both
    // read — `4230061.plan.yaml` / `4230062.plan.yaml` publish into `plans`, so they DO join,
    // unlike `4230068.sanitary.yaml` above.
    // permits [32, 51] -> [31, 50]: one document and its read LEAVE together. Tilted Gate LLC's
    // SOS registration is the Portsmouth campus holder's, so both the PDF and its extraction are
    // read as Portsmouth's record. Both sides move by one, which is the check that the pair
    // travelled: a numerator-only drop would mean the PDF stayed behind as an unread permit.
    expect(counts.permits).toEqual([31, 50]);
    expect(counts.recorder).toEqual([7, 7]);
    // plans 4 -> 5 (#2072 follow-on): `4091285.pdf`, the NOI completing the `2GC08747` set.
    expect(counts.plans).toEqual([2, 5]);
    // ⚠️ `oepa` MOVED CATEGORY and is asserted below with the holdings instead. It was [11, 18] —
    // small and mostly read, which is what "instrument collection" meant here. The Lima WWTP pull
    // took it to [11, 111]: the same eleven extractions against six times the documents. The
    // denominator changed what the collection IS, so leaving it in this group would have kept the
    // assertion passing while its sentence stopped being true.
    // The big holdings — held, and essentially unread. `legal` + `commissioners` were 84% of the
    // catalog against the old 3,254 denominator; at 3,348 the same 2,731 entries are 81.6%, and
    // `oepa` joins them below rather than the instruments above. `legal`
    // rose 8 -> 15 at #1993 (the CRA agreement, the NDA, the treatment agreement, the school-
    // district notice letters, both statewide bills). Denominator 1,733 -> 1,736 at #2048: the
    // three H.B. 646 witness submissions, which are held and unread like the rest of `legal`.
    // 1,756 -> 1,781 at #2174: the twenty-five-file Lima WWTP production. Held and unread like
    // the rest of `legal` — the numerator is unmoved because this lands as bytes and custody
    // first; the extractions are the next change, and they should move the 15.
    // 15 -> 37 (#2175): the twenty-two pretreatment extractions, all shelved `legal/`. The
    // numerator moved and the denominator did not — the change the note above said to expect. At
    // 2.1% `legal` is still the corpus's largest unread holding by a wide margin; one production
    // read end to end barely registers against 1,781 documents.
    // 1,781 -> 1,782: the OCRF data-center report (`legal/datacenter-policy/`). Its digest is a
    // `.digest.yaml`, not an extraction the join reads, so the numerator is unmoved.
    expect(counts.legal).toEqual([37, 1782]);
    expect(counts.commissioners).toEqual([0, 995]);
    // `oepa` now belongs here: held, and largely READ. 98 of 111 is 88.3% — well above
    // `legal`'s 0.9% and `commissioners`' zero, and well below the instrument collections it used
    // to sit with. The gap is the ingestion backlog this pull created, and it should RISE as
    // extraction proceeds — 11 -> 12 at #2075 (the consent decree), 12 -> 28 at its follow-on
    // (the enforcement tranche, 1994-2026), 28 -> 58 at #2077 (the 30 inspections), 58 -> 72 at
    // #2078 (the permit lifecycle), 72 -> 81 at #2079 (the progress reports), 81 -> 98 at #2080
    // (the tail). THE LIMA WWTP TRANCHE IS COMPLETE: 90 of the 93 committed documents are read and
    // the other 3 are byte-identical duplicates declared in document-versions.yaml that must never
    // be extracted. The 13 that keep this off 111 are the pre-existing oepa/ documents outside this
    // pull, not a remainder of it.
    // 98 -> 96 (#2085): the two misfiled documents leave Lima's scope for the sites they are
    // actually about (Mansfield) or for none at all (Henry County). The denominator stays 111 —
    // the DOCUMENTS are still held here, because the shelf still records what the agency served.
    // That the two numbers now move independently is the whole point: custody is not attribution.
    // ⚠️ The remaining 92 do NOT map 22-to-`order` as this comment once said. The portal's
    // "Judicial Order" doc type is a FILING DRAWER, not a genre: of its 12 rows exactly ONE is an
    // order (the decree), NINE are paragraph-33 semiannual progress reports filed under it, and TWO
    // are City of Lima letters. A progress report reports AGAINST obligations rather than imposing
    // them, so `--kind order` would have produced eleven wrong artifacts and ten near-duplicate
    // "decrees". Read a document before assuming its doc type is its genre.
    // oepa 96 -> 97 extracted of 111 -> 123 (#2089): the 2DP00130 application package. The gap
    // widens on purpose — see the note above the previous test for why eleven of these twelve
    // documents have no extraction and should not.
    // oepa 97 -> 98: `2dp00130-conveyance-and-authorization.yaml` reads THREE of the package's
    // remaining documents — the authorization letter, the flow schematic and the utility site plan
    // — but the join is per `source_path`, so it moves the count by one. The other two are named
    // in the artifact's `sources:` list and are read, not joined; the same asymmetry the City-of-
    // Lima production note describes above. Eleven-of-twelve is now ten-of-twelve unread.
    // The 171 additional PDFs are cited in registers outside the per-document extraction join.
    // The two statewide stormwater lists also have register citations only.
    expect(counts.oepa).toEqual([98, 296]);
  });

  it("counts distinct documents, not records — connector records can have no source file", () => {
    // 56 -> 57 at contract 1.53.0 (#1438). The new `local-legislation` genre claims a `resolution:`
    // payload block, and Lima's corpus already held one that nothing had ever claimed: Allen County
    // Resolution #494-25, the Commissioners' own authorization of the CRA school-district notice to
    // Elida and Apollo Career Center. It was a real, cited, recorder-stamped extraction that the
    // records taxonomy had no bucket for — the same failure mode #1724 fixed for Urbana, found here
    // by a genre added for another site entirely.
    // 57 -> 73 at contract 2.1.0 (#1993), eight new genres across one classifier change.
    // 73 -> 74 (#2075): the Lima consent decree, which publishes into the `enforcement` group.
    // 74 -> 90 (#2075 follow-on): the sixteen-document enforcement tranche, same group.
    // 90 -> 120 (#2077): the 30 inspections, publishing into the NEW `inspections` group rather
    // than `enforcement` — an inspection imposes nothing, and contract 2.3.0 gives it its own.
    // 120 -> 134 (#2078): the permit lifecycle, into the existing `permits-npdes`/`permits-epa`.
    // 134 -> 143 (#2079): the nine progress reports, into the NEW `compliance-reports` group.
    // 143 -> 160 (#2080): the tail — correspondence into `enforcement`, the ordinance into
    // `local-legislation`, the drawings into their own groups. No contract change.
    // 160 -> 158 (#2085): the two Ohio EPA misfilings re-attributed away from Lima. Mansfield's
    // own bundle gains one of them, which is where the record was always supposed to be.
    // 158 -> 159 (#2088): `permits/4230060.epa.yaml`, which publishes into `permits-epa` as an
    // agency ACTION. Its companion `4230068.sanitary.yaml` does NOT appear, because `record:`
    // claims no group — the same gap noted on `counts.permits` above. One document, one record.
    // 159 -> 160 (#2089): `oepa/lima/edoc-4116201.npdes.yaml`, the indirect-discharge
    // application form, which publishes into `permits-npdes`. One record from twelve committed
    // documents, for the reason given above.
    // 160 -> 163: the TMDL allocation record, the 2DP00130 conveyance record and the BOSC §401
    // certification record — all three `permits-epa`, all three naming their source document.
    // 163 -> 164: `lima/council/…ord-198-26-data-center-moratorium.resolution.yaml`, the City of
    // Lima's eighteen-month data-center moratorium, publishing into `local-legislation` — the same
    // group the Van Wert and Sidney council resolutions use. One record from the two documents
    // acquired, for the `source.companion_file` reason given on the denominator above.
    // 164 -> 166 (the American Township CUP): TWO records off ONE document — the BZA decision
    // (`…2025-02-04-bza-2024-12-cup.resolution.yaml`) and the 2018 warranty deed bound into the
    // same packet (`…2018-03-16-churchill-neff.deed.yaml`). A compound source yields a record per
    // INSTRUMENT, which is why records move by two while the corpus moves by one.
    // 166 -> 188 (#2175): twenty-two records from twenty-two documents, one to one. Unlike the
    // American Township packet above, no document in this production carries two instruments and
    // no instrument spans two documents — so the record count, the join and the numerator all move
    // by the same twenty-two.
    // 188 -> 190 (#2090): the two BOSC-1A plan-set reads, one record per document.
    // 190 -> 191: Lima's incentive register (`lima/incentive-instruments.yaml`), ONE record over
    // several instruments. It names the CRA agreement as its first source, a document the join
    // already held, so the record count moves and the numerator does not.
    // 191 -> 190: Tilted Gate LLC's SOS registration, now read as Portsmouth's record.
    // 190 -> 192: the two Maumee TMDL reads, both `permits-epa`, one record per source document.
    // Eight additional annual EPA reports for the four local treatment plants.
    expect(records.length).toBe(200);
    // 5 -> 3, and this is the deliberate change the note below predicted. `_source_ref` now
    // resolves three further committed provenance shapes — `provenance.source_path` /
    // `provenance.sources`, the connector read's `meta.sources` (a dict of NAMED lists, so every
    // list is scanned and not just `primary`), and a top-level `sources:` list of instrument
    // blocks. Before #1993, 28 of the 32 records it publishes would have carried no join at all.
    // The two OPC artifacts and nine EPA monitoring records have no single source document.
    const unmatched = records.filter((r) => !r.source_doc_rel);
    expect(unmatched).toHaveLength(11);
    expect(unmatched.filter((r) => r.rel.endsWith(".dmr.yaml"))).toHaveLength(9);
    // The joinable side of the same 73 -> 74 -> 90: every one of these names its source document,
    // so the index gains an entry each rather than joining the three that name none.
    // 153 -> 154 (#2088): `4230060.epa.yaml` names its source document and so gains an index
    // entry. `4230068.sanitary.yaml` names one too, but never becomes a record at all (`record:`
    // claims no group), so it cannot reach this index — which is why the join moves by one while
    // the corpus moves by two.
    // 154 -> 155 (#2089): `oepa/lima/edoc-4116201.npdes.yaml` names its source document and so
    // gains an index entry. Here the join and the record move together — unlike #2088, this
    // extraction both becomes a record and names its source. The other eleven committed
    // documents of the package have no extraction at all and so reach neither side.
    // 155 -> 158: all three new records — the TMDL allocation, the 2DP00130 conveyance and the
    // BOSC §401 certifications — name a source document, so the join and the record move together
    // — as at #2089 and unlike #2088.
    // 158 -> 159: the moratorium record names the council packet as its source, so the join and the
    // record move together — as at #2089 and unlike #2088. The agenda reaches neither side.
    // 159 -> 160: the two American Township records name one packet between them, so the index
    // gains a single key. See the `countExtracted` note above.
    // 160 -> 182: each of the twenty-two names its own source document, so the join gains a key
    // per record — the one-to-one case, as at #2089.
    // 182 -> 184 (#2090): both plan-set records name their own source, so the join gains two keys.
    // 184 -> 183: the Tilted Gate registration's key left with it.
    // 183 -> 185: each Maumee TMDL read names its own source document, so the join gains two keys.
    expect(index.size).toBe(185);
  });
});
