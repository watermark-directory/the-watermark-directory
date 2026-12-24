---
scope: network
scope_note: >-
  What the R.C. 1521.05 well-log database is, how a county census is pulled out of it, what the
  columns mean and where the logs are unreliable — all true wherever the connector is pointed.
  The county, the well population and every headline figure are the reading site's own, and each
  site's are written up beside this file under instances/.
---

# Ohio water-well-log census (Ohio DNR, Division of Water Resources)

Per-county censuses of logged water wells, pulled from the **Ohio DNR, Division of
Water Resources** well-log database. Under **R.C. 1521.05** every water-well
contractor files a **completion / sealing log** with the Division; the (nightly-
refreshed) database is published as a public **ArcGIS MapServer** — one point per
well. Every location, depth, aquifer, static level, and reported yield here was
returned by the DNR's own public service — nothing is fabricated, inferred, or
backfilled. Regenerate a county with `watermark waterwells --county <name>`
(defaults to the active site's county).

This is the **groundwater** peer of the surface-water supply model
(`watermark.hydrology.supply`). The census is the population of private and public
wells whose **static water levels** and **reported yields** are the empirical basis
for an `[inference]` aquifer-parameter estimate (`watermark.hydrology.aquifer`) and
the well-**drawdown** ("cone of depression") thread the data-center cooling
withdrawal implicates — the "area well concerns" that surface in the PAAC board
record (2026-03-30). It is **not** a withdrawal registry: for who is *licensed* to
withdraw >100,000 gpd, see the sibling `data/reference/ohio-water-withdrawal/`.

The same files carry the impact study's **groundwater baseline** (#2419,
`watermark.site.study_baseline`): the county's logged wells, their depths and rest levels and
the aquifer materials they tap, shown for the place whether or not a project is disclosed
there. A site whose county has no census here reads a stated gap.

## Source

The DNR publishes the well-log database as a public **ArcGIS MapServer**:

```text
https://gis2.ohiodnr.gov/arcgis/rest/services/DSW_Services/waterwells/MapServer
```

with a single well-point layer:

| id | role |
|----|------|
| 0 | well-log points — use type, aquifer, total depth, static water level, reported test yield, casing, coordinates |

The interactive **Water Well Locator** at `waterwells.ohiodnr.gov` is the human
front-end over the same well-log database (and links each well to its scanned
drilling-report PDF).

## Method

`fetch_county(county)` runs one query: layer 0 filtered to `COUNTY = '<COUNTY>'`
(the service stores the county uppercase), fields selected **by name** (never
index), paged at 1,000 (the hosted `maxRecordCount`) to completion on
`exceededTransferLimit`. Values are passed through verbatim; a blank field is an
empty cell, never a fabricated 0. Wells are OBJECTID-sorted, so an unchanged pull
regenerates byte-identical CSV.

## Files

A flat well census is naturally tabular, so it lands as **CSV** (one row per well,
provenance in this README) — the EPA-ECHO reference-dataset convention, not the
nested-YAML shape the WWFRP registry needs.

One CSV per county, named for the county (`allen.csv`, `shelby.csv`), plus any committed
campus dewatering wellfield. Which counties are committed, and what each census contains,
is in the per-site notes under `instances/` — this file is about the source, not about a
place.

A file is named for the **county**, not the site that reads it: `sandusky.csv` is Sandusky
County's and belongs to the `fremont` site, while the `sandusky` site sits in Erie County and
reads `erie.csv`. Each site's note is named for the site.

Every registered Ohio site has its own county's census on file. Two were pulled for a reviewed
groundwater question; the other 36 were pulled in one pass on 2026-12-24 (#2419) so that a
site's groundwater **place baseline** has a record to read whether or not a project is
disclosed. Those 36 are **bulk pulls, not reviewed readings**: 265,587 wells of which none has
been examined against a site's record. Their notes carry counts taken off the CSV and say so.

A committed census does not by itself publish a groundwater screen for its site. The
drawdown screen also needs a pumping stress the site's own cooling record stands behind
(`watermark.hydrology.drawdown`); without one the county's wells are on file and nothing is
screened.

## Known gaps & caveats (read before using)

1. **Ohio only.** This is Ohio's well-log service. A non-Ohio watershed point (Fort
   Wayne, IN) has its own state service — the connector/CLI refuses cleanly rather
   than query the wrong state.

