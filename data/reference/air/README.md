# Air reference data

Reference inputs to `watermark.air`. Each subfolder carries its own README:

- [`naaqs/`](naaqs/README.md): the NAAQS table the dispersion screen compares against.
- [`emission-factors/`](emission-factors/README.md): AP-42 §3.4 genset emission factors.
- `<site>/met-stations.yaml`: each fleet site's AERMET stations, described below.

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
