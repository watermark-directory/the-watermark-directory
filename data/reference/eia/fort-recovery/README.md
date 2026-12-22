# Fort Recovery · Mercer (fort-recovery) — energy / grid outputs

Per-site onboarding tree for the Fort Recovery · Mercer watershed point (basin: wabash), scaffolded by `watermark onboard fort-recovery` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard fort-recovery` over the Fort Recovery · Mercer `SiteProfile` — EIA-861 (utility retail) · EIA-930 (RTO demand/mix) · EIA v2 API (consumer energy prices).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard fort-recovery` refreshes every connector output; directly: `watermark --site fort-recovery eia` (consumer energy) and `watermark --site fort-recovery grid` (grid profile).
