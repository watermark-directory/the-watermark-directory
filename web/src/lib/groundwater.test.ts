import { describe, expect, it } from "vitest";
import { clauseJoin, clauseSentence, groundwaterClauses } from "./groundwater";

// The groundwater page's intro used to be one fixed paragraph, written for Lima, on every site.
// A site states only the evidence its own feeds carry.
describe("groundwaterClauses", () => {
  const registers = (has: Parameters<typeof groundwaterClauses>[0]) =>
    groundwaterClauses(has).map((c) => c.register);

  it("a site with only a drawdown screen claims the cone and nothing else", () => {
    // Sidney: a cone over its own Shelby County census, no wellfield, no discharge screen.
    const clauses = groundwaterClauses({ cone: true, dewatering: false, discharge: false });
    expect(clauses.map((c) => c.register)).toEqual(["hypothetical"]);
    expect(clauseSentence(clauses)).not.toMatch(/dewatering|pumped water/);
  });

  it("the reference site, holding all three, states all three in order", () => {
    expect(registers({ cone: true, dewatering: true, discharge: true })).toEqual([
      "hypothetical",
      "documented",
      "screen",
    ]);
  });

  it("never claims a discharge screen without the wellfield it screens for", () => {
    expect(registers({ cone: true, dewatering: false, discharge: true })).toEqual(["hypothetical"]);
  });

  it("claims nothing for a site with no groundwater feed", () => {
    expect(groundwaterClauses({ cone: false, dewatering: false, discharge: false })).toEqual([]);
  });

  it("reads as one sentence, with its spaces and its full stop", () => {
    // The parts carry their own spaces. Assembled from separate words in the template, the first
    // build of this page read "the hypotheticalcone … went ." on the water-balance page.
    expect(clauseSentence(groundwaterClauses({ cone: true, dewatering: false, discharge: false }))).toBe(
      "the hypothetical cone (what a well field supplying the campus would do to the aquifer).",
    );
    expect(clauseSentence(groundwaterClauses({ cone: true, dewatering: true, discharge: true }))).toBe(
      "the hypothetical cone (what a well field supplying the campus would do to the aquifer), " +
        "the documented construction-dewatering wellfield and the domestic wells inside its cone, " +
        "and a screen of the river record for where that pumped water went.",
    );
    expect(clauseSentence([])).toBe("");
  });

  it("joins one, two and three clauses as an English list", () => {
    const join = (n: number) => Array.from({ length: n }, (_, i) => `${clauseJoin(i, n)}x`).join("");
    expect(join(1)).toBe("x");
    expect(join(2)).toBe("x and x");
    expect(join(3)).toBe("x, x, and x");
  });
});
