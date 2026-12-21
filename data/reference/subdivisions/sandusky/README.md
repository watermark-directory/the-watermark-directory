# Sandusky · Perkins Twp (sandusky) — subdivision meeting-records registry

Per-site registry of Erie County, Ohio's meeting-holding bodies (the county board and the Erie
Regional Planning Commission, Perkins Township's trustees and zoning boards, the City of
Sandusky's Commission and land-use boards, the other cities, villages, townships and school
boards) and **where each publishes its minutes/agendas online**. Read per active site by
`watermark.civic` (`registry_path`). Onboarding checklist item 5 (#1283). This peer slug-scopes
under `subdivisions/sandusky/`; Lima (the reference build) keeps the flat legacy path.

## Source

Hand-curated, not connector-generated. **Grounded** fields (`name`/`type`/`governing_body`/
`meeting_schedule`/`office`) are transcribed **verbatim** from committed captures under
`data/documents/sandusky/reference/` (manifest: `filename-map.yaml`), named in
`meta.grounded_sources` and cited per body by `grounded_from`. Erie County publishes no
consolidated directory of officials, so the set is:

- the Erie County Board of Elections elected-officials roster: every city, village, township
  and school board by name, with each office's contact line and no cadence;
- the county's Board of Commissioners, Commission Meeting Dates/Agenda and Erie Regional
  Planning Commission pages: the county board's office and the ERPC's cadence, place and members;
- Perkins Township's About Administration, Meetings & Minutes, Zoning Commission and Board of
  Zoning Appeals pages: the trustees (no cadence) and the two zoning bodies' cadence and place;
- the City of Sandusky's City Commission, Planning Commission and BZA pages: the Commission's
  cadence, and a time and place (no day) for the other two.

**Discovered** fields (`publishing.*`) are a live-web finding with their own
`publishing.discovered:` provenance, folded in BY HAND from
`watermark --site sandusky subdivisions discover` (read-only; it never rewrites this file).

## Known gaps & caveats

- **The commissioners' cadence is not grounded.** Their meeting rule is Resolution No. 26-01
  (2026-01-07), a PDF linked from the Clerk of the Board's page. It was read on 2026-12-21
  (Monday, Wednesday and Thursday mornings at 9:30 a.m.) but not committed, so the row stays
  null and names it. Filing it is a vault record, not an HTML capture.
- Township, village and school rows carry only a name, a type, the BOE's office title and its
  contact line: the roster prints no cadence for them. Where a body's own page was seen to print
  one (Vermilion Township, Kelleys Island, Huron's Council), it is in the note, not the field.
- **No row for the City of Bellevue or four school boards.** The roster lists them because some
  of their voters vote in Erie County; the bodies sit in neighbouring counties (see
  `meta.county_enumeration`).
- **No row for the two ESC boards, by scope rule.** An educational service center has one
  multi-county board, not a body of this county. That is not a claim about where it sits: North
  Point ESC's Erie subdistrict prints an office in Sandusky.
- **Discovery picked the wrong body's page for four rows.** For the Perkins Zoning Commission and
  BZA it proposed the trustees' Meetings & Minutes page, and for the Sandusky Planning Commission
  and BZA the City Commission's agendas page (site-wide nav links). Each body's own page, which
  lists its own agendas and minutes, is recorded instead.
- `records_url` is left null where the page cannot be tied to one body: Castalia's unnamed Wix
  files, Groton's client-rendered list, Milan Township's one-page-per-year minutes, Edison's
  Diligent Community portal. Florence Township's discovered "records" page is a single calendar
  event.
- `publishing.platform: unknown` without a `discovered:` block = *not yet looked*, never
  *publishes nothing*; a null `records_url` is never evidence of withholding. Three roster
  websites refused or blocked the fetch on 2026-12-21 (Vermilion city 403, Berlin Heights
  connection refused, Kelleys Island schools 403) and one timed out (Vermilion schools).
- The audit's cadence parser reads singular weekday names, so the City Commission's "2nd and 4th
  Mondays" parses to no cadence. The ERPC's "4th Thursday ... (as needed)" is a conditional
  schedule, so it also parses to no cadence and the audit expects no dates for it.
- A seeded registry does **not** flip the `record` readiness domain live (#1220). It rises only
  when meetings are actually ingested and summarized.

## Populate

Add a body from a committed source, then `watermark --site sandusky subdivisions discover` and
fold the confirmed platforms in. See `docs/onboarding.md` and `src/watermark/civic/CLAUDE.md`.
