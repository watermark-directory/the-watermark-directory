import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import {
  type CollectionSummary,
  DOCS_PER_PAGE,
  collectionLayout,
  containerOf,
  entriesFor,
  folderFacets,
  folderPathOf,
  pageCount,
  pageSegment,
  pageSlice,
  parsePageSegment,
  summarizeCollections,
} from "./docBrowse";
import type { DocumentCollectionItem, DocumentEntry } from "./feeds";

const HERE = fileURLToPath(new URL(".", import.meta.url));

function limaFeed(): DocumentCollectionItem[] {
  return JSON.parse(
    readFileSync(resolve(HERE, "../../../sites/lima/feeds/documents.json"), "utf-8"),
  ) as DocumentCollectionItem[];
}

const entry = (rel: string, size = 100): DocumentEntry =>
  ({ rel, name: rel.split("/").pop() ?? rel, size_bytes: size }) as DocumentEntry;

describe("containerOf", () => {
  it("is the second path segment", () => {
    expect(containerOf("legal/prr-mandamus/x/y.pdf")).toBe("prr-mandamus");
    expect(containerOf("commissioners/meetings/j.pdf")).toBe("meetings");
  });

  it("is null for a file sitting directly in its collection", () => {
    expect(containerOf("aedg/PRR-01-bundle.ocr.pdf")).toBeNull();
  });
});

describe("folderPathOf", () => {
  it("is the trail below the container, without the filename", () => {
    expect(folderPathOf("legal/prr-mandamus/9/SH & AB/Phase 1/cap.bmp")).toEqual(["9", "SH & AB", "Phase 1"]);
  });

  it("is empty for a file directly in its container or collection", () => {
    expect(folderPathOf("legal/prr-mandamus/notice.pdf")).toEqual([]);
    expect(folderPathOf("aedg/bundle.pdf")).toEqual([]);
  });
});

describe("pagination", () => {
  it("leaves page 1 as the bare landing", () => {
    expect(pageSegment(1)).toBeNull();
    expect(pageSegment(2)).toBe("page-2");
  });

  it("round-trips", () => {
    expect(parsePageSegment("page-7")).toBe(7);
    expect(parsePageSegment(pageSegment(42) ?? "")).toBe(42);
  });

  it("never reads a bare number as a page — the corpus has containers named 9, 11, 14, 15", () => {
    for (const segment of ["9", "11", "14", "15", "2"]) {
      expect(parsePageSegment(segment)).toBeNull();
    }
  });

  it("rejects page-1 and page-0, so a landing has exactly one address", () => {
    expect(parsePageSegment("page-1")).toBeNull();
    expect(parsePageSegment("page-0")).toBeNull();
  });

  it("gives an empty container a single page, not zero", () => {
    expect(pageCount(0)).toBe(1);
  });

  it("slices 1-based", () => {
    const items = [1, 2, 3, 4, 5];
    expect(pageSlice(items, 1, 2)).toEqual([1, 2]);
    expect(pageSlice(items, 3, 2)).toEqual([5]);
  });

  it("covers every item exactly once across its pages", () => {
    const items = Array.from({ length: 1619 }, (_, i) => i);
    const pages = pageCount(items.length);
    const seen = Array.from({ length: pages }, (_, i) => pageSlice(items, i + 1)).flat();
    expect(seen).toEqual(items);
  });
});

