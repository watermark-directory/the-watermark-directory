/**
 * `readerText` — the one place analyst working notes become reader prose.
 *
 * The feeds ship their notes VERBATIM (a `ProvenancedValue.citation`, a reconciliation
 * `finding`) and those notes are written by and for the people working the record: they cite
 * the tracker (`#1688`), the work package that produced a figure (`B5`, `the A3 harness`,
 * `a C2 records request`), the model's own field names (`closed_loop_dry`, `it_load`) and the
 * module that computed it. None of that is wrong and none of it is removed from the record —
 * the committed artifacts and feeds are untouched. A reader, though, can follow none of it,
 * so the study renders these notes through this projection.
 *
 * The discipline is narrow on purpose:
 *
 * - It only ever REMOVES a pointer into the project's own workspace or swaps a field name for
 *   the words it stands for. It never touches a figure, a date, a permit number, a statute, a
 *   docket, a URL, a file under `data/`, or an evidence tag (`[verified]`).
 * - It is total: text with nothing to project comes back unchanged, so it is safe on any feed
 *   string. `hasInternalWording` is the test's oracle for "nothing was missed".
 *
 * Pure and DOM-free — safe to import anywhere.
 */

/** A model field / enum name → the words it stands for. Longest keys first (see `FIELD_RE`). */
const FIELD_WORDS: Record<string, string> = {
  "cooling_model=UNKNOWN": "the cooling method as undisclosed",
  dry_air: "dry air cooling",
  closed_loop_dry: "closed-loop dry",
  hybrid_adiabatic: "hybrid adiabatic",
  evaporative_tower: "evaporative-tower",
  evaporative_blowdown: "evaporative blowdown",
  once_through: "once-through",
  daily_max: "daily maximum",
  reservation_conflict: "reservation conflict",
  route_blind: "out-of-reach",
  conservative_bound: "conservative bound",
  reserved_makeup: "reserved makeup",
  reserved_blowdown: "reserved blowdown",
  disclosed_makeup: "disclosed makeup",
  disclosed_ceiling: "disclosed ceiling",
  nonprocess_makeup: "non-process makeup",
  supplier_withdrawal: "supplier withdrawal",
  sanitary_sewer: "sanitary sewer",
  surface_npdes: "surface outfall",
  self_supplied: "self-supplied",
  not_on_record: "not on record",
  pm_source_listed: "listed as a particulate source",
  air_permit_relpath: "air-permit file",
  disclosure_citation: "disclosure citation",
  genset_rating_basis: "generator rating basis",
  genset_count: "generator count",
  genset_mw: "generator rating",
  cooling_models: "cooling models",
  cooling_model: "cooling method",
  facility_draw: "facility draw",
  it_load: "IT load",
};

const escapeRe = (s: string): string => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const FIELD_RE = new RegExp(
  `\`?(?<![\\w./-])(${Object.keys(FIELD_WORDS)
    .sort((a, b) => b.length - a.length)
    .map(escapeRe)
    .join("|")})(?![\\w/]|\\.[a-z])\`?`,
  "g",
);

/** One tracker reference, or a `/`-joined run of them: `#1688`, `#1688/#1415`. Two to four
 *  digits and nothing after, so a real filing number (`ODOD #149-72424-06`) is never one. */
const REF = String.raw`#\d{2,4}(?![\w-])(?:\s*/\s*#\d{2,4}(?![\w-]))*`;
/** A work-package code: `A3`, `B5`, `C2`, `D2`. */
const PKG = String.raw`[ABCD][1-6]`;

/** Stands in for the `#` of a number that is NOT a tracker reference while the rules run. */
const HELD = "\u0001";

/**
 * A register number that only LOOKS like a tracker reference: the EIA-861 utility id printed
 * beside a utility's name (`Dayton Power & Light Co (#4922)`, `AES Ohio, #4922`, `utility #2054`,
 * `EIA-861 #118`). It is the key a reader looks the utility up by, so it is held out of every
 * rule below. Recognised only in a note that cites EIA, and only where the number follows a
 * name (a capitalised token), `utility`, `co-op` or `the` — a tracker reference in these notes
 * always trails ordinary lower-case prose ("foundation layer (#94)", "shared with #91").
 */
