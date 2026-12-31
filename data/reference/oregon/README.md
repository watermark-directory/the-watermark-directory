# Oregon (oregon) — reference data

Per-site onboarding tree for the Oregon watershed point (basin: maumee), scaffolded by `watermark onboard oregon` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

[Lucas County Auditor AREIS layer 38](https://lcaudgis.co.lucas.oh.us/gisaudserver/rest/services/AREIS_Web_Map_MIL1/MapServer/38)
supplies the municipal tax map, owner and situs. Both IDs cover one polygon.
The [address comparison](../../../docs/treatment-works.md#oregon-address-and-tax-records)
explains the match to the discharge permit. Regenerate from the repository root.

```sh
uv run watermark --site oregon parcels --parcel 4400434,4400436 --geojson data/reference/oregon/parcel-assemblage.geojson
```

`watermark onboard oregon` over the Oregon `SiteProfile` — per-site authored reference inputs + per-jurisdiction connectors (site geometry, parcels/zoning).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard oregon` only scaffolds this folder; it reads the parcel geometry here and writes none. Site geometry and parcels/zoning come from a per-jurisdiction GIS connector (see `docs/onboarding.md`). The hydrology commands write to `reference/hydrology/`, not here.
