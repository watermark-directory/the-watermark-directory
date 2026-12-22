# Sandusky · Perkins Twp (sandusky) — reference data

Per-site onboarding tree for the Sandusky · Perkins Twp watershed point (basin: sandusky), scaffolded by `watermark onboard sandusky` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard sandusky` over the Sandusky · Perkins Twp `SiteProfile` — per-site authored reference inputs + per-jurisdiction connectors (site geometry, parcels/zoning).

## Committed datasets

- **`parcel-assemblage.geojson`** is the **Aligned Data Centers NEO-01** campus land holding
  (#1375, sub-issue of #1283): the **one Erie County parcel standing in the name of
  `ALIGNED DATA CENTERS NEO PROPCO LLC`**, `32-01325.000` at **2509 Hayes Ave**, Perkins Township,
  the former KBI/GM bearing plant. **128.6567 ac deeded / 129.647 ac planar** (UTM 17N). Owner,
  deeded name, taxpayer, owner mailing address (2800 Summit Ave, Plano TX), class, land use,
  tax/school district, appraised values and legal description are `[verified]` from the Erie County
  auditor CAMA via the `erie_gis` connector (`ERIE_PARCEL_SCHEMA`; county GIS `WMAS/Parcels`
  MapServer layer 0, tax year 2025, read 2026-12-18). The recorded responses are under
  `tests/fixtures/hydrology/erie_gis/`.

  **Membership is a scan, not a guess.** Countywide, the owner name, the deeded name and the owner
  or taxpayer mailing address (`2800 SUMMIT AVE`) each return exactly this one parcel for
  `ALIGNED` or `PROPCO`. The holding is a single parcel, not an assemblage of several.

  **The reported "129 acres" now has an instrument behind it.** The register's ~129 ac
  (`data/extracted/sandusky/data-centers.md`, `[reference]` until now) matches 128.6567 ac CAMA
  and 129.647 ac planar. Neither figure is adjusted to the other. The legal description reads
  `23-6-3 FROM PIKE TO RR ECT 10.0182A, 128.6567A` verbatim; what the 10.0182 ac refers to is
  `[open]`.

  **What this layer cannot tell you: the conveyance to Aligned.** The CAMA last-sale fields read
  **2008-08-13, $25,500,000, conveyance 914, general warranty deed**, with deed volume/page blank.
  That is fifteen years before the township minutes record the KBI property's transfer
  (2023-11-14). So the committed `transfer_date` is the roll's last-sale date and **not** the
  Aligned acquisition. The KBI → Aligned instrument (date, grantor, consideration, recorder number)
  is `[open]`, a Recorder pull. The reported ~$52M price stays `[reference]`: this record neither
  confirms nor contradicts it.

  **A county TIF.** The auditor classes the parcel `Abatement`, land use
  `741-COUNTY TAX INCREMENT FINANCING (5709.78)` (`[verified]` as the roll's classification). The
  TIF resolution, its term and any school compensation are not in the corpus (`[open]`). The CAMA
  neighborhood is coded `43224-ALLIED DATA CENTER` (sic), and that neighborhood holds only this
  parcel.

  **Why not OGRIP.** This site previously pointed at the OGRIP statewide parcels view scoped to
  `County='Erie'`. That view carries the same parcel (`LocalParcelID 3201325000`, 128.66 ac) but
  its owner field is redacted and its Erie slice is `CurrentTo` **2023-06-29**, before the transfer.
  At that date the mailing label was a Lombard IL address. It could never name Aligned, which is
  Sidney's situation again (#1379).

  ⚠️ **The county serves this layer from its `arcgisdev` ArcGIS Server.** On 2026-12-18 the
  `arcgis` and `arcgis1` instances listed the `WMAS` services empty or "not started". The county's
  own AGOL item `ErieOH_Parcels` (owner `ECGISAB_Admin`) points at `arcgisdev`. If a re-pull fails,
  check whether the service has moved to the production instance before concluding it is gone.

  The geometry drives the `geo/campus` feed, which activates this site's **places** domain, and the
  SSURGO HSG sample: C/D, recorded in `data/extracted/sandusky/bosc-site-footprint.yaml`, where
  18 of 28 sample points fall on unrated Udorthents fill.

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City **zoning** GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`). The **parcel** GIS is now wired (`ERIE_PARCEL_SCHEMA`, #1375).

## Regenerate

- `parcel-assemblage.geojson`: `watermark --site sandusky parcels --owner "ALIGNED DATA CENTERS"
  --geojson data/reference/sandusky/parcel-assemblage.geojson` writes the connector's geometry and
  five base properties. The CAMA properties (`acres`, `class`, `land_use`, the districts,
  appraised values, `legal_description`, the `last_sale_*` fields) and the site
  `bosc:provenance` are then copied verbatim from the same recorded response
  (`tests/fixtures/hydrology/erie_gis/d2d06fbe9dd4efe3.json`); `planar_acres` comes from
  `watermark.hydrology.geo.parcels_total_acres`. That is the same shape as Van Wert's and Urbana's
  files.
- Reach connectors: `watermark onboard sandusky` (or the per-connector commands, with the site selected: `watermark --site sandusky derive-low-flows`, `watermark --site sandusky nasa-power --write`, etc.)
