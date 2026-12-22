# Portsmouth · Green Twp (portsmouth) — reference data

Per-site onboarding tree for the Portsmouth · Green Twp watershed point (basin: little-scioto-tygarts), scaffolded by `watermark onboard portsmouth` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard portsmouth` over the Portsmouth · Green Twp `SiteProfile` — per-site authored reference inputs + per-jurisdiction connectors (site geometry, parcels/zoning).

## Committed datasets

- **`parcel-assemblage.geojson`** is the **Project Dazzler** land holding (#2256): **every Scioto
  County parcel standing in the name of `TILTED GATE LLC`**, the permittee on Ohio EPA final air
  PTI P0140356. That is 26 parcels in Green Township (taxing district 06), **712.944 ac planar**
  (UTM 17N) against 703.617 ac on the roll:

  | Parcel | Situs | Conveyance | Transfer | CAMA ac | Planar ac |
  |---|---|---|---|---|---|
  | `06-0001.000` | 0 GALLIA PIKE | 72 | 2026-01-28 | 59.58 | 59.551 |
  | `06-0001.002` | 3485 GALLIA PIKE | E1377 | 2026-12-17 | 1.3 | 1.439 |
  | `06-0274.001` | 140 RAIKE LN | 1078 | 2026-10-30 | 0.427 | 0.438 |
  | `06-1041.000` | 3640 GALLIA PIKE | 71 | 2026-01-28 | 480.732 | 477.092 |
  | `06-1042.000` | 0 RAIKE LN | 71 | 2026-01-28 | 23.3 | 21.451 |
  | `06-1045.000` | 2997 GALLIA PIKE | 71 | 2026-01-28 | 54.67 | 52.686 |
  | `06-1047.000` | 3197 GALLIA | 71 | 2026-01-28 | 23.24 | 22.660 |
  | `06-1048.000` | 0 BRAUNLIN RD | 71 | 2026-01-28 | 31.2 | 38.512 |
  | `06-1051.000` | 0 BRAUNLIN RD | 71 | 2026-01-28 | 6.19 | 6.055 |
  | `06-1052.000` | 0 BRAUNLIN RD | 71 | 2026-01-28 | 19.19 | 22.821 |
  | `06-1420.000` | 56 POPLAR ST | 72 | 2026-01-28 | 0 (not carried) | 0.325 |
  | `06-1446.000` | 345 IRONTON AVE | 72 | 2026-01-28 | 0.407 | 0.642 |
  | `06-1480.000` | 25 POPLAR ST | 72 | 2026-01-28 | 0 (not carried) | 0.212 |
  | `06-1656.000` | 58 WALNUT ST | 72 | 2026-01-28 | 0 (not carried) | 0.438 |
  | `06-1664.000` | 2734 GALLIA | 72 | 2026-01-28 | 0.967 | 1.189 |
  | `06-1668.000` | 2734 GALLIA PIKE | 72 | 2026-01-28 | 0 (not carried) | 1.049 |
  | `06-2224.000` | 2908 GALLIA PIKE | 72 | 2026-01-28 | 0 (not carried) | 1.014 |
  | `06-2295.000` | 2814 GALLIA PIKE | 72 | 2026-01-28 | 0 (not carried) | 0.680 |
  | `06-2296.000` | 2844 GALLIA PIKE | 72 | 2026-01-28 | 0.7605 | 0.832 |
  | `06-2322.000` | 287 IRONTON AVE | 72 | 2026-01-28 | 0 (not carried) | 0.968 |
  | `06-2325.000` | 35 POPLAR ST | 72 | 2026-01-28 | 0.243 | 0.318 |
  | `06-2751.000` | 369 IRONTON AVE | 72 | 2026-01-28 | 0 (not carried) | 0.428 |
  | `06-2754.000` | 26 POPLAR ST | 72 | 2026-01-28 | 0.4028 | 0.529 |
  | `06-2795.000` | 140 PINE ST | 72 | 2026-01-28 | 0 (not carried) | 0.219 |
  | `06-2809.000` | 0 MAPLE ST | 72 | 2026-01-28 | 0 (not carried) | 0.383 |
  | `06-2846.000` | 2801 GALLIA PIKE | 72 | 2026-01-28 | 1.008 | 1.012 |

  Owner, deeded owner, taxpayer and mailing address, situs, class code, acreage, district,
  neighborhood, market and CAUV values, legal description and the last-sale, conveyance and deed
  volume/page fields are `[verified]` from the Scioto County auditor CAMA via the `scioto_gis`
  connector (`SCIOTO_PARCEL_SCHEMA`; the county engineer's OneView `ParcelDocuments` MapServer
  layer 0, read 2026-12-21; the layer publishes no edit date). The recorded response is
  `tests/fixtures/hydrology/scioto_gis/b154fff6bd4b9207.json`.

  **Membership is a scan of the roll, not a guess.** Countywide, owner name, deeded owner and taxpayer name
  containing `TILTED`, and owner mailing street `CENTERVILLE` in Wilmington, each return exactly
  these 26 parcels. No parcel stands in a name containing `DAZZLER`.

  **What it corroborates.** The site coordinate in the Dazzler stormwater application
  (38.606686, -82.839197) lies inside the holding.

  **What it does not say.**
  - **Sale amounts are whole-conveyance totals**, repeated on every parcel in the conveyance:
    $99,430,875 over 29 properties (conveyance 71, deed vol 956 p 51) and $8,899,000 over 33
    (conveyance 72), both 2026-01-28. Never sum `last_sale_amount`.
  - **The grantors come from the Recorder's index, not this layer.** The Scioto County
    Recorder's public index (Fidlar AVA, read 2026-12-21) names VIRGINIA HOLDING CORPORATION on
    deed 956/51 (2026R-0533) and NORFOLK RAILWAY COMPANY on 956/75 (2026R-0534). Both are dated
    2025-12-30 and recorded 2026-01-29, with $1.00 consideration on the index. No deed image was
    read, so their contents are `[open]`.
  - **The roll and the recorder disagree.** On 2026-12-21 the index showed deeds to Tilted Gate
    for seven parcel IDs that the layer did not show in that name (06-1410, 06-0274.002, 06-0178,
    06-0179, 06-0661, 06-0001.001 and 06-2998). Why is `[open]` (a roll lag, a later conveyance
    out, or a renumbering), so the file is not shown to be either a floor or the whole holding.
  - **The permit's halls are not placed on parcels.** The holding is two principal blocks, an
    eastern ~485 ac and a western ~225 ac, separated by a 7.7 m strip outside it. The PTI's
    Response to Comments puts DC1/DC2 east of Gallia Pike and DC3/DC4 west; which parcels carry
    which is `[open]`.
  - **The boundary is the recorded ownership holding**, not a surveyed disturbance footprint or a
    site plan.
  - **Ten small lots read 0 acres on the roll.** On those features `acres` is null and
    `cama_acres_reported` keeps the 0; their size is the planar figure only.
  - **Class codes are verbatim.** No land-use reading of them is asserted.

## Discovered but not wired

- **OGRIP statewide parcels** (the `OHIO_STATEWIDE_PARCEL_SCHEMA` layer the profile pointed at
  before #2256) carry no owner field, and at this footprint served a 2023 snapshot that still
  showed the pre-sale owner. The county's own layer replaces it.
- **The county server is ArcGIS 10.3.** It refuses `f=geojson` and result pagination. The schema
  declares `geometry_format="esri_json"` and `supports_pagination=False`, and the connector
  converts Esri rings to GeoJSON itself. A query that would be truncated is **refused**, never
  silently cut short.

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

- `parcel-assemblage.geojson` is built in three layers. Write the first to a scratch path, never
  to the committed one: it is the input to a reviewed file, not a replacement for it.
  - **Connector (regenerable).** `watermark --site portsmouth parcels --owner "TILTED GATE"
    --geojson <scratch>.geojson` writes the geometry and the five base properties (`parcel_id`,
    `owner`, `situs_address`, `owner_mailing_address`, `transfer_date`).
  - **Derived (mechanical, from the recorded response).** The CAMA properties are copied
    verbatim per parcel from `tests/fixtures/hydrology/scioto_gis/b154fff6bd4b9207.json`
    (`payload.features[].attributes`, `SciotoParcels.`-qualified). `acres` is `Acres`, except
    null where the roll reads 0. `planar_acres` and `total_planar_acres` come from UTM 17N areas,
    the same basis as `watermark.hydrology.geo.parcels_total_acres`. `count`,
    `distinct_parcels`, `parcel_ids` and `total_cama_acres` are counted.
  - **Authored (reviewed prose, not regenerable).** `parcel_role` on each feature, and the
    `bosc:provenance` `subject` and `caveats`. These record findings and are edited by hand when
    a finding changes, never produced by a pull.

  Same shape as Springfield's, Sandusky's and Urbana's files.
- Reach connectors: `watermark onboard portsmouth`  (or the per-connector commands, with the site selected: `watermark --site portsmouth derive-low-flows`, `watermark --site portsmouth nasa-power --write`, etc.)