const UTILITY_ID = /(?<=(?:[A-Z][\w&.'-]*\)?'?|\butility|\bco-op|\bmunicipal|\bthe),? \(?)#(?=\d{2,5}\b)/g;
/** A number in an as-received name or address — `WALMART DAIRY #7390`, `COUNTY ROAD #593`. */
const NAME_NUMBER = /(?<=\b(?!(?:BY|IN|OF|ON|PER|SEE|TO)\b)[A-Z]{2,} )#(?=\d{2,5}\b)/g;
/**
 * A number the record itself prints after the thing it numbers: `Lot #7658`, `Lots #7656, #7657
 * and #7658`, `Report #007`, `Resolution #2025.1229-03`. Case matters: the capital is what tells
 * a register's `Order #113` from a sentence about order. `lot` is the one written both ways,
 * and the one whose number is also printed in parentheses (`one new lot (#7658)`).
 */
const REGISTER_NUMBER =
  /\b(?:[Uu]tility|Res(?:olutions?)?|Ord(?:inances?)?|[Ll]ots?|Reports?|CR|PO|Permits?|Units?|Nos?|Parcels?|Buildings?|Districts?|Checks?|Invoices?|Items?|Dockets?|Cases?|Stores?|Exhibits?|Tracts?|Wells?|Routes?|Roads?|Motions?|Orders?|Addend(?:um|a)|Articles?|Outfalls?|Bulletins?)\.?\*{0,2} ?\*{0,2}(?:(?<=[Ll]ots? )\()?#\d+(?:(?:, | and | & |, and |\/)#\d+)*/g;
/** `#2025.1229-03` — a dotted register number is never one of ours. */
const DOTTED_NUMBER = /#(?=\d+\.\d)/g;
/** Mark every register number in `input`. Each mark replaces its `#`, so offsets do not move. */
export function holdRegisterIds(input: string): string {
  const text = input
    .replace(REGISTER_NUMBER, (m) => m.replaceAll("#", HELD))
    .replace(DOTTED_NUMBER, HELD)
    .replace(NAME_NUMBER, HELD);
  if (!text.includes("EIA")) return text;
  // Once a number is established as a utility's id, every later bare mention of it is the same id.
  const ids = new Set<string>();
  for (const m of text.matchAll(new RegExp(`${UTILITY_ID.source}\\d{2,5}`, "g"))) ids.add(m[0].slice(1));
  let out = text.replace(UTILITY_ID, HELD);
  for (const id of ids) out = out.replaceAll(new RegExp(`#(?=${id}\\b)`, "g"), HELD);
  return out;
}

type Rule = readonly [RegExp, string];

const RULES: readonly Rule[] = [
  // ── the module that computed a figure ───────────────────────────────────────────────────
  [new RegExp(String.raw`,?\s*watermark\.[\w.]+\s*[—-]\s*${REF}(?:\s+${PKG})?`, "g"), ""],
  [/\s*\(via `?watermark\.[\w.]+`?\)/g, ""],
  [/\bPowerBasis\.facility_draw\b/g, "Facility draw"],
  [/\bvia `?watermark\.[\w.]+`?/g, "by the cooling model"],
  [/`?\bwatermark\.hydrology\.cooling_models?\b`?/g, "the cooling model"],
  [/`?\bwatermark\.[\w.]+`?/g, "the screening model"],
  [new RegExp(String.raw`\s*\(\`?watermark cooling-reconcile\`?(?:, epic ${REF})?\)`, "g"), ""],
  [/`?watermark cooling-reconcile`?/g, "the reconciliation"],
  [/\(source=(\w+)\)/g, "(source: $1)"],
  [/\bthe disclosed_\* /g, "the disclosed "],
  [/\bdocumented_\*/g, "a documented figure"],
  [/\b([a-z]+)_\*/g, "$1"],

  // ── the records-request queue (work package C2) ─────────────────────────────────────────
  [new RegExp(String.raw`→ C2 records request(?:\s+${REF})?`, "g"), "→ records request"],
  [/\bC2 records[- ]request/g, "records-request"],
  [/\bC2 pull target/g, "records-request target"],
  [/\bthe C2 ask\b/g, "the records request"],
  [/\bC2 (?=targets?\b|items?\b)/g, "records-request "],
  [new RegExp(String.raw`\s*\(C2(?:,\s*${REF})?\)`, "g"), ""],
  [new RegExp(String.raw`${REF} \(C2\)(?:;\s*)?`, "g"), ""],

  // ── the two instruments (A1 the withdrawal registry, A2 the discharge record) ───────────
  [/\bA1\/A2\b/g, "the withdrawal registry and the discharge record"],
  [/\bthe A1 withdrawal registry\b/g, "the state withdrawal registry"],
  [/\bthe A2 NPDES\/DMR record\b/g, "the NPDES/DMR record"],
  [/\bA1\b/g, "the withdrawal registry"],
  [/\bA2\b/g, "the discharge record"],
  [/\b(the|The) A3 /g, "$1 "],
  [/\bA3 /g, ""],

  // ── a review named by its work package ──────────────────────────────────────────────────
  [new RegExp(String.raw`\s*\(${PKG},\s*${REF}\)`, "g"), ""],
  [new RegExp(String.raw`(^|[.!?]\s+)${PKG}(?: \(${REF}\))?(?= [a-zA-Z])`, "g"), "$1A later review"],
  [
    new RegExp(
      String.raw`\b${PKG}(?: \(${REF}\))?(?= (?:does|did|ran|RAN|reviewed|tested|added|sharpens))`,
      "g",
    ),
    "a later review",
  ],
  [new RegExp(String.raw`\b${PKG}'s\b`, "g"), "the earlier review's"],
  [new RegExp(String.raw`\b${PKG} (?=finding\b)`, "g"), ""],
  [new RegExp(String.raw`(?<=[A-Za-z]) ${PKG}(?=[),.;])`, "g"), ""], //   (unlike Troy-Piqua B1)
  [new RegExp(String.raw`(?<=[a-z] )${PKG}(?= [a-z])`, "g"), "the review"], // the reason B6 expected
  [/\blater review reviewed\b/g, "later review checked"],

  // ── tracker references ──────────────────────────────────────────────────────────────────
  [new RegExp(String.raw`\s*\((?:cf\.|see) ${REF}\)`, "g"), ""], //      (cf. #91)
  [new RegExp(String.raw`[;,]\s*(?:cf\.|shared with) ${REF}`, "g"), ""], // …(2025); shared with #91
  [new RegExp(String.raw`\s*\(${REF}\)`, "g"), ""], //                (#1439)
  [new RegExp(String.raw`\(${REF}\s*[:,/;]\s*`, "g"), "("], //         (#1469: OPSB …  (#1684 / lead X)
  [new RegExp(String.raw`\(${REF} (?=sub-lead)`, "g"), "("], //       (#1263 sub-lead: …)
  [new RegExp(String.raw`\s*[—,-]\s*${REF}(?=\))`, "g"), ""], //      (… — #1437)  (…, #1435)
  [new RegExp(String.raw`,\s*${REF}(?=[);.])`, "g"), ""],
  [new RegExp(String.raw`\b(sub-issue|lead|leads) ${REF}`, "g"), "$1"],
  [new RegExp(String.raw`\bpending ${REF}`, "g"), "pending an open question"],
  [new RegExp(String.raw`\ba lead tracked on ${REF}`, "g"), "an open lead"],
  [new RegExp(String.raw`\b([Tt])racked (?:on|at) ${REF}`, "g"), "$1racked as an open lead"],
  [new RegExp(String.raw`\s+per ${REF}`, "g"), ""],
  [new RegExp(String.raw`\bthe unresolved ${REF} `, "g"), "the unresolved "],
  [new RegExp(String.raw`\bthe ${REF} `, "g"), "the open "],
  [new RegExp(String.raw`\(${REF}\s*[—-]\s*`, "g"), "("], //            (#1380 — the permit's own …)
  [new RegExp(String.raw`\s*->\s*${REF}`, "g"), " pending"], //           (SOS pull -> #1413)
  [new RegExp(String.raw`,\s*${REF}(?=\])`, "g"), ""], //                …the site-plan PDFs, #1470]
  [new RegExp(String.raw`;\s*${REF}(?=[.)])`, "g"), ""], //              …does not appear in it; #1438.)
  [new RegExp(String.raw`[—-]\s*${REF} traced`, "g"), "— a later review traced"],
  [new RegExp(String.raw`(?<=[A-Za-z]) ${REF}(?=\s*[/,;.)]|\s|$)`, "g"), ""], // Urbana #1327 / …

  [new RegExp(String.raw`(?<=[.;])\s*${REF}(?=\))`, "g"), ""], //      …this outfall. #1992)
  [new RegExp(String.raw`,\s*${REF}(?=\))`, "g"), ""], //      (PUE-adjusted, #87)
  // ── tidy what a removal leaves behind ───────────────────────────────────────────────────
  [/\(\s*\)/g, ""],
  [/\(\s*[;,]\s*/g, "("],
  [/[;,]\s*\)/g, ")"],
  [/\s+(\.(?!\.)|[,;)])/g, "$1"],
  [/[ \t]{2,}/g, " "],
];

/** True when `text` still carries workspace wording a reader cannot follow. The oracle the
 *  sweep test holds every committed feed to — widen `readerText`, never this. */
export function hasInternalWording(text: string): string | null {
  text = holdRegisterIds(text);
  const m =
    new RegExp(REF).exec(text) ??
    new RegExp(String.raw`\b${PKG}\b`).exec(text) ??
    /\bwatermark\.[a-z]/.exec(text) ??
    /\b[a-z]+_\*/.exec(text) ??
    new RegExp(FIELD_RE.source).exec(text) ??
    // any other bare field name: snake_case outside a path, a URL or a backticked citation
    /(?<![\w./`-])[a-z]+(?:_[a-z0-9]+)+(?![\w/`]|\.[a-z])/.exec(text);
  return m ? m[0] : null;
}

/** Project an analyst note into reader prose. See the module doc for what it may and may not do. */
export function readerText(text: string): string;
export function readerText(text: string | null | undefined): string | null | undefined;
export function readerText(text: string | null | undefined): string | null | undefined {
  if (!text) return text;
  let out = holdRegisterIds(text).replace(FIELD_RE, (_m, key: string) => FIELD_WORDS[key] ?? key);
  for (const [re, to] of RULES) out = out.replace(re, to);
  return out.replaceAll(HELD, "#").trim();
}

// ── tracker references in prose that is not an analyst note (#2521) ─────────────────────────
//
// `readerText` above is for one register: the working notes the feeds carry. Its work-package and
// field-name rules would be wrong on ordinary prose, where `A1` may be an exhibit. A lead, a
// dataset README or a hypothesis thesis needs only the tracker half, and there the number is
// often load-bearing in the sentence ("recorded in #1451"), so it becomes words that link.

/** Where a tracker number points. */
export const TRACKER_URL = "https://github.com/watermark-directory/the-watermark-directory/issues/";

/** A run of prose; `issue` is set on the words that stand in for a tracker number. */
export interface TrackerPiece {
  text: string;
  issue?: string;
}

const REPO = String.raw`(?:watermark-directory\/the-watermark-directory)?`;
const NOUN = `(?:(?:tracking issue|sub-issue of|sub-issue|issues?|epic|Epic|Issue|Sub-issue of|Sub-issue) )?`;

/** A reference that is only an aside. Dropping it leaves the sentence whole. */
const ASIDES: readonly Rule[] = [
  [new RegExp(String.raw`\s*\((?:cf\. |see )?${NOUN}${REPO}${REF}(?:,\s*${REF})*\)`, "g"), ""],
  [new RegExp(String.raw`\s*[,;—-]\s*${NOUN}${REPO}${REF}(?=[)\]])`, "g"), ""],
  [new RegExp(String.raw`\(${NOUN}${REF}\s*[:,/;—-]\s*`, "g"), "("],
  [new RegExp(String.raw`\(${REF} (?=[a-z])`, "g"), "("],
  // The sweep's own bookkeeping name: `readiness(fort-wayne) epic #1425 research sweep`.
  [
    new RegExp(String.raw`(?:\bthe )?\breadiness\([\w-]+\)(?: epic ${REF})?(?: research sweep)?`, "g"),
    "our research sweep",
  ],
  // An issue named by its topic (`the places sub-issue #1462`) needs only the topic.
  [new RegExp(String.raw`\b([Tt]he (?!tracking )[a-z]+) (?:sub-)?issue ${REF}`, "g"), "$1 issue"],
  // A place with its issue beside it (`Urbana #1327, Troy-Piqua`) is named already.
  [
    new RegExp(
      String.raw`(?<=(?<![.!?] |^)\b(?!(?:See|In|By|To|Per|The|For|Since|Under|Until|From|Epic|Issue|And|Of|On)\b)[A-Z][a-z]+) ${REF}`,
      "g",
    ),
    "",
  ],
];

const TRACKER = new RegExp(String.raw`(?:\b([Tt]he|[Aa]) )?(${NOUN})${REPO}(?<![\w&])${REF}`, "g");

/** True where `text` is a tracker reference and nothing else: the whole of a code span. */
export const isTrackerRef = (text: string): boolean => new RegExp(`^${REF}$`).test(text);

/** The same reference written without its hash: `issue 1461`, `sub-issue 1462`. */
const BARE_ISSUE = /\b([Ii]ssues? )(?=\d{3,4}\b(?![-.]\d))/g;
const withHash = (text: string): string => text.replace(BARE_ISSUE, "$1#");

/** True where `text` still prints a tracker number. The build check's oracle. */
export function trackerRef(text: string): string | null {
  const m = new RegExp(String.raw`(?<![\w&/])${REF}`).exec(holdRegisterIds(withHash(text)));
  return m ? m[0] : null;
}

/**
 * Split prose into runs, with each tracker number replaced by words. Total: prose with no
 * reference comes back as one piece, unchanged. It never touches a register number.
 */
export function splitTrackerRefs(input: string): TrackerPiece[] {
  let text = holdRegisterIds(withHash(input));
  if (text.includes("#") || text.includes("readiness("))
    for (const [re, to] of ASIDES) text = text.replace(re, to);
  const out: TrackerPiece[] = [];
  const push = (piece: TrackerPiece): void => {
    if (piece.text) out.push({ ...piece, text: piece.text.replaceAll(HELD, "#") });
  };
  let at = 0;
  for (const m of text.matchAll(TRACKER)) {
    const before = text.slice(at, m.index);
    const end = m.index + m[0].length;
    const article = m[1];
    // "the #151 referral": the number modifies the next word, so an adjective replaces it.
    const modifies = article !== undefined && !m[2] && /^ [a-z]{4,}/.test(text.slice(end));
    const [first, ...rest] = [...m[0].matchAll(/#(\d+)/g)].map((n) => n[1]);
    push({ text: before });
    let words = modifies ? "tracked" : "tracking issue";
    if (article) push({ text: `${article} ` });
    else {
      const opens = /(?:^|[.!?]\s+|\n\s*)$/.test(text.slice(0, m.index));
      words = `${opens ? "The" : "the"} ${words}`;
    }
    push({ text: words, issue: first });
    // `#1451/#1452` names two issues, and each keeps its own link.
    rest.forEach((issue, i) => {
      push({ text: i === rest.length - 1 ? " and " : ", " });
      push({ text: modifies ? "related" : "another", issue });
    });
    at = end;
  }
  push({ text: text.slice(at) });
  return out;
}

/** `splitTrackerRefs` as a plain string, for an attribute or a title. */
export function withoutTrackerRefs(text: string): string {
  return splitTrackerRefs(text)
    .map((p) => p.text)
    .join("");
}
