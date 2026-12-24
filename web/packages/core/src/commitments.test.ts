import { describe, expect, it } from "vitest";
import {
  amountParts,
  amountText,
  byInstrument,
  citeText,
  heldPhrase,
  instrumentLabel,
  mismatches,
  recordReading,
  rowAnchor,
  sentence,
  siteCommitments,
  STANDINGS,
  standingKind,
  standingTally,
  whenText,
} from "./commitments";
import type { CommitmentItem } from "./feeds";
import { SITES } from "./sites";

// Run against the generated `sites/` bundles. The ledger's rules are held in Python, where the
// feed is built and refused; these hold what the page does with a row it is handed (#2421).

const FW = siteCommitments("fort-wayne");
const LIMA = siteCommitments("lima");
const row = (id: string): CommitmentItem => {
  const found = FW.find((r) => r.id === id);
  if (!found) throw new Error(`no row ${id}`);
  return found;
};

describe("reading a site's ledger", () => {
  it("is empty for a site with no ledger, and never another site's", () => {
    expect(siteCommitments("urbana")).toEqual([]);
    const withLedger = SITES.filter((s) => s.selectable && siteCommitments(s.slug).length > 0);
    expect(withLedger.map((s) => s.slug)).toEqual(["lima", "fort-wayne"]);
  });

  it("carries Lima's seven rows over executed instruments, with every standing and reason", () => {
    expect(LIMA).toHaveLength(7);
    const standings = new Set(STANDINGS.map((s) => s.standing));
    for (const r of LIMA) {
      expect(standings.has(r.standing), r.id).toBe(true);
      expect(r.basis.length, r.id).toBeGreaterThan(0);
      expect(r.instrument_held, r.id).toBe("executed");
      expect(r.page, r.id).toBeTruthy();
    }
    const tally = standingTally(LIMA);
    expect(tally.map((t) => t.count)).toEqual([0, 1, 6]);
    const groups = byInstrument(LIMA);
    expect(groups.map((g) => g.instrument)).toEqual([
      "COUNTY-CRA-AGREEMENT",
      "ROADWORK-DEVELOPMENT-AGREEMENT",
    ]);
    expect(groups.every((g) => g.held === "held as an executed copy")).toBe(true);
  });

  it("carries Fort Wayne's twelve rows, every one with a standing and its reason", () => {
    expect(FW).toHaveLength(12);
    const standings = new Set(STANDINGS.map((s) => s.standing));
    for (const r of FW) {
      expect(standings.has(r.standing), r.id).toBe(true);
      expect(r.basis.length, r.id).toBeGreaterThan(0);
      expect(r.instrument_held, r.id).toBe("unexecuted-form");
      expect(r.page, r.id).toBeTruthy();
    }
  });

  it("keeps the feed's own invariants: an open row names a holder, a joined row its records", () => {
    for (const r of FW) {
      if (r.standing === "open") {
        expect(r.records, r.id).toEqual([]);
        expect(r.holder, r.id).toBeTruthy();
      } else {
        expect(r.records.length, r.id).toBeGreaterThan(0);
      }
    }
  });
});

describe("the standing tally", () => {
  it("counts every row once and keeps a zero", () => {
    const tally = standingTally(FW);
    expect(tally.map((t) => t.label)).toEqual(["matched", "inference", "open"]);
    expect(tally.map((t) => t.count)).toEqual([0, 3, 9]);
    expect(tally.reduce((n, t) => n + t.count, 0)).toBe(FW.length);
  });

  it("tags a match as verified and leaves the other two as they are", () => {
    expect(standingKind("matched")).toBe("verified");
    expect(standingKind("inference")).toBe("inference");
    expect(standingKind("open")).toBe("open");
  });
});

