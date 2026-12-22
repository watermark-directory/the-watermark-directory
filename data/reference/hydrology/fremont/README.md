# Fremont · Clyde (fremont) — hydrology connector outputs

Per-site onboarding tree for the Fremont · Clyde watershed point (basin: sandusky), scaffolded by `watermark onboard fremont` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard fremont` over the Fremont · Clyde `SiteProfile` — USGS NWIS (7Q10) · NOAA Atlas-14 (corridor DDF) · USDA NRCS SSURGO (dominant HSG) · NASA-POWER (climatology).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard fremont` refreshes every connector output. Per connector, with the site selected: `watermark --site fremont nasa-power --write` (climatology); `watermark --site fremont derive-low-flows` writes the SHARED basin 7Q10 table (`reference/hydrology/low-flow-7q10.derived.yaml`), not this folder.
