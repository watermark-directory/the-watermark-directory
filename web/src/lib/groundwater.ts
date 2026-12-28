/**
 * What a site's groundwater page holds, as the clauses its prose may state.
 *
 * The page's intro and the water-balance page's cross-link to it were fixed sentences written
 * for Lima: "the documented construction-dewatering wellfield the developer actually installed,
 * and a screen of the river record for where that pumped water went". Every site with a groundwater
 * page rendered them, so Sidney's page (a hypothetical cone, and nothing else) told its reader
 * about a wellfield and a discharge screen that are Lima's record and not Sidney's.
 *
 * Each clause is now licensed by the feed that carries it, and a page states only what it has:
 *   - `drawdown`                     the hypothetical cone
 *   - `dewatering`                   the documented wellfield
 *   - `dewatering.discharge_screen`  the river screen (absent on a site with no gaged reach)
 */
export interface GroundwaterHoldings {
  /** The site ships a `drawdown` feed. */
  cone: boolean;
  /** The site ships a `dewatering` feed. */
  dewatering: boolean;
  /** That `dewatering` feed carries a `discharge_screen`. */
  discharge: boolean;
}

/**
 * One clause, in three parts so a page can set the middle one in bold. The parts carry their own
 * spaces: Astro drops the whitespace between two adjacent `{expressions}`, so a clause assembled
 * from separate words in the template rendered as "hypotheticalcone".
 */
export interface GroundwaterClause {
  lead: string;
  /** What kind of evidence the clause is: the word the page sets in bold. */
  register: "hypothetical" | "documented" | "screen";
  rest: string;
}

export function groundwaterClauses(has: GroundwaterHoldings): GroundwaterClause[] {
  const out: GroundwaterClause[] = [];
  if (has.cone)
    out.push({
      lead: "the ",
      register: "hypothetical",
      rest: " cone (what a well field supplying the campus would do to the aquifer)",
    });
  if (has.dewatering)
    out.push({
      lead: "the ",
      register: "documented",
      rest: " construction-dewatering wellfield and the domestic wells inside its cone",
    });
  // A discharge screen has no meaning without the wellfield whose water it looks for.
  if (has.dewatering && has.discharge)
    out.push({
      lead: "a ",
      register: "screen",
      rest: " of the river record for where that pumped water went",
    });
  return out;
}

/** The clauses as one plain sentence fragment, ending in its full stop ("" when there are none). */
export function clauseSentence(clauses: readonly GroundwaterClause[]): string {
  if (clauses.length === 0) return "";
  const body = clauses
    .map((c, i) => `${clauseJoin(i, clauses.length)}${c.lead}${c.register}${c.rest}`)
    .join("");
  return `${body}.`;
}

/** The separator before clause `i` of `n`, so the clauses read as an English list. */
export function clauseJoin(i: number, n: number): string {
  if (i === 0) return "";
  if (i < n - 1) return ", ";
  return n === 2 ? " and " : ", and ";
}
