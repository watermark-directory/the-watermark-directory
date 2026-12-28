# Springfield (springfield) — subdivision meeting-records registry

Per-site registry of Clark County, Ohio's meeting-holding bodies (the county board, its
Planning Commission, Rural Zoning Commission and BZA, the Central CEDA Regional Planning
Commission and the Transportation Coordinating Committee, the City of Springfield's Commission,
Planning Board and BZA, Springfield Township's trustees, the other city, villages, townships and
school boards) and **where each publishes its minutes/agendas online**. Read per active site by
`watermark.civic` (`registry_path`). Onboarding checklist item 5 (#1270). This peer slug-scopes
under `subdivisions/springfield/`; Lima (the reference build) keeps the flat legacy path.

## Source

Hand-curated, not connector-generated. **Grounded** fields (`name`/`type`/`governing_body`/
`meeting_schedule`/`office`) are transcribed **verbatim** from committed captures under
`data/documents/springfield/reference/` (manifest: `filename-map.yaml`), named in
`meta.grounded_sources` and cited per body by `grounded_from`. Clark County publishes no
consolidated directory of officials, so the set is:

- the Clark County Board of Elections elected-officials roster: every city, village, township
  and school board by name, with each office's contact line and no cadence;
- the county's Board of County Commissioners, Clark County Planning Commission, Rural Zoning
  Commission, Board of Zoning Appeals and Central CEDA Regional Planning Commission pages: each
  body's cadence and place, plus the Zoning Jurisdiction page (who zones where; no bodies);
- the Transportation Coordinating Committee's home page: an hour and a dated list, no day rule;
- the City of Springfield's City Commission page (its cadence), and the JSON archive of the
  city's PrimeGov meeting portal for 2026, the only committed source naming the City Planning
  Board and the City BZA.

**Discovered** fields (`publishing.*`) are a live-web finding with their own
`publishing.discovered:` provenance, folded in BY HAND from
`watermark --site springfield subdivisions discover` (read-only; it never rewrites this file).

## Known gaps & caveats

- **Springfield Township's own pages are not captured.** Its site answered a bot-challenge page
  (HTTP 403) on 2026-12-21, which is not bypassed. The trustees row rests on the BOE roster, and
  the township's own zoning commission and BZA are `[open]`: the county's pages say the township
  zones itself, but no committed source names its zoning bodies. Six of the seven CMH01 parcels
  are in this township.
- **The City Planning Board and City BZA carry no cadence, place or description.** Only the
  PrimeGov archive names them, as a list of dated meetings. The city's "2026 Board Calendars" is
  a download, not captured.
- Township, village and school rows carry only a name, a type, the BOE's office title and its
  contact line: the roster prints no cadence for them. Nine of them have no `publishing` block
  because the roster prints no website for them; they have not been looked at.
- **No row for three school boards or the two ESC boards.** Cedar-Cliff, Fairborn and Yellow
  Springs are listed because some of their voters vote in Clark County; their offices sit outside
  it. The ESC boards are left out by scope rule, as at Wilmington and Sandusky (see
  `meta.county_enumeration`).
- **Which school district covers the campus is only partly grounded.** Ordinance 24-341 names
  Clark-Shawnee LSD as the district notified for 601 Benjamin Dr. The six township parcels'
  district is `[open]`.
- **Discovery picked the wrong page for several rows.** For the five county bodies it proposed
  the Agenda Center's MostRecent route (one document), so each category page is recorded instead.
  For the City Commission it proposed the city's calendar-download page, so the PrimeGov portal
  its "Agendas and Minutes" link points to is recorded. For the TCC it proposed a single event
  page, so `records_url` stays null. Bethel Township's proposal was a single file, so the page
  listing it is recorded.
- **PrimeGov is recorded as `granicus`.** The portal's own footer prints Granicus and discovery
  matched the granicus/legistar signatures. No fetcher reads PrimeGov yet, so a fetch raises.
- `publishing.platform: unknown` without a `discovered:` block = *not yet looked*, never
  *publishes nothing*; a null `records_url` is never evidence of withholding. Five roster websites
  refused or timed out on 2026-12-21 (North Hampton, South Charleston, Tremont City, German and
  Pike townships), and the City's printed address did not connect (it serves
  `springfieldohio.gov`).
- The audit's cadence parser, measured on 2026-12-21, reads the commissioners' schedule as the
  first Wednesday only (it undercounts a weekly board), the City Commission's "Tuesday evenings"
  as weekly, and the CEDA commission's schedule as no cadence at all. The transcriptions are not
  changed to suit it.
- A seeded registry does **not** flip the `record` readiness domain live (#1220). It rises only
  when meetings are actually ingested and summarized.

## Populate

Add a body from a committed source, then `watermark --site springfield subdivisions discover` and
fold the confirmed platforms in. See `docs/onboarding.md` and `src/watermark/civic/CLAUDE.md`.