2. **No pumping-water-level column — so no true specific capacity.** The service
   reports a **static** (rest) level and a **test yield** (gpm), but **not** the
   pumping water level during the yield test. Specific capacity (yield ÷ drawdown)
   and therefore a per-well transmissivity are **not** derivable from a single
   record. The aquifer-parameter layer (`watermark.hydrology.aquifer`) leans instead
   on the static-water-level surface, the yield distribution, and **cited literature**
   aquifer properties by aquifer type — all `[inference]`, never presented as
   measured.

3. **Self-reported, and locational quality varies.** Every figure is the drilling
   contractor's own log entry — `[verified]` for *what the log states*, which is not
   the same as field-verified truth (a transcription can be wrong). `coord_source`
   records how each point was located: a `GEOCODE`d address or `DIGITIZED` point is
   coarser than a `GLOBAL POSITIONING SYSTEM` fix, and gates spatial confidence for
   any drawdown-cone intersection.

4. **Owner / name / street columns are not ingested.** The service exposes
   `OWNER` / `LAST_NAME` / `STREETNAME` / `HOUSE_NO` — private residents' PII the
   model does not need. The connector selects only locations and hydraulics; the
   committed CSV carries no personal identifiers.

5. **A census, not a time series.** Each row is the well's completion-log snapshot,
   not repeat water-level measurements. For monitoring-well water-level *history*,
   USGS NWIS groundwater (`countyCd=39003`) is the complementary source.

6. **`TOTAL_DEPTH = 0` and blank aquifers appear** for some non-standard logs
   (dry holes, sealings, incomplete transcriptions). Preserved verbatim; downstream
   code filters on `record_type` / non-null fields rather than mutating the census.

7. **The public layer stops in spring 2020.** This file and the connector describe the
   database as refreshed nightly. The layer the connector reads does not bear that out. Set
   aside the five stray rows in item 8 and the newest completion date in every one of the 38
   committed counties falls between 2019-12-05 and 2020-05-04, on pulls made in December
   2026. In the four counties with a later-dated row, the next-newest log is inside that same
   window. A census is therefore the wells logged up to spring 2020. A well drilled or sealed
   since is not in it, and a count of logged wells is not a count of the wells in the ground
   today.

8. **Five rows carry a date outside their county's span, and three of them cannot be a
   completion date** — `1199-01-20` (Defiance), `2098-01-19` (Montgomery) and `2099-12-13`
   (Stark). The other two are `2021-07-21` (Auglaize) and `2024-10-17` (Portage), each the
   only row in its file dated after May 2020. All five are preserved verbatim like every
   other cell and counted as wells; each site's note leaves its own out of the date span it
   reports. Anything that reads `completion_date` has to bound it at both ends.

9. **`well_use` is blank on more than half the rows of the 36-county pull** (142,425 of
   265,587). Counting the rows coded `DOMESTIC` therefore gives a floor on a county's
   private wells, not their number, and the share that is blank varies widely by county —
   each site's note gives its own.

## Field reference

CSV columns (an empty cell = the service returned nothing):

