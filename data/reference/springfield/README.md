# Springfield (springfield) — reference data

Per-site onboarding tree for the Springfield watershed point (basin: great-miami), scaffolded by `watermark onboard springfield` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard springfield` over the Springfield `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER).

## Committed datasets

- **`parcel-assemblage.geojson`** is the **5C Data Centers / Vultr "CMH01"** campus land holding
  (#1411, sub-issue of #1270): **every Clark County parcel standing in the name of
  `CMH01 HOLDINGS LP`**. That is seven parcels, **153.975 ac planar** (UTM 17N):

  | Parcel | Situs | Role | CAMA ac | Planar ac |
  |---|---|---|---|---|
  | `3300700004000071` | 601 Benjamin Dr | campus (former LexisNexis data center), City | 0 (not carried) | 39.278 |
  | `3000700010102008` | S Charleston Pk rear | agricultural, Springfield Twp | 14.04 | 13.054 |
  | `3000700010200001` | S Charleston Pk rear | agricultural, Springfield Twp | 18.58 | 18.350 |
  | `3000700010300002` | 3916 S Charleston Pike | agricultural, Springfield Twp | 24.1 | 23.526 |
  | `3000700010400001` | 780 Titus Ln | agricultural, Springfield Twp | 43.72 | 44.441 |
  | `3000700010400002` | 810 Titus Ln | agricultural (class R), Springfield Twp | 2.5 | 2.501 |
  | `3000700010400013` | 860 Titus Ln | agricultural, Springfield Twp | 12.71 | 12.824 |

  Owner, taxpayer and mailing address (601 Benjamin Dr), class, use, CAUV flag, taxing district,
  neighborhood, appraised values, legal description and last-sale fields are `[verified]` from the
  Clark County auditor CAMA via the `clark_gis` connector (`CLARK_PARCEL_SCHEMA`; county AGOL
  `parcel_joined` FeatureServer layer 0, dataLastEditDate 2026-12-19, read 2026-12-20). The
  recorded responses are under `tests/fixtures/hydrology/clark_gis/`.

  **Membership is a scan, not a guess.** Countywide, owner name and taxpayer name containing
  `CMH`, last-sale buyer containing `CMH0`, and taxpayer street `601 BENJAMIN…` each return
  exactly these seven parcels. No parcel stands in the name of 5C Data Centers, 5C Group, The
  Constant Company, Vultr or Crusoe.

  **It is one contiguous block, and it is larger than the disclosed campus.** The six
  agricultural parcels (115.65 ac CAMA, all CAUV-enrolled, county zoning `A` Agricultural) union
  to one polygon that touches the 601 Benjamin Dr parcel. The public disclosures describe a
  building at 601 Benjamin Dr. Nothing in the record says what the adjoining ~115 ac is for, so
  its use is `[open]`, and this file asserts ownership, not a development plan.

  **What the roll does and does not say about the conveyances.** 601 Benjamin Dr: last sale
  2024-06-06, $3,400,000, `REED ELSEVIER INC` → `CMH01 HOLDINGS LP`, valid. The six agricultural
  parcels carry **no last-sale record**, so when and from whom they came into this name is
  `[open]`, a Recorder pull (#1413).

  **"LP" vs "Inc."** The roll names `CMH01 HOLDINGS LP`. The profile's facility disclosure names
  the Enterprise-Zone counterparty "CMH01 Holdings Inc.". Both are recorded as written. Whether
  they are one entity, and its relation to 5C Data Centers USA, Inc., is `[open]` pending the
  Ohio SOS pull (#1954).

  The geometry drives the `geo/campus` feed, which activates this site's **places** domain, and
  the SSURGO HSG sample (plurality B, drained basis; see
  `data/extracted/springfield/bosc-site-footprint.yaml`).

## Discovered but not wired

The county self-hosts more layers at `ago.clarkcountyohio.gov/ccoarcgis/rest/services`, found
during #1411 discovery: `FS/Zoning` (county township zoning, `TOWNSHIP`/`ZONING`/`ZONINGDESC`),
`WMAS/City_Zoning` (City of Springfield zoning), and older parcel MapServers (`WMAS/Parcels_View`,
`Pivot/Parcel_CAMA_State_Plane`). Neither zoning layer has a `GisZoningSchema` yet, so
`zoning_url` stays `TODO`. The county org is `VYdZ1CPI3COqRVej` (the "Clark County Ohio GeoHub").

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`web/src/lib/sites.ts` `status`/`selectable`, parity-gated).
- County/City **zoning** GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`). The **parcel** GIS is now wired (`CLARK_PARCEL_SCHEMA`, #1411).

## Regenerate

- `parcel-assemblage.geojson`: `watermark --site springfield parcels --owner "CMH01 HOLDINGS"
  --geojson <path>` writes the connector's geometry and five base properties (the layer returns
  601 Benjamin Dr twice, identical geometry, de-duplicated by PIN). The CAMA properties and the
  site `bosc:provenance` are then copied verbatim from the same recorded response
  (`tests/fixtures/hydrology/clark_gis/eae299b0dad44e6b.json`); `planar_acres` comes from
  `watermark.hydrology.geo.parcels_total_acres`. Same shape as Sandusky's and Urbana's files.
- Reach connectors: `watermark onboard springfield`  (or the per-connector commands, with the site selected: `watermark --site springfield derive-low-flows`, `watermark --site springfield nasa-power --write`, etc.)
