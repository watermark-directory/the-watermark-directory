# Air reference data

Reference inputs to `watermark.air`. Each subfolder carries its own README:

- [`naaqs/`](naaqs/README.md): the NAAQS table the dispersion screen compares against.
- [`emission-factors/`](emission-factors/README.md): AP-42 §3.4 genset emission factors.
- `<site>/met-stations.yaml`: each fleet site's AERMET stations, described below.
- `<site>/met/`: the AERMET output a committed AERMOD run reads, described below. No site
  has one yet.

## AERMET met stations, per site

Which NOAA surface and upper-air stations a site's **Tier-1 AERMOD** run draws its meteorology
from, and why (AQ-16, #2111). There is one `<site>/met-stations.yaml` per site that models a genset fleet.
Each is written by `watermark --site <site> air stations` (`watermark.air.met_stations`), and
the site profile's `air_surface_station` / `air_upperair_station` knobs are copied from it. A
test holds the two in agreement and requires a record for every fleet site.

### Files

| File | What | Source |
|---|---|---|
| `<site>/met-stations.yaml` | The facility anchor, the chosen surface + upper-air stations (id, AERMET/AERMOD numeric id, position, elevation, distance, the met year's recovery / sounding count), any nearer station passed over and why, and the selection rule. | NOAA NCEI [ISD station history](https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv) and [IGRA v2 station list](https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/doc/igra2-station-list.txt). Recovery comes from the ISD station-year, and sounding counts from the IGRA station file. |

### The rule

- **Surface:** the nearest US ISD station to the facility anchor (the campus parcel centroid)
  that has a real WBAN, a period of record spanning the met year, and that year's hourly
  recovery at or above AERMET's per-quarter floor. Nearer stations that fail the floor are
  listed under `passed_over`.
- **Upper air:** the nearest WMO-network IGRA station active in the met year with soundings
  that year.

### Discipline

- **Derived, not reviewed.** The picks are `[derived]`: a deterministic rule over NOAA
  registers. Whether the nearest station is **representative** of the facility (land use,
  exposure, terrain), which is the question EPA's meteorological guidance asks, is `[open]`.
- **Elevations are the data's own.** A surface elevation comes from the ISD record for the met
  year, not from the station history, which disagrees with it by several metres (KAOH lists
  293 m; its 2023 data say 297 m), and AERMET checks it (W43). It feeds `ME PROFBASE` (AQ-18).
  The upper-air elevation comes from the IGRA list, and AERMET 24142+ requires it.
- **Numeric ids.** AERMET and AERMOD identify a surface station by its five-digit **WBAN** and
  an upper-air station here by its **WMO** index, because IGRA lists no WBAN. AERMET may answer
  the WMO index with warning W30/W41, which is non-fatal.
- **Never hand-edit.** Regenerate. The next run reverts a hand edit.

## AERMET output, per site (`<site>/met/`)

The meteorology a **committed** AERMOD run reads (`watermark --site <site> air run`,
`data/scenarios/air-dispersion/`). It is the output of EPA's AERMET preprocessor over NOAA
observations for the stations in `met-stations.yaml`, produced with the pinned toolchain
(`mise run aermod-build`) by `watermark --site <site> air met`. **Lima and Portsmouth have
one**, both for 2023.

| File | What | Source |
|---|---|---|
| `<site>.sfc`, `<site>.pfl` | AERMET's surface and profile files for the met year. | The pinned AERMET, from NOAA ISD hourly surface observations, IGRA v2 soundings and 1-minute ASOS winds. |
| `met.yaml` | How the pair was made: the AERMET version, the raw inputs and their hashes, and the **surface-characteristics method** (albedo, Bowen ratio, roughness) with its evidence standing and citation. | Written with the run that produced the pair. |
| `aersurface-sfcchar.txt`, `aersurface.inp` | The surface characteristics AERMET read, by month and 30° sector, and the AERSURFACE control file that produced them. | The pinned AERSURFACE over NLCD 2021 at the met tower. |
| `aermet.inp`, `aermet_report.txt`, `aerminute.inp` | The runstream AERMET ran, its own report (hours, calms, missing data, substitutions), and the AERMINUTE control file. | Written by the same run. |

## Met inputs, per site (`<site>/met-inputs.yaml`)

Hand-authored and reviewed: what the meteorology needs that no NOAA observation supplies. The
met tower's position, the anemometer height, the ice-free-wind commission date, each
AERSURFACE setting (airport, surface moisture, snow cover, sectors, seasons) and the AERMET
options, each with its citation or its basis. `air met` reads this file and takes no modelling
option of its own, so a choice cannot be made on a command line and lost. The method
(AERSURFACE at the met tower) was decided by the project owner on 2026-12-23; the settings
under it are stated with what each rests on, and three say plainly that they are the weaker
reading (see [`docs/AERMOD.md`](../../../docs/AERMOD.md)).

- **Never hand-edit and never invent.** A `.sfc`/`.pfl` pair is evidence only as AERMET's
  output from observations. `watermark air run` refuses a directory with no `met.yaml`, and a
  `.sfc` whose header names other stations than `met-stations.yaml`.
- **Surface characteristics are a modelling choice, and the record says which.** They are not
  observed by NOAA; `met.yaml` states the method and its standing, and every published row built
  on the pair repeats it. The options are in [`docs/AERMOD.md`](../../../docs/AERMOD.md).
- A run is published only while these files still hash to what its manifest recorded, so
  regenerating the meteorology marks the run stale until it is re-run.

## Residential buildings near the air model

`uv run watermark --site lima air residential` refreshes `{site}/residential/structures.yaml`
from [USA Structures](https://www.arcgis.com/home/item.html?id=0ec8512ad21e4bb987d7e848d14e7e24)
by FEMA and Oak Ridge National Laboratory, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Each row contains BUILD_ID, WGS84 longitude and latitude rounded to seven decimals,
shortened dwelling class and imagery year. Only single-family, multifamily and
manufactured homes are retained. Dormitories, outbuildings and unclassified buildings
are excluded. Newer structures may be absent and demolished buildings may remain.

The export withholds the inventory if the domain changes and excludes points inside
the assumed facility boundary. AERMOD runs each dwelling coordinate as a separate
DISCCART receptor. A missing or stale residential run withholds the comparison.
The 100 m grid supplies only the background surface. A building can represent
multiple units. Changes describe outdoor model results at receptors, without information
about occupancy or personal exposure. The map uses the 95th percentile of absolute
grid differences pooled across layouts for each pollutant and period (rounded up)
as the saturation point of a symmetric scale. Readouts retain the full range.

<!-- catalog:begin (generated by `watermark catalog render`; do not edit inside) -->

**Cataloged datasets** — generated from `data/catalog/reference/`; run `watermark catalog render --apply` after editing an entry.

### `air-emission-factors` — Genset Emission Factors (EPA AP-42 §3.4)

Source: EPA AP-42, 5th ed., Vol. I, Ch. 3.4 (Large Stationary Diesel Engines, 10/96) — verbatim transcription of Table 3.4-1 (gaseous) and Table 3.4-2 (particle sizing) from the cited EPA PDF · License: U.S. public domain (EPA publication) · Access: public · Site scope: basin-shared · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/air/emission-factors/ap42-3.4.yaml` | application/x-yaml | no |

### `air-met-aermet` — AERMET Runstream (per site)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/aermet.inp` | application/octet-stream | no |

### `air-met-aermet-report` — AERMET Report (per site)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/aermet_report.txt` | text/plain | no |

### `air-met-aerminute` — AERMINUTE Control File (per site)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/aerminute.inp` | application/octet-stream | no |

### `air-met-aersurface` — AERSURFACE Control File (per site)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/aersurface.inp` | application/octet-stream | no |

### `air-met-aersurface-sfcchar` — AERSURFACE Surface Characteristics (per site)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/aersurface-sfcchar.txt` | text/plain | no |

### `air-met-inputs` — AERMET Modelling Inputs (per site)

Source: Hand-authored from NCEI HOMR station records, the NWS ASOS equipment and ice-free-wind lists, AERMET 26135's own ASOS table, NOAA NCEI Climate at a Glance county precipitation, ACIS snow depth, and the AERSURFACE User's Guide (EPA-454/B-26-007); each value carries its citation or its basis in the file. · License: U.S. public domain (NOAA / NWS / EPA sources) · Access: public · Site scope: slug-scoped · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met-inputs.yaml` | application/x-yaml | no |

### `air-met-lima` — AERMET Meteorology for AERMOD: Lima (2023)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/lima.pfl` | application/octet-stream | no |
| `reference/air/{site}/met/lima.sfc` | application/octet-stream | no |

### `air-met-met` — AERMET Meteorology Manifest (per site)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/met.yaml` | application/x-yaml | no |

### `air-met-portsmouth` — AERMET Meteorology for AERMOD: Portsmouth (2023)

Source: EPA AERMET 26135 with AERMINUTE and AERSURFACE 26135 (built from EPA SCRAM source by `mise run aermod-build`) over NOAA NCEI ISD hourly surface observations, IGRA v2 soundings, 1-minute ASOS winds and NLCD 2021, for the stations in the site's met-stations.yaml. · License: U.S. public domain (NOAA / EPA / USGS) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air met`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met/portsmouth.pfl` | application/octet-stream | no |
| `reference/air/{site}/met/portsmouth.sfc` | application/octet-stream | no |

### `air-met-stations` — AERMET Met-Station Selection (per site)

Source: NOAA NCEI ISD station history (isd-history.csv) and IGRA v2 station list, ranked by distance from the facility anchor; surface stations checked against the met year's ISD hourly recovery floor, upper-air stations against that year's IGRA soundings. · License: U.S. public domain (NOAA / NCEI) · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air stations`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/met-stations.yaml` | application/x-yaml | no |

### `air-naaqs` — National Ambient Air Quality Standards (NAAQS)

Source: 40 CFR Part 50 / EPA NAAQS Table — verbatim transcription of the primary criteria-pollutant standards (µg/m³) from the cited EPA source · License: U.S. public domain (EPA / CFR publication) · Access: public · Site scope: basin-shared · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/air/naaqs/naaqs.yaml` | application/x-yaml | no |

### `air-residential` — Residential structures in the air model domain

Source: FEMA and Oak Ridge National Laboratory USA Structures via Esri USA_Structures_View · License: CC BY 4.0 · Access: public · Site scope: slug-scoped · Refresh: on-demand

Regenerate: `watermark air residential`

| file | type | lfs |
| --- | --- | --- |
| `reference/air/{site}/residential/structures.yaml` | application/x-yaml | no |

<!-- catalog:end -->
