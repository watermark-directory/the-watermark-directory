import { describe, expect, it } from "vitest";
import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import {
  hasInternalWording,
  readerText,
  splitTrackerRefs,
  trackerRef,
  withoutTrackerRefs,
} from "./readerText";
import { SITES } from "./sites";
import { readerChapterModel, STUDY_CHAPTERS, studyChapterModel } from "./study";

describe("readerText — analyst notes become reader prose", () => {
  it("drops a tracker reference and leaves the sentence standing", () => {
    expect(readerText("Grid foundation layer (#94). The state, AEP Ohio, and PJM denominators.")).toBe(
      "Grid foundation layer. The state, AEP Ohio, and PJM denominators.",
    );
    expect(readerText("sharpen the water lead (→ C2 records request #1688).")).toBe(
      "sharpen the water lead (→ records request).",
    );
    expect(readerText("the Urbana Technology Hub precedent, #1327): 52.5 MW low")).toBe(
      "the Urbana Technology Hub precedent): 52.5 MW low",
    );
  });

  it("says what a work-package code stands for", () => {
    expect(readerText("Pulling A1/A2 harder cannot resolve it")).toBe(
      "Pulling the withdrawal registry and the discharge record harder cannot resolve it",
    );
    expect(readerText("B4 (#1684) reviewed it against the record")).toBe(
      "A later review checked it against the record",
    );
  });

  it("swaps a model field name for its words", () => {
    expect(readerText("for the closed_loop_dry archetype")).toBe("for the closed-loop dry archetype");
    expect(readerText("Outcome route_blind, NOT 'confirmed dry'")).toBe(
      "Outcome out-of-reach, NOT 'confirmed dry'",
    );
    expect(readerText("carried as it_load central per #1435; it is a ceiling")).toBe(
      "carried as IT load central; it is a ceiling",
    );
  });

  it("never touches a figure, a date, a permit number, a filing number, a path or an evidence tag", () => {
    for (const kept of [
      "Ohio EPA PTI P0139272 issued 2026-06-02 [verified]",
      "adopted 2022-10-10 (ODOD #149-72424-06), and EXPANDED by Resolution 69-25",
      "See data/extracted/bowling-green/water-watch.yaml for the 0.6 MGD ceiling",
      "R.C. 1521.16 registration 03498; OPSB 25-0871-EL-BLN",
      "blowdown = makeup 1.86 - evaporation 1.488 MGD",
      "between Unit #2 and Unit #3",
    ]) {
      expect(readerText(kept)).toBe(kept);
    }
  });

  it("keeps a utility's EIA number, which only looks like a tracker reference", () => {
    const cite =
      "EIA-861 2024 Sales to Ultimate Customers, Dayton Power & Light Co (#4922), OH; shared with #91";
    expect(readerText(cite)).toBe(
      "EIA-861 2024 Sales to Ultimate Customers, Dayton Power & Light Co (#4922), OH",
    );
    for (const kept of [
      "EIA-861: Dayton Power & Light Co (AES Ohio, #4922, Investor Owned)",
      "EIA-861 2024 utility #2054, municipal",
      "Adams Rural Electric Cooperative, Inc. — EIA-861 #118 [verified]. #118 is a distribution co-op",
      "EIA-861: City of Hamilton municipal (#7977) serves Hamilton; Darke Rural Electric co-op #4796",
    ]) {
      expect(readerText(kept)).toBe(kept);
      expect(hasInternalWording(kept)).toBeNull();
    }
    // …while the tracker references in the same kind of note still go
    expect(readerText("Grid foundation layer (#94). Identified from the EIA-861 file (#94).")).toBe(
      "Grid foundation layer. Identified from the EIA-861 file.",
    );
  });

  it("drops a reference that trails a parenthetical, and names the cooling model", () => {
    expect(readerText("facility draw (PUE-adjusted, #87) -> annual GWh")).toBe(
      "facility draw (PUE-adjusted) -> annual GWh",
    );
    expect(readerText("watermark.hydrology.cooling_models (condenser heat rejection) x EPA ECHO DMR")).toBe(
      "the cooling model (condenser heat rejection) x EPA ECHO DMR",
    );
  });

  it("keeps a number that is part of an as-received name or address", () => {
    for (const kept of ["WALMART DAIRY #7390", "1988 COUNTY ROAD #593"]) {
      expect(readerText(kept)).toBe(kept);
    }
  });

  it("is total: empty and missing text pass through", () => {
    expect(readerText("")).toBe("");
    expect(readerText(null)).toBeNull();
    expect(readerText(undefined)).toBeUndefined();
  });
});

/** The sites that ship a committed bundle — the same set the parity harness walks. */
const BUNDLED = SITES.map((s) => s.slug).filter((slug) => manifestOrNull(slug) !== null);

/** Every string under `value`, skipping the keys the study never prints as prose. */
function strings(value: unknown, out: string[] = []): string[] {
  if (typeof value === "string") out.push(value);
  else if (Array.isArray(value)) for (const v of value) strings(v, out);
  else if (value && typeof value === "object") {
    for (const [k, v] of Object.entries(value)) if (k !== "epic_ref" && k !== "source") strings(v, out);
  }
  return out;
}

