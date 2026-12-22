# Springfield (springfield) — hydrology connector outputs

Per-site onboarding tree for the Springfield watershed point (basin: great-miami), scaffolded by `watermark onboard springfield` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard springfield` over the Springfield `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard springfield`  (or the per-connector commands, with the site selected: `watermark --site springfield derive-low-flows`, `watermark --site springfield nasa-power --write`, etc.)
