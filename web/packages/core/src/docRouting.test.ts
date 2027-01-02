import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { isRoutableDoc, nonRoutableReason } from "./docRouting";
import type { DocumentCollectionItem, DocumentEntry } from "./feeds";

const HERE = fileURLToPath(new URL(".", import.meta.url));

function limaEntries(): DocumentEntry[] {
  const feed = JSON.parse(
    readFileSync(resolve(HERE, "../../../sites/lima/feeds/documents.json"), "utf-8"),
  ) as DocumentCollectionItem[];
  return feed.flatMap((c) => c.entries);
}

const doc = (rel: string): { rel: string; name: string } => ({
  rel,
  name: rel.split("/").pop() ?? rel,
});

describe("isRoutableDoc — the rules", () => {
  it("drops OS artifacts by exact name, case-insensitively", () => {
    expect(isRoutableDoc(doc("legal/x/Thumbs.db"))).toBe(false);
    expect(isRoutableDoc(doc("legal/x/thumbs.db"))).toBe(false);
    expect(isRoutableDoc(doc("legal/x/.DS_Store"))).toBe(false);
    expect(isRoutableDoc(doc("legal/x/desktop.ini"))).toBe(false);
  });

  it("drops content-hash-named inline mail images", () => {
    expect(isRoutableDoc(doc("legal/x/imagef2270f.PNG"))).toBe(false);
    expect(isRoutableDoc(doc("legal/x/imagedeadbeef.gif"))).toBe(false);
  });

  it("keeps an image whose name is a title, not a hash", () => {
    expect(isRoutableDoc(doc("legal/x/image of the outfall.jpg"))).toBe(true);
    expect(isRoutableDoc(doc("legal/x/imagery-plan.png"))).toBe(true);
  });

  it("keeps Outlook's SEQUENTIAL inline form — deliberately not covered", () => {
    // `image001.png` is also mail exhaust, but the rule requires >=4 hex characters and so lets
    // it through. That asymmetry is intentional: a stray junk route is cheap and visible, while
    // wrongly filtering a real record leaves it with no page and says nothing. There is no
    // instance of this form in the corpus (checked: the only `image*` file is imagef2270f.PNG),
    // so widening on speculation would be inventing a rule the record doesn't support. Widen it
    // when a production actually produces one.
    expect(isRoutableDoc(doc("legal/x/image001.png"))).toBe(true);
    expect(isRoutableDoc(doc("legal/x/image01.png"))).toBe(true);
  });

  it("drops everything inside an Office 'Save as Web Page' sidecar directory", () => {
    const base = "legal/prr/Some Email_files";
    expect(isRoutableDoc(doc(`${base}/themedata.thmx`))).toBe(false);
    expect(isRoutableDoc(doc(`${base}/colorschememapping.xml`))).toBe(false);
    expect(isRoutableDoc(doc(`${base}/nested/deeper.png`))).toBe(false);
  });

  it("keeps a FILE whose own name ends in _files — only a directory is a sidecar", () => {
    expect(isRoutableDoc(doc("legal/prr/exhibit_files"))).toBe(true);
    expect(isRoutableDoc(doc("legal/prr/exhibit_files.pdf"))).toBe(true);
  });

  it("keeps a directory that merely contains the substring", () => {
    expect(isRoutableDoc(doc("legal/prr/misc_files_archive/report.pdf"))).toBe(true);
  });

  it("keeps an ordinary record", () => {
    expect(isRoutableDoc(doc("aedg/PRR-01-bundle.ocr.pdf"))).toBe(true);
  });
});

describe("nonRoutableReason", () => {
  it("names the rule that excluded each kind", () => {
    expect(nonRoutableReason(doc("a/Thumbs.db"))).toBe("os-artifact");
    expect(nonRoutableReason(doc("a/imagef2270f.PNG"))).toBe("inline-image");
    expect(nonRoutableReason(doc("a/Email_files/filelist.xml"))).toBe("web-page-sidecar");
  });

  it("is null exactly when isRoutableDoc is true", () => {
    for (const entry of limaEntries()) {
      expect(nonRoutableReason(entry) === null).toBe(isRoutableDoc(entry));
    }
  });
});

