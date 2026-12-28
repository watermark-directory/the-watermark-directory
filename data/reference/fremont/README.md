# Fremont · Clyde (fremont) — reference data

Per-site onboarding tree for the Fremont · Clyde watershed point (basin: sandusky), scaffolded by `watermark onboard fremont` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard fremont` over the Fremont · Clyde `SiteProfile` — per-site authored reference inputs + per-jurisdiction connectors (site geometry, parcels/zoning).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard fremont` only scaffolds this folder; it reads the parcel geometry here and writes none. Site geometry and parcels/zoning come from a per-jurisdiction GIS connector (see `docs/onboarding.md`). The hydrology commands write to `reference/hydrology/`, not here.