describe("what a row prints", () => {
  it("names the dimensions a joined comparison does not match on", () => {
    expect(mismatches(row("SB1-JOBS"))).toEqual(["unit", "period"]);
    expect(mismatches(row("TA-WAGE"))).toEqual([]);
    const matched = {
      ...row("SB1-JOBS"),
      standing: "matched" as const,
      unit_matches: true,
      period_matches: true,
    };
    expect(mismatches(matched)).toEqual([]);
  });

  it("prints an amount as the instrument states it, and no number where it states none", () => {
    expect(amountText({ quantity: 30, unit: "jobs" })).toBe("30 jobs");
    expect(amountText({ quantity: 400000000, unit: "USD" })).toBe("$400,000,000");
    expect(amountText({ quantity: 26.5, unit: "USD per hour" })).toBe("$26.5 per hour");
    expect(amountText({ quantity: null, unit: "annual report" })).toBe("annual report");
    expect(amountParts({ quantity: null, unit: "annual report" }).figure).toBeNull();
    expect(amountParts({ quantity: 0, unit: "jobs" }).figure).toBe("0");
    for (const r of FW) expect(amountText(r), r.id).not.toMatch(/null|undefined|NaN/);
  });

  it("cites the as-received file name with its page, and closes a phrase once", () => {
    expect(citeText("data/documents/fort-wayne/common-council/2023-12-08/R-23-12-01.pdf", "p. 33")).toBe(
      "R-23-12-01.pdf, p. 33",
    );
    expect(citeText("a/b/NOTICE", null)).toBe("NOTICE");
    expect(sentence("not listed")).toBe("not listed.");
    expect(sentence("The cell is blank. ")).toBe("The cell is blank.");
  });

  it("reads a later record's number, else its wording, else nothing", () => {
    const [first] = row("SB1-JOBS").records;
    expect(recordReading(first)).toBe("not listed");
    expect(recordReading({ ...first, value: null })).toBeNull();
    expect(recordReading({ ...first, quantity: 31, unit: "jobs" })).toBe("31 jobs");
    expect(recordReading({ ...first, quantity: 0, unit: "jobs" })).toBe("0 jobs");
  });

  it("says when a promise falls due only from a date the instrument prints", () => {
    const base = { text: "", due: null, start: null, end: null, recurs: "once" as const };
    expect(whenText({ period: base })).toBe("no date stated");
    expect(whenText({ period: { ...base, due: "2028-12-31" } })).toBe("by 2028-12-31");
    expect(whenText({ period: { ...base, end: "2064-12-31" } })).toBe("through 2064-12-31");
    expect(whenText({ period: { ...base, start: "2024-01-01", end: "2064-12-31" } })).toBe(
      "2024-01-01 to 2064-12-31",
    );
    expect(whenText({ period: { ...base, recurs: "annual" } })).toBe("each year");
    expect(whenText({ period: { ...base, recurs: "annual", start: "2025-01-01" } })).toBe(
      "each year from 2025",
    );
  });
});

describe("what is held of an instrument", () => {
  it("re-spaces the register's word for the instrument and never renames it", () => {
    expect(instrumentLabel({ instrument: "TAXPAYER-AGREEMENT", instrument_kind: "taxpayer_agreement" })).toBe(
      "Taxpayer agreement",
    );
    expect(instrumentLabel({ instrument: "SB-1-STATEMENT-OF-BENEFITS", instrument_kind: null })).toBe(
      "Sb 1 statement of benefits",
    );
  });

  it("never implies a signed copy: an unknown word is shown as written, a missing one says so", () => {
    expect(heldPhrase("unexecuted-form")).toBe("held as an unexecuted form");
    expect(heldPhrase("redlined_draft")).toBe("held as: redlined draft");
    expect(heldPhrase(null)).toBe("what is held of it is not recorded");
    expect(heldPhrase(undefined)).not.toMatch(/executed copy/);
  });

  it("groups rows under their instrument in the ledger's order", () => {
    const groups = byInstrument(FW);
    expect(groups.map((g) => g.instrument)).toEqual(["SB-1-STATEMENT-OF-BENEFITS", "TAXPAYER-AGREEMENT"]);
    expect(groups.flatMap((g) => g.rows.map((r) => r.id))).toEqual(FW.map((r) => r.id));
    expect(groups.every((g) => g.held === "held as an unexecuted form")).toBe(true);
  });

  it("gives every row its own anchor", () => {
    const anchors = FW.map(rowAnchor);
    expect(new Set(anchors).size).toBe(anchors.length);
    expect(rowAnchor({ id: "SB1-JOBS" })).toBe("c-sb1-jobs");
  });
});
