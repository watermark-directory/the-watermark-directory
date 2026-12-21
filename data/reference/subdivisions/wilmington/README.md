# Wilmington (wilmington) — subdivision meeting-records registry

Per-site registry of Clinton County, Ohio's meeting-holding bodies (the county board and its
appointed boards, the City of Wilmington's Council and land-use boards, the villages, townships
and school boards) and **where each publishes its minutes/agendas online**. Read per active site
by `watermark.civic` (`registry_path`). Onboarding checklist item 5 (#1277).

## Source

Hand-curated, not connector-generated. **Grounded** fields (`name`/`type`/`governing_body`/
`meeting_schedule`/`office`) are transcribed **verbatim** from committed captures under
`data/documents/wilmington/reference/` (manifest: `filename-map.yaml`), named in
`meta.grounded_sources` and cited per body by `grounded_from`. Clinton County publishes no
consolidated directory of officials, so the set is:

- the Clinton County Board of Elections elected-officials roster: every city, village, township
  and school board by name, with no cadence;
- the county's own Commissioners, County Boards and Directory pages, and the Regional Planning
  Commission's home page: the county board's and the appointed boards' cadence and office;
- the City of Wilmington's Public Meetings, Council, Planning Commission and BZA pages: the
  bodies, with no cadence.

**Discovered** fields (`publishing.*`) are a live-web finding with their own
`publishing.discovered:` provenance, folded in BY HAND from
`watermark --site wilmington subdivisions discover` (read-only; it never rewrites this file).

## Known gaps & caveats

- **No city body has a grounded cadence.** The city's pages print none; its calendar lists dated
  meetings, and the Planning Commission meets only when it has agenda items. The cadence is in
  the City's codified ordinances / council rules, not yet committed.
- Township, village and most school rows carry only a name, a type and the BOE's office title:
  the roster prints no cadence and no meeting place for them.
- `publishing.platform: unknown` without a `discovered:` block = *not yet looked*, never
  *publishes nothing*; a null `records_url` is never evidence of withholding.
- Neither county-run minutes route yields a document as of 2026-12-21. The commissioners'
  archive page is empty both as served and when rendered in a full browser. The Port Authority's
  minutes link answers 301 to its own homepage (see `clinton-county-port-authority` in the
  registry). Both are dated route findings, not evidence of withholding: the pull is a records
  request.
- The RPC's `/minutes` and `/agendas-1` pages mix three bodies (Full Commission, Executive
  Committee, Land Bank), and the generic fetcher assigns no body per document. So the RPC row
  carries **no** `records_url` until a body-aware route exists; the pages are named in its note.
- A seeded registry does **not** flip the `record` readiness domain live (#1220). It rises only
  when meetings are actually ingested and summarized.

## Populate

Add a body from a committed source, then `watermark --site wilmington subdivisions discover` and
fold the confirmed platforms in. See `docs/onboarding.md` and `src/watermark/civic/CLAUDE.md`.