| column | source field | note |
|--------|--------------|------|
| object_id | OBJECTID | stable id / sort key |
| record_type | TYPE | `W` = well |
| well_use | WELL_USE | Domestic / Monitor / Public / Heating-Cooling / … |
| longitude / latitude | LONG83 / LAT83 | NAD83 decimal degrees |
| coord_source | SOURCE_OF_COORD | GPS / digitized / geocoded — locational quality |
| county | COUNTY | stored uppercase |
| township | TOWNSHIP | |
| completion_date | COMPLETION_DATE | ISO date (from epoch-ms) |
| total_depth_ft | TOTAL_DEPTH | reported total depth |
| dem_elev_ft | DEM_ELEV | DEM-sampled ground elevation |
| aquifer_type | AQUIFER_TYPE | Limestone / Gravel / Sand & Gravel / Shale / … |
| drill_type | DRILL_TYPE | |
| test_rate_gpm | TEST_RATE_GPM | reported yield-test rate |
| static_water_level_ft | STATIC_WATER_LEVEL_FT | rest level below surface |
| case_length_ft | CASE_LENGTH | |
| bedrock_depth_ft | BEDROCK_DEPTH | |
| well_no | WELL_NO | DNR well number |

## Campus dewatering wellfield (`lima-campus-dewatering.csv`)

A distinct, curated companion dataset: the **44 construction-dewatering wells** the
developer ("LMA") installed along **North Cole Street at the BOSC/data-center campus**
(American Township) to lower the water table for **site grading**. All shallow (23–41 ft)
in the unconfined **sand & gravel** aquifer, pumping **75–100 gpm** each (~4.9 MGD of
combined capacity). Installed **Dec 16 2025 – Feb 12 2026**; **43 were sealed May 26–28,
2026**, leaving **one active well** (record `3027949`).

This is the documented groundwater stress behind the residents' "area well concerns" —
distinct from the county census above (the *population* of wells) and from the hypothetical
cooling-makeup drawdown scenario (`watermark.hydrology.drawdown`). Its cone of impact is
modeled by `watermark.hydrology.dewatering` (per-well Cooper-Jacob cones superimposed).

- **Source:** Ohio DNR Water Well Locator (`waterwells.ohiodnr.gov`) — the well-log
  export (`WaterWell_CSV`) reconciled with the **sealing-report export**
  (`SealingReport_CSV`), both pulled **2026-07-28**. **Not connector-regenerable:** the
  ArcGIS MapServer layer the `ohio_waterwells` connector reads carries **none of the 44**,
  the unsealed well (`3027949`) included, so only this manual export holds the operation.
  The one `DEWATERING WELL` row in `allen.csv` is object id `396233`: a 66 ft limestone well
  in Marion Township completed **1999-09-03**, about 11 miles from the campus and no part of
  it. No row of `allen.csv` is dated after 2020-04-20 (caveat 7) and the campus wells were
  completed from 2025-12-16 on, so the layer's cut-off excludes all 44, sealed or not, and
  their absence from it says nothing about which are sealed. Owner is the operator company
  ("LMA"), not a private resident; no personal PII.
- **Checked against the live layer on 2026-12-24** (layer 0, through the connector's query,
  nothing written here): no feature has `WELL_NO` or `OBJECTID` `3027949`, or either one
  anywhere in the campus record range `3027940`–`3029174`; Allen County has no American
  Township log completed in 2025 or later; and the Allen County rows whose `WELL_USE`
  contains `DEWATER` are the single row `396233`. Whether the Locator's record number is the
  layer's `WELL_NO` is not established, which is why the date and township queries are the
  ones this rests on.
- **Method:** each well is matched to its sealing record by nearest coordinate (≤ 50 ft);
  the one well with no sealing within 50 ft (`3027949`, 58 ft to the nearest) is the active
  one. `sealed_date` is that nearest sealing's date; empty = active.
- **Caveats:** driller-reported figures are `[verified]` for *what the log states*; the
  cone-of-impact drawdowns derived from them are `[inference]` (literature K, Cooper-Jacob
  screening on an unconfined aquifer). `test_rate_gpm` is the well's yield-test capacity, an
  **upper bound** on the sustained dewatering rate; installs and sealings were staged, so a
  simultaneous-full-rate composite is a bound on concurrency.
