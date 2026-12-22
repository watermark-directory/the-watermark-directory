# Sandusky · Perkins Twp (sandusky) — hydrology connector outputs

Per-site onboarding tree for the Sandusky · Perkins Twp watershed point (basin: sandusky), scaffolded by `watermark onboard sandusky` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard sandusky` over the Sandusky · Perkins Twp `SiteProfile` — USGS NWIS (7Q10) · NOAA Atlas-14 (corridor DDF) · USDA NRCS SSURGO (dominant HSG) · NASA-POWER (climatology).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard sandusky`  (or the per-connector commands, with the site selected: `watermark --site sandusky derive-low-flows`, `watermark --site sandusky nasa-power --write`, etc.)
