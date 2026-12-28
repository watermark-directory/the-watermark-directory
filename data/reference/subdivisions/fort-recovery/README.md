# Fort Recovery · Mercer (fort-recovery) — subdivision meeting-records registry

Per-site registry of Fort Recovery · Mercer's meeting-holding bodies (townships, municipalities, meeting-holding special districts) and **where each publishes its minutes/agendas online**. Scaffolded empty by `watermark onboard fort-recovery` (#1524); read per active site by `watermark.civic` (`registry_path`). This peer slug-scopes under `subdivisions/fort-recovery/`; Lima (the reference build) keeps the flat legacy path.

## Source

Hand-curated, not connector-generated. **Grounded** fields (`name`/`type`/`governing_body`/`meeting_schedule`/`office`) are transcribed **verbatim** from a committed Fort Recovery · Mercer-area county-published roster named in `meta.grounded_sources` (`grounded_from` per body) — never from outside knowledge. **Discovered** fields (`publishing.*`) are a live-web finding with their own `publishing.discovered:` provenance, folded in BY HAND from `watermark --site fort-recovery subdivisions discover` (read-only; it never rewrites this file).

## Known gaps & caveats

- **Scaffolded empty** — enumerate the county's bodies before promotion. An empty registry is honest, never a finding of "publishes nothing."
- `publishing.platform: unknown` means no platform is fingerprinted — not yet looked, or looked at and blocked / an unrecognized CMS — never *publishes nothing*. Whether a body has been looked at is the presence of `publishing.discovered` (`Registry.undiscovered()`). A null `records_url` is never evidence of withholding.
- An empty/seeded registry does **not** flip the `record` readiness domain live (#1220). That domain goes live on the site's extracted corpus — at least two extracted `records` items (`watermark.site.readiness.RECORD_LIVE_THRESHOLD`), of any kind — and a civic registry or meeting summaries are not part of that count.

## Populate

Enumerate bodies by hand from a committed roster, and record each body's homepage (`publishing.website`) before sweeping: with no argument, `watermark --site fort-recovery subdivisions discover` probes only bodies with a homepage on record, so a body whose homepage is null is silently not looked at. Probe one of those directly with `watermark --site fort-recovery subdivisions discover <body-slug> --url <homepage>`. Fold the confirmed platforms in by hand. See `docs/onboarding.md` and `src/watermark/civic/CLAUDE.md`.