- **Columns:** `record_no`, `operator`, `township`, `aquifer_type`, `well_use`,
  `static_water_level_ft`, `test_rate_gpm`, `total_depth_ft`, `completion_date`,
  `sealed_date` (empty = active), `longitude`, `latitude` (NAD83).

<!-- catalog:begin (generated by `watermark catalog render`; do not edit inside) -->

**Cataloged datasets** — generated from `data/catalog/reference/`; run `watermark catalog render --apply` after editing an entry.

### `lima-campus-dewatering` — Lima campus construction-dewatering wellfield (Ohio DNR)

Source: Ohio DNR Water Well Locator (waterwells.ohiodnr.gov) — well-log export reconciled with the sealing-report export, both pulled 2026-07-28. Not connector-regenerable: the public MapServer layer the ohio_waterwells connector reads carries none of the 44 wells. It holds no Allen County log completed after 2020-04-20, and its only Allen DEWATERING WELL row is object id 396233 (Marion Township, completed 1999-09-03), which is not a campus well. Checked live 2026-12-24: no feature for record 3027949. · License: Ohio public record · Access: public · Site scope: site:lima · Refresh: on-demand, last 2026-07-28

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/lima-campus-dewatering.csv` | text/csv | no |

### `ohio-waterwells-adams` — Ohio DNR water-well-log census — Adams

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:west-union · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Adams`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/adams.csv` | text/csv | no |

### `ohio-waterwells-allen` — Ohio DNR water-well-log census — Allen

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:lima · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Allen`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/allen.csv` | text/csv | no |

### `ohio-waterwells-athens` — Ohio DNR water-well-log census — Athens

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:athens · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Athens`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/athens.csv` | text/csv | no |

### `ohio-waterwells-auglaize` — Ohio DNR water-well-log census — Auglaize

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:wapakoneta · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Auglaize`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/auglaize.csv` | text/csv | no |

### `ohio-waterwells-butler` — Ohio DNR water-well-log census — Butler

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:hamilton-middletown · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Butler`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/butler.csv` | text/csv | no |

### `ohio-waterwells-champaign` — Ohio DNR water-well-log census — Champaign

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:urbana · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Champaign`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/champaign.csv` | text/csv | no |

### `ohio-waterwells-clark` — Ohio DNR water-well-log census — Clark

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:springfield · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Clark`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/clark.csv` | text/csv | no |

### `ohio-waterwells-clinton` — Ohio DNR water-well-log census — Clinton

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:wilmington · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Clinton`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/clinton.csv` | text/csv | no |

### `ohio-waterwells-coshocton` — Ohio DNR water-well-log census — Coshocton

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:coshocton · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Coshocton`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/coshocton.csv` | text/csv | no |

### `ohio-waterwells-cuyahoga` — Ohio DNR water-well-log census — Cuyahoga

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:cleveland · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Cuyahoga`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/cuyahoga.csv` | text/csv | no |

### `ohio-waterwells-darke` — Ohio DNR water-well-log census — Darke

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:greenville · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Darke`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/darke.csv` | text/csv | no |

### `ohio-waterwells-defiance` — Ohio DNR water-well-log census — Defiance

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:defiance · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Defiance`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/defiance.csv` | text/csv | no |

### `ohio-waterwells-erie` — Ohio DNR water-well-log census — Erie

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:sandusky · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Erie`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/erie.csv` | text/csv | no |

### `ohio-waterwells-fairfield` — Ohio DNR water-well-log census — Fairfield

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:lancaster · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Fairfield`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/fairfield.csv` | text/csv | no |

### `ohio-waterwells-franklin` — Ohio DNR water-well-log census — Franklin

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:columbus · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Franklin`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/franklin.csv` | text/csv | no |

### `ohio-waterwells-greene` — Ohio DNR water-well-log census — Greene

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:xenia · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Greene`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/greene.csv` | text/csv | no |

### `ohio-waterwells-hancock` — Ohio DNR water-well-log census — Hancock

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:findlay · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Hancock`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/hancock.csv` | text/csv | no |

### `ohio-waterwells-licking` — Ohio DNR water-well-log census — Licking

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:new-albany · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Licking`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/licking.csv` | text/csv | no |

### `ohio-waterwells-lucas` — Ohio DNR water-well-log census — Lucas

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:toledo · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Lucas`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/lucas.csv` | text/csv | no |

### `ohio-waterwells-mahoning` — Ohio DNR water-well-log census — Mahoning

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:youngstown · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Mahoning`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/mahoning.csv` | text/csv | no |

### `ohio-waterwells-mercer` — Ohio DNR water-well-log census — Mercer

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:fort-recovery · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Mercer`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/mercer.csv` | text/csv | no |

### `ohio-waterwells-miami` — Ohio DNR water-well-log census — Miami

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:troy-piqua · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Miami`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/miami.csv` | text/csv | no |

### `ohio-waterwells-montgomery` — Ohio DNR water-well-log census — Montgomery

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:wpafb · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Montgomery`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/montgomery.csv` | text/csv | no |

### `ohio-waterwells-pickaway` — Ohio DNR water-well-log census — Pickaway

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:ashville · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Pickaway`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/pickaway.csv` | text/csv | no |

### `ohio-waterwells-pike` — Ohio DNR water-well-log census — Pike

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:piketon · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Pike`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/pike.csv` | text/csv | no |

### `ohio-waterwells-portage` — Ohio DNR water-well-log census — Portage

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:shalersville · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Portage`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/portage.csv` | text/csv | no |

### `ohio-waterwells-putnam` — Ohio DNR water-well-log census — Putnam

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:ottawa · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Putnam`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/putnam.csv` | text/csv | no |

### `ohio-waterwells-richland` — Ohio DNR water-well-log census — Richland

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:mansfield · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Richland`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/richland.csv` | text/csv | no |

### `ohio-waterwells-sandusky` — Ohio DNR water-well-log census — Sandusky

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:fremont · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Sandusky`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/sandusky.csv` | text/csv | no |

### `ohio-waterwells-scioto` — Ohio DNR water-well-log census — Scioto

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:portsmouth · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Scioto`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/scioto.csv` | text/csv | no |

### `ohio-waterwells-seneca` — Ohio DNR water-well-log census — Seneca

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:tiffin · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Seneca`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/seneca.csv` | text/csv | no |

### `ohio-waterwells-shelby` — Ohio DNR water-well-log census — Shelby

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:sidney · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Shelby`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/shelby.csv` | text/csv | no |

### `ohio-waterwells-stark` — Ohio DNR water-well-log census — Stark

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:canton · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Stark`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/stark.csv` | text/csv | no |

### `ohio-waterwells-summit` — Ohio DNR water-well-log census — Summit

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:akron · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Summit`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/summit.csv` | text/csv | no |

### `ohio-waterwells-trumbull` — Ohio DNR water-well-log census — Trumbull

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:lordstown · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Trumbull`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/trumbull.csv` | text/csv | no |

### `ohio-waterwells-van-wert` — Ohio DNR water-well-log census — Van Wert

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:van-wert · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county "Van Wert"`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/van-wert.csv` | text/csv | no |

### `ohio-waterwells-williams` — Ohio DNR water-well-log census — Williams

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:bryan · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Williams`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/williams.csv` | text/csv | no |

### `ohio-waterwells-wood` — Ohio DNR water-well-log census — Wood

Source: Ohio DNR, Division of Water Resources — water-well-log database, R.C. 1521.05 (contractor completion/sealing logs), public ArcGIS MapServer (layer 0) · License: Ohio public record · Access: public · Site scope: site:bowling-green · Refresh: annual (ttl 365d)

Regenerate: `watermark waterwells --county Wood`

| file | type | lfs |
| --- | --- | --- |
| `reference/ohio-waterwells/wood.csv` | text/csv | no |

<!-- catalog:end -->
