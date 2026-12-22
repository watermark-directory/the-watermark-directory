# Shalersville · Portage (shalersville) — reference data

Per-site onboarding tree for the Shalersville · Portage watershed point (basin: cuyahoga), scaffolded by `watermark onboard shalersville` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard shalersville` over the Shalersville · Portage `SiteProfile` — per-site authored reference inputs + per-jurisdiction connectors (site geometry, parcels/zoning).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard shalersville`  (or the per-connector commands, with the site selected: `watermark --site shalersville derive-low-flows`, `watermark --site shalersville nasa-power --write`, etc.)
