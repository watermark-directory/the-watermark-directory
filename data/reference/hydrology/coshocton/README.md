# Coshocton (coshocton) — hydrology connector outputs

Per-site onboarding tree for the Coshocton watershed point (basin: muskingum), scaffolded by `watermark onboard coshocton` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard coshocton` over the Coshocton `SiteProfile` — USGS NWIS (7Q10) · NOAA Atlas-14 (corridor DDF) · USDA NRCS SSURGO (dominant HSG) · NASA-POWER (climatology).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard coshocton` refreshes every connector output. Per connector, with the site selected: `watermark --site coshocton nasa-power --write` (climatology); `watermark --site coshocton derive-low-flows` writes the SHARED basin 7Q10 table (`reference/hydrology/low-flow-7q10.derived.yaml`), not this folder.