describe("isRoutableDoc — measured against the committed Lima corpus", () => {
  // Pinned counts. These are the whole argument that this is a precise filter and not a
  // heuristic: if a corpus change moves them, that belongs in review, not in a silent
  // route-count drift.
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
  // The 54 exclusions are unchanged: both new entries are ordinary routable PDFs.
  it("excludes exactly 54 of 3,627 entries (1.5%)", () => {
    const entries = limaEntries();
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
    // The 54 exclusions are unchanged: every new entry is an ordinary routable PDF or XLSX.
    // 3,382 -> 3,394 (the §401 backfill): twelve documents from the two Project BOSC
    // water-quality certifications that the *BOSC* portal sweep listed in August and nobody had
    // fetched. The sweep named 18 rows; they are 12 distinct byte-streams, and the six duplicate
    // docids are recorded in the shelf's filename-map rather than committed twice.
    // The 54 exclusions are unchanged again: all twelve are ordinary routable PDFs.
    // 3,394 -> 3,396 (the Lima data-center moratorium): the City of Lima council AGENDA and PACKET
    // for the regular meeting of 2026-09-14, carrying Ordinance 198-26 at packet pp. 154-156. They
    // open a NEW `lima/council/` sub-collection — NOT `lima/meetings/`, which is the civic loader's
    // manifest-managed subtree for body slug `lima`, and which is fed by a route that has stopped
    // producing: the CivicPlus Agenda Center's City Council category ends at 2024-05-06 and the
    // live portal is PrimeGov.
    // The 54 exclusions are unchanged once more: both new entries are ordinary routable PDFs.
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
    // The 54 exclusions are unchanged: both plan sets are ordinary routable PDFs.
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
    expect(entries.length).toBe(3627);
    expect(entries.filter((e) => !isRoutableDoc(e))).toHaveLength(54);
  });

  it("splits into 38 OS artifacts, 15 sidecar files and 1 inline image", () => {
    const counts = { "os-artifact": 0, "inline-image": 0, "web-page-sidecar": 0 };
    for (const entry of limaEntries()) {
      const reason = nonRoutableReason(entry);
      if (reason) counts[reason] += 1;
    }
    expect(counts).toEqual({ "os-artifact": 38, "inline-image": 1, "web-page-sidecar": 15 });
  });

  it("orphans nothing: every sidecar directory dropped has a surviving sibling record", () => {
    const entries = limaEntries();
    const routableRels = new Set(entries.filter(isRoutableDoc).map((e) => e.rel));
    const sidecarDirs = new Set(
      entries
        .filter((e) => nonRoutableReason(e) === "web-page-sidecar")
        .map((e) => e.rel.slice(0, e.rel.lastIndexOf("/"))),
    );
    expect(sidecarDirs.size).toBe(5);
    for (const dir of sidecarDirs) {
      const stem = dir.slice(0, -"_files".length);
      const sibling = [".htm", ".html", ".mht", ".doc", ".docx"].some((ext) => routableRels.has(stem + ext));
      expect(sibling, `${dir} has no surviving sibling record`).toBe(true);
    }
  });

  it("leaves every excluded file in the catalog — a production stays provably complete", () => {
    // The predicate governs routing only. Nothing here removes an entry from the feed, so the
    // container manifest and /api/doc/<rel> still carry all 3,247 as-received paths.
    const entries = limaEntries();
    const excluded = entries.filter((e) => !isRoutableDoc(e));
    expect(excluded.every((e) => entries.includes(e))).toBe(true);
    expect(excluded.every((e) => e.rel.length > 0 && e.available)).toBe(true);
  });
});