describe("summarizeCollections — against the committed Lima corpus", () => {
  const summaries = summarizeCollections(limaFeed());
  const bySlug = new Map(summaries.map((s) => [s.slug, s]));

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
  it("summarizes all 23 collections", () => {
    expect(summaries).toHaveLength(23);
    expect(bySlug.get("harrison")?.count).toBe(14);
    expect(bySlug.get("monroe")?.count).toBe(5);
    // 3,350 -> 3,362 (#2089): the twelve committed eDocuments of the 2DP00130 / APP285104563
    // indirect-discharge application package under `oepa/lima/`. The portal serves 23 rows; the
    // other eleven are exact or text-identical duplicates, pinned by sha256 in
    // `data/documents/oepa/lima/2dp00130-app285104563-manifest.yaml` rather than committed.
    // 3,362 -> 3,382 (City of Lima PRR, #1536): the twenty committed files of the City's first
    // public-records production, under `legal/prr-mandamus/prr-production-2026-08-{22,24}-lima/`.
    // Twenty-two were DELIVERED; the issued permit and the July 2026 NOV are byte-identical to
    // records already held from Ohio EPA and were not re-committed (pinned by sha256 in the
    // production's custody manifest).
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
    // The collection COUNT is unchanged at 21: `council` is a sub-collection under the existing
    // `lima` collection, not a new top-level one.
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
    // 3,426 -> 3,431: five sources of the network incentive registers that reach the Lima bundle —
    // two Apollo Career Center board proceedings (`lima/apollo-career-center/`) and three Ohio Tax
    // Credit Authority minutes (`odd/tca/`). Committed, NOT published; ordinary routable PDFs.
    // 3,431 -> 3,430: Tilted Gate LLC's SOS registration is read as Portsmouth's record (its campus
    // holder), so the PDF left Lima's catalog with its extraction.
    // Lima adds 171 Ohio EPA PDFs after duplicate review (9 initial, 14 compliance, 148 historical).
    // Ten Lyka sources, including two distinct PJM posting paths with identical bytes.
    // Two statewide Ohio EPA stormwater lists have inventory entries with downloads withheld.
    expect(summaries.reduce((n, s) => n + s.count, 0)).toBe(3632);
  });

  it("finds the one production that is half the catalog", () => {
    const legal = bySlug.get("legal");
    if (!legal) throw new Error("legal collection missing");
    const prr = legal.containers[0];
    expect(prr.slug).toBe("prr-mandamus");
    // 1,619 -> 1,639: all twenty land under `prr-mandamus`, in two new production folders.
    // 1,639 -> 1,664 (#2174): the twenty-five files of the production Lima reports as the LAST of
    // the WWTP request, in three more folders under the same container.
    expect(prr.count).toBe(1664);
    // The reason the container level exists at all: 238 folders, 10 levels below the container.
    expect(prr.folders).toBeGreaterThan(200);
    expect(prr.maxDepth).toBeGreaterThan(5);
  });

  it("orders containers by size so the front door leads with the substance", () => {
    for (const summary of summaries) {
      const counts = summary.containers.map((c) => c.count);
      expect(counts).toEqual([...counts].sort((a, b) => b - a));
    }
  });

  it("reports containers even for a tiny collection — the layout decides whether to route them", () => {
    const aedg = bySlug.get("aedg");
    if (!aedg) throw new Error("aedg collection missing");
    expect(aedg.count).toBe(5);
    expect(aedg.containers.map((c) => c.slug)).toEqual(["data-center-updates"]);
    expect(aedg.looseCount).toBe(1);
  });

  it("accounts for every entry as either loose or in a container", () => {
    for (const summary of summaries) {
      const inContainers = summary.containers.reduce((n, c) => n + c.count, 0);
      expect(inContainers + summary.looseCount).toBe(summary.count);
    }
  });

  it("counts non-routable entries rather than hiding them — a production stays complete", () => {
    expect(summaries.reduce((n, s) => n + s.nonRoutableCount, 0)).toBe(54);
  });

  it("carries the README provenance note the old index never rendered", () => {
    expect(summaries.filter((s) => s.description.length > 0).length).toBeGreaterThan(0);
  });
});

describe("collectionLayout — the container level is earned", () => {
  const summaries = summarizeCollections(limaFeed());
  const bySlug = new Map(summaries.map((s) => [s.slug, s]));

  it("groups large collections with multiple folders", () => {
    const withContainers = summaries.filter((s) => collectionLayout(s) === "containers");
    expect(withContainers.map((s) => s.slug).sort()).toEqual(["commissioners", "legal", "oepa"]);
    const stormwater = bySlug.get("oepa")?.containers.find((c) => c.slug === "construction-stormwater");
    expect(stormwater?.count).toBe(2);
  });

  it("keeps the other 20 collections flat", () => {
    expect(summaries.filter((s) => collectionLayout(s) === "flat")).toHaveLength(20);
  });

  it("lets a flat collection paginate rather than forcing a container hop", () => {
    // perry-township is 221 files in a single `meetings` directory: more than one page, but one
    // container is not navigation, so it stays flat and pages instead.
    const perry = bySlug.get("perry-township");
    if (!perry) throw new Error("perry-township collection missing");
    expect(perry.containers).toHaveLength(1);
    expect(collectionLayout(perry)).toBe("flat");
    expect(pageCount(perry.count)).toBe(2);
  });

  it("never sends a reader through a container hop to reach five files", () => {
    const aedg = bySlug.get("aedg");
    if (!aedg) throw new Error("aedg collection missing");
    expect(collectionLayout(aedg)).toBe("flat");
  });

  it("stays flat when a big collection has only one container — that is not navigation", () => {
    const oneBigContainer = {
      ...(bySlug.get("legal") as CollectionSummary),
      containers: [{ slug: "only", count: 900, bytes: 0, folders: 3, maxDepth: 2 }],
    };
    expect(collectionLayout(oneBigContainer)).toBe("flat");
  });
});

