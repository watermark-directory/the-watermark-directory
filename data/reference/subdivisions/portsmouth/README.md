# Portsmouth · Green Twp (portsmouth) — subdivision meeting-records registry

Per-site registry of Scioto County, Ohio's meeting-holding bodies (the county board, its Land
Bank, Health Department and Planning Commission, the Southern Ohio Port Authority, the City of
Portsmouth's council, four villages, sixteen townships with Green Township among them, and twelve
school boards) and **where each publishes its minutes/agendas online**. Read per active site by
`watermark.civic` (`registry_path`). Onboarding checklist item 5 (#2256). This peer slug-scopes
under `subdivisions/portsmouth/`; Lima (the reference build) keeps the flat legacy path.

## Source

Hand-curated, not connector-generated. **Grounded** fields (`name`/`type`/`governing_body`/
`meeting_schedule`/`office`) are transcribed **verbatim** from committed captures under
`data/documents/portsmouth/reference/` (manifest: `filename-map.yaml`), named in
`meta.grounded_sources` and cited per body by `grounded_from`. Scioto County publishes no
directory of officials as a page of its own, so the set is:

- the Scioto County Board of Elections elected-officials roster: every city, village, township
  and school board by name and seat count, an office line for county offices only, and no
  cadence;
- the Scioto County website, `sciotocountyoh.com`. It renders client-side, so its HTML is an
  empty shell and its text is in the JavaScript bundle the shell loads. Both are captured; the
  bundle grounds a five-row meeting table (body, schedule, location) and the commissioners'
  mailing address.

**Discovered** fields (`publishing.*`) are a live-web finding with their own
`publishing.discovered:` provenance, folded in BY HAND from
`watermark --site portsmouth subdivisions discover` (read-only; it never rewrites this file).

## Known gaps & caveats

- **Cadence is grounded for five bodies only** (the commissioners, Land Bank, Health
  Department, Planning Commission, Southern Ohio Port Authority). Every roster-only row carries
  `meeting_schedule: null` and `office: null`. The roster's lines for local offices are
  officeholders' home addresses, which the registry never transcribes.
- **Green Township has no website** that a search found on 2026-12-21; its trustees' row rests on
  the roster alone.
- **The Planning Commission's full name** is not printed (the county table says "Planning
  Commission"), so whether it is a county or regional commission is `[open]`.
- **Discovery is folded in for the county board only** (platform `unknown`: the site's HTML
  shell carries no fingerprint). No other body has a homepage on record to probe.
- `publishing.platform: unknown` = *not yet looked* unless a `discovered:` block says it was
  looked at; never *publishes nothing*. A null `records_url` is never evidence of withholding.
- A seeded registry does **not** flip the `record` readiness domain live (#1220): it rises only
  when meetings are actually ingested and summarized.

## Populate

Re-capture a roster under `data/documents/portsmouth/reference/` (recording it in
`filename-map.yaml`), transcribe bodies by hand, then run
`watermark --site portsmouth subdivisions discover` and fold confirmed platforms in. See
`docs/onboarding.md` and `src/watermark/civic/CLAUDE.md`.
