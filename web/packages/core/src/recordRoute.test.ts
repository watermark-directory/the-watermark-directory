import { describe, expect, it } from "vitest";
import { hasFeed, loadFeed } from "./bundle";
import { isRoutableDoc } from "./docRouting";
import { docPermalinkForRel } from "./documentId";
import type { DocumentCollectionItem, RecordItem } from "./feeds";
import {
  recordAnchor,
  recordGroupPath,
  recordHref,
  recordHrefIn,
  recordLeafPath,
  routableDocRels,
  unifiedDocRel,
  unifiedDocRelIn,
} from "./recordRoute";

/**
 * Where a record lives. The load-bearing property is the same negative one `cite.test.ts` pins:
 * the unified address is offered ONLY when the source document's page is actually built, and
 * everything else falls back to a leaf that always exists. A resolver that guessed would mint a
 * citation into a 404.
 */

const record = (over: Partial<RecordItem> = {}): RecordItem =>
  ({
    rel: "permits/4132514.epa.yaml",
    group: "permits-epa",
    title: "PTI 4132514",
    source_doc_rel: "permits/4132514.pdf",
    ...over,
  }) as RecordItem;

describe("the pure resolvers", () => {
  const routable = new Set(["permits/4132514.pdf"]);

  it("renders a record on its source document's page, at its own anchor", () => {
    expect(unifiedDocRelIn(record(), routable)).toBe("permits/4132514.pdf");
    expect(recordHrefIn(record(), routable)).toBe(
      `${docPermalinkForRel("permits/4132514.pdf")}#permits-4132514-epa-yaml`,
    );
  });

  it("keeps a connector-sourced record — no source document at all — on its own leaf", () => {
    for (const source_doc_rel of [null, undefined]) {
      expect(unifiedDocRelIn(record({ source_doc_rel }), routable)).toBeNull();
      expect(recordHrefIn(record({ source_doc_rel }), routable)).toBe(
        "/record/records/permits-epa/permits-4132514-epa-yaml/",
      );
    }
  });

  it("keeps a record on its leaf when its source has no page on this site", () => {
    expect(unifiedDocRelIn(record(), new Set())).toBeNull();
    expect(recordHrefIn(record(), new Set())).toBe(recordLeafPath(record()));
  });

  it("slugs the anchor and the leaf id the same way — one id, two addresses", () => {
    expect(recordLeafPath(record()).endsWith(`/${recordAnchor(record().rel)}/`)).toBe(true);
    expect(recordGroupPath("permits-epa")).toBe("/record/records/permits-epa/");
  });
});

describe("against the committed bundles", () => {
  const limaRecords = loadFeed<RecordItem[]>("records", "lima");
  const limaRoutable = new Set(
    loadFeed<DocumentCollectionItem[]>("documents", "lima").flatMap((c) =>
      c.entries.filter(isRoutableDoc).map((e) => e.rel),
    ),
  );

  it("reads the routable set from the site's own documents feed", () => {
    expect(routableDocRels("lima")).toEqual(limaRoutable);
  });

  it("puts every Lima record with a routable source on that source's page", () => {
    const unified = limaRecords.filter((r) => unifiedDocRel(r, "lima") !== null);
    const leaves = limaRecords.filter((r) => unifiedDocRel(r, "lima") === null);
    // Almost the whole record sits beside a source; the remainder is exactly the records the
    // feed's own join left without one.
    expect(unified.length).toBeGreaterThan(leaves.length);
    expect(leaves.every((r) => !r.source_doc_rel || !limaRoutable.has(r.source_doc_rel))).toBe(true);
    for (const r of unified) {
      expect(recordHref(r, "lima")).toBe(
        `${docPermalinkForRel(r.source_doc_rel as string)}#${recordAnchor(r.rel)}`,
      );
    }
    for (const r of leaves) expect(recordHref(r, "lima")).toBe(recordLeafPath(r));
  });

  it("never gives two records on one page the same anchor", () => {
    // The anchor is the link's whole precision on a document backing several records.
    const seen = new Map<string, string>();
    for (const r of limaRecords) {
      const href = recordHref(r, "lima");
      expect(seen.get(href), `${r.rel} collides with ${seen.get(href)}`).toBeUndefined();
      seen.set(href, r.rel);
    }
  });

  it("resolves per site — a peer never links into Lima's document pages", () => {
    // Fort Wayne's documents are its own; a Lima record resolved against them has no source page.
    const peerRoutable = routableDocRels("fort-wayne");
    const limaOnly = limaRecords.find((r) => r.source_doc_rel && !peerRoutable.has(r.source_doc_rel));
    expect(limaOnly).toBeDefined();
    expect(unifiedDocRel(limaOnly as RecordItem, "fort-wayne")).toBeNull();
    expect(hasFeed("records", "lima")).toBe(true);
  });
});
