# Springfield GIS — committed reference data

City of Springfield (Clark County, OH) GIS layers for the Springfield watershed point
(`watermark.sites` `springfield`, #1270). Schema-driven via the per-site `gis_*` field-maps; see
[`docs/onboarding.md`](../../../docs/onboarding.md) and
[`src/watermark/connectors/gis_schema.py`](../../../src/watermark/connectors/gis_schema.py). The
campus parcel geometry lives in [`../springfield/`](../springfield/README.md), not here.

## `zoning-districts.yaml` — zoning-district catalog

- **Source:** the City's zoning layer on the county's ArcGIS Enterprise,
  `WMAS/City_Zoning` MapServer layer 0 "Springfield City Zoning" (`SPRINGFIELD_ZONING_SCHEMA`).
  Pulled 2026-12-21; codes verbatim from the `Zone` field.
  `source_url`: <https://ago.clarkcountyohio.gov/ccoarcgis/rest/services/WMAS/City_Zoning/MapServer/0>
- **What it is:** 30 zoning codes over 16,268 polygons, with the polygon count of each. A
  polygon count is not an area or a parcel count.

### Known gaps & caveats

- **City limits only, and polygon-only.** No parcel-id field, so
  `watermark --site springfield zoning --parcel` refuses; the catalog is the supported read.
  Unincorporated township land is zoned on the county's `FS/Zoning` FeatureServer layer 0,
  which is not wired (a profile holds one `gis_zoning`).
- **Currency is bounded by the layer's own fields, not stated.** The layer reports no editing
  info. Its latest `Edit_Date` is 2025-07-23 and its latest `Ord_Date01` is 2025-07-01
  (Ord. 25-184). A map amendment after mid-2025 may not be drawn yet.
- **Codes are kept as spelled.** Variants of one district appear (`CITY C-DT` / `CITY_C-DT`,
  `CITY R-HD` / `R-HD`), and 78 `TWP`-prefixed polygons sit inside the City layer. Neither is
  merged or explained here.

### What it says about the CMH01 holding (read 2026-12-21)

A point query at each holding parcel's vertex centroid
(`../springfield/parcel-assemblage.geojson`):

| Parcel | Layer | District |
|---|---|---|
| `3300700004000071` (601 Benjamin Dr, City) | City `WMAS/City_Zoning` | `CITY I-LI` (`Zonedesc` `CITY M-1`); no ordinance number on the polygon |
| the six Springfield Twp parcels | County `FS/Zoning` | `A`, Agricultural District, township `Springfield` |

The six township parcels fall in no City polygon. These are layer readings `[reference]`, not
the zoning instruments: neither layer names the ordinance or resolution that drew the polygon,
and the county layer carries no edit date at all.

## Regenerate

- `watermark --site springfield zoning --districts` (writes `zoning-districts.yaml` here).