describe("page-weight budget", () => {
  it("splits the largest container so no listing carries more than DOCS_PER_PAGE rows", () => {
    const legal = summarizeCollections(limaFeed()).find((s) => s.slug === "legal");
    if (!legal) throw new Error("legal collection missing");
    expect(DOCS_PER_PAGE).toBe(150);
    // 11 -> 12 at #2174: 1,664 rows cross the 1,650 that eleven 150-row pages hold. The split is
    // the point of the budget — a container that grows past its pages gets another one, it does
    // not get a heavier page.
    expect(pageCount(legal.containers[0].count)).toBe(12);
  });

  it("keeps every listing's own content near 150 KB at ~1.0 KB per row", () => {
    // The chrome on top of this is not ours: every page in the build carries ~219 KB before a
    // row is rendered, 188 KB of which is the topbar site switcher (#1893). See DOCS_PER_PAGE.
    expect(DOCS_PER_PAGE * 1024).toBeLessThan(160 * 1024);
  });

  it("is a fraction of the 3,247 rows the single old index carried at ~2.0 MB", () => {
    expect(DOCS_PER_PAGE).toBeLessThan(3247 / 20);
  });
});

describe("entriesFor", () => {
  const collection: DocumentCollectionItem = {
    slug: "legal",
    title: "Legal",
    description: "",
    entries: [entry("legal/loose.pdf"), entry("legal/prr/a.pdf"), entry("legal/prr/deep/b.pdf")],
  };

  it("selects a container's entries at any depth beneath it", () => {
    expect(entriesFor(collection, "prr").map((e) => e.rel)).toEqual([
      "legal/prr/a.pdf",
      "legal/prr/deep/b.pdf",
    ]);
  });

  it("selects the loose files with a null container", () => {
    expect(entriesFor(collection, null).map((e) => e.rel)).toEqual(["legal/loose.pdf"]);
  });
});

describe("folderFacets", () => {
  it("materializes ancestors so the facet reads as a tree, not a list of leaves", () => {
    const facets = folderFacets([entry("c/box/a/b/deep.pdf")]);
    expect(facets.map((f) => f.path)).toEqual(["a", "a/b"]);
    expect(facets.map((f) => f.count)).toEqual([0, 1]);
    expect(facets.map((f) => f.depth)).toEqual([1, 2]);
  });

  it("ignores files that sit directly in the container", () => {
    expect(folderFacets([entry("c/box/flat.pdf")])).toEqual([]);
  });

  it("counts each folder's own files, leaving descendants to prefix matching", () => {
    const facets = folderFacets([
      entry("c/box/a/one.pdf"),
      entry("c/box/a/two.pdf"),
      entry("c/box/a/b/three.pdf"),
    ]);
    expect(facets).toEqual([
      { path: "a", name: "a", depth: 1, count: 2 },
      { path: "a/b", name: "b", depth: 2, count: 1 },
    ]);
  });

  it("covers the real production's folder tree", () => {
    const legal = limaFeed().find((c) => c.slug === "legal");
    if (!legal) throw new Error("legal collection missing");
    const facets = folderFacets(entriesFor(legal, "prr-mandamus"));
    expect(facets.length).toBeGreaterThan(200);
    // Every facet's parent is present — the invariant that makes indented rendering safe.
    const paths = new Set(facets.map((f) => f.path));
    for (const facet of facets) {
      if (facet.depth === 1) continue;
      expect(paths.has(facet.path.slice(0, facet.path.lastIndexOf("/")))).toBe(true);
    }
  });
});
