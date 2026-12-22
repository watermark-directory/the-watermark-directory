# Fremont · Clyde (fremont) — economics baseline outputs

Per-site onboarding tree for the Fremont · Clyde watershed point (basin: sandusky), scaffolded by `watermark onboard fremont` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard fremont` over the Fremont · Clyde `SiteProfile` — US Census · BLS QCEW (county economic baseline).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard fremont` refreshes every connector output; directly: `watermark --site fremont economics`.
