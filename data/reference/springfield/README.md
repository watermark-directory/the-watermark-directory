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
  `CMH`, and taxpayer street `601 BENJAMIN…`, each return exactly these seven parcels. A
  last-sale-buyer scan for `CMH0` returns only the campus parcel: the six agricultural parcels
  carry no last-sale record, so it corroborates the campus conveyance, not the holding. No parcel
  stands in the name of 5C Data Centers, 5C Group, The Constant Company, Vultr or Crusoe.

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
`Pivot/Parcel_CAMA_State_Plane`). The City layer is now wired (`SPRINGFIELD_ZONING_SCHEMA`,
catalog in [`../springfield-gis/`](../springfield-gis/README.md)); the county township layer is
not. The county org is `VYdZ1CPI3COqRVej` (the "Clark County Ohio GeoHub").

## Known gaps & caveats

- Onboarding seed — every value except the PJM ATSI LMP ($45.84/MWh) was reviewed against a
  cited source before promotion (2026-12-21; `data/extracted/springfield/ONBOARDING.md`,
  "Reference-value review"). The LMP matches only its recorded fixture: PJM's live pull returned
  HTTP 401 (#2343).
- **Zoning:** the City's districts are wired (`SPRINGFIELD_ZONING_SCHEMA`, City limits only).
  The six township parcels are zoned on the county layer, which is not wired. The **parcel**
  GIS is wired (`CLARK_PARCEL_SCHEMA`, #1411).
- ⚠️ **Geometry and CAMA must come from one pull.** The committed CAMA properties were copied
  from the recorded response `tests/fixtures/hydrology/clark_gis/eae299b0dad44e6b.json`,
  `fetched_at` **2026-12-20T18:41:56Z** (layer dataLastEditDate 2026-12-19). A live connector
  pull refreshes the geometry but not that fixture. When the geometry is refreshed, re-record the
  fixture from the same pull before copying any CAMA value again, and update `read` in the
  provenance; otherwise the file mixes two roll dates.

## Regenerate

- `parcel-assemblage.geojson` is built in three layers. Write the first to a scratch path, never
  to the committed one: it is the input to a reviewed file, not a replacement for it.
  - **Connector (regenerable).** `watermark --site springfield parcels --owner "CMH01 HOLDINGS"
    --geojson <scratch>.geojson` writes the geometry and the five base properties (`parcel_id`,
    `owner`, `situs_address`, `owner_mailing_address`, `transfer_date`). The layer returns 601
    Benjamin Dr twice with identical geometry; the connector drops the exact repeat, so the
    output is seven features.
  - **Derived (mechanical, from the recorded response).** The CAMA properties are copied
    verbatim per PIN from `tests/fixtures/hydrology/clark_gis/eae299b0dad44e6b.json`
    (`payload.features[].properties`): `taxpayer_name`, `cama_acres_reported` (`PPAcres`),
    `class` (`PPClassCode`), `land_use` (`PPClassNumber`), `has_cauv` (`PPHasCAUV` as a
    boolean), `tax_district` (`TAXID`), `neighborhood` (`Nbhd`), `map_number`, the three
    appraised values, `legal_description` (`Legal1` + `Legal23`), and the `last_sale_*` /
    `valid_sale` fields. `acres` is `PPAcres`, except null on the City parcel, whose 0 means "not
    carried". `planar_acres` and `total_planar_acres` come from
    `watermark.hydrology.geo.parcels_total_acres` (UTM 17N); `total_cama_acres_farm` sums `acres`
    over the six township parcels; `count`, `distinct_parcels` and `parcel_ids` are counted.
  - **Authored (reviewed prose, not regenerable).** `parcel_role` on each feature, and the
    `bosc:provenance` `subject` and `caveats`. These record findings (contiguity, the scans, the
    LP-vs-Inc. question, the zoning read) and are edited by hand when a finding changes, never
    produced by a pull.

  Same shape as Sandusky's and Urbana's files.
- Reach connectors: `watermark onboard springfield`  (or the per-connector commands, with the site selected: `watermark --site springfield derive-low-flows`, `watermark --site springfield nasa-power --write`, etc.)