describe("no committed study text reaches a reader in workspace wording", () => {
  // The sweep is the point: a new note in a new site's feed that the projection does not cover
  // fails HERE, with the offending fragment, instead of shipping `#1688` to the page.
  it.each([
    "cooling-reconciliation",
    "facility",
    "grid",
    "thermal",
    "hydrology-scenarios",
  ])("%s — every note is clean once projected", (feed) => {
    const left: string[] = [];
    let projected = 0;
    for (const slug of BUNDLED) {
      if (!hasFeed(feed, slug)) continue;
      for (const s of strings(loadFeed<unknown>(feed, slug))) {
        const out = readerText(s);
        if (out !== s) projected++;
        const hit = s.length >= 30 ? hasInternalWording(out) : null;
        if (hit) left.push(`${slug}: [${hit}] ${out.slice(0, 140)}`);
      }
    }
    expect(left).toEqual([]);
    expect(projected).toBeGreaterThan(0); // the sweep is looking at real notes, not nothing
  });

  it("every chapter model, on every site, is clean once projected", () => {
    const left: string[] = [];
    for (const slug of BUNDLED) {
      if (!hasFeed("impact-study", slug)) continue;
      for (const def of STUDY_CHAPTERS) {
        const raw = studyChapterModel(def.id, slug);
        const model = readerChapterModel(raw);
        // words change; the finding does not
        expect(model.status).toBe(raw.status);
        expect(model.stats.map((s) => s.value)).toEqual(raw.stats.map((s) => s.value));
        expect(model.gaps.map((g) => g.leadIds)).toEqual(raw.gaps.map((g) => g.leadIds));
        const prose = [
          ...model.statusReasons,
          ...model.caveats,
          ...model.stats.map((s) => s.sub ?? ""),
          ...model.gaps.flatMap((g) => [g.wouldScreen, g.missingRecord, g.producer ?? ""]),
        ];
        for (const s of prose) {
          const hit = hasInternalWording(s);
          if (hit) left.push(`${slug}/${def.id}: [${hit}] ${s.slice(0, 140)}`);
        }
      }
    }
    expect(left).toEqual([]);
  });
});

describe("splitTrackerRefs: a tracker number becomes words that link", () => {
  it("drops an aside and links a number the sentence needs", () => {
    expect(withoutTrackerRefs("A coercion sub-thesis (#903): in towns")).toBe(
      "A coercion sub-thesis: in towns",
    );
    expect(splitTrackerRefs("recorded in #1451, then reread")).toEqual([
      { text: "recorded in " },
      { text: "the tracking issue", issue: "1451" },
      { text: ", then reread" },
    ]);
  });

  it("reads as a sentence wherever the number stood", () => {
    expect(withoutTrackerRefs("#1439 recorded both.")).toBe("The tracking issue recorded both.");
    expect(withoutTrackerRefs("the #151 referral")).toBe("the tracked referral");
    expect(withoutTrackerRefs("until then (issue #1476)")).toBe("until then");
    expect(withoutTrackerRefs("readiness(mansfield) epic #1425 research sweep 2026-07-10")).toBe(
      "our research sweep 2026-07-10",
    );
    expect(withoutTrackerRefs("the floor-area screen (Urbana #1327, Troy-Piqua)")).toBe(
      "the floor-area screen (Urbana, Troy-Piqua)",
    );
  });

  it("never touches a number the record itself prints", () => {
    for (const kept of [
      "CRA No. 1 Agreement (Res. #548-25)",
      "Lots #7656, #7657 and #7658 were replatted",
      "Resolution #2025.1229-03 rescinded it",
      "WALMART DAIRY #7390",
      "Annual Report #007",
      "Lot **#7658** was created",
      "a municipal system, utility #2054",
      "one that would create one new lot (#7658) from three",
    ]) {
      expect(withoutTrackerRefs(kept)).toBe(kept);
      expect(trackerRef(kept)).toBeNull();
    }
    expect(trackerRef("NOT ADVANCED BY #2089")).toBe("#2089");
  });

  it("keeps a link for each issue in a joined reference", () => {
    expect(splitTrackerRefs("recorded in #1451/#1452.")).toEqual([
      { text: "recorded in " },
      { text: "the tracking issue", issue: "1451" },
      { text: " and " },
      { text: "another", issue: "1452" },
      { text: "." },
    ]);
    expect(withoutTrackerRefs("deferred to the #464/#463 verification")).toBe(
      "deferred to the tracked and related verification",
    );
    expect(withoutTrackerRefs("the figures (#1451/#1452) hold")).toBe("the figures hold");
  });

  it("reads a tracker number written without its hash", () => {
    expect(trackerRef("NARROWED by issue 1461, which rebuilt the load")).toBe("#1461");
    expect(withoutTrackerRefs("NARROWED by issue 1461, which rebuilt the load")).toBe(
      "NARROWED by the tracking issue, which rebuilt the load",
    );
    expect(withoutTrackerRefs("Issue 1464 carried three claims")).toBe(
      "The tracking issue carried three claims",
    );
    expect(withoutTrackerRefs("the criterion (issue 1607)")).toBe("the criterion");
    expect(withoutTrackerRefs("belongs to the places sub-issue 1462.")).toBe("belongs to the places issue.");
  });
});
