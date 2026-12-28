# Tiffin (tiffin) — reference data

Per-site onboarding tree for the Tiffin watershed point (basin: sandusky), scaffolded by `watermark onboard tiffin` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard tiffin` over the Tiffin `SiteProfile` — per-site authored reference inputs + per-jurisdiction connectors (site geometry, parcels/zoning).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard tiffin`  (or the per-connector commands, with the site selected: `watermark --site tiffin derive-low-flows`, `watermark --site tiffin nasa-power --write`, etc.)
