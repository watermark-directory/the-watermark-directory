# Protected areas near a site's campus (USGS PAD-US)

Per-site lists of the protected units within a search radius of a site's recorded campus
parcels, pulled from the **USGS Protected Areas Database of the United States (PAD-US)**.
Every unit, owner, designation and acreage here was returned by the USGS service. Every
distance was measured from the site's committed parcel geometry. Regenerate with
`watermark --site <slug> protected-areas`; never hand-edit the output.

The dataset exists so a site can put a **receptor** on the record: a preserve or easement
beside a campus is a subject a local assessment may need to speak to, and a subject has to be
placed there by a committed, cited artifact.

## Source

The USGS Gap Analysis Project publishes PAD-US as a public ArcGIS FeatureServer:

```text
https://services.arcgis.com/v01gqwM5QqNysAAi/ArcGIS/rest/services/Protection_Mechanism_Category_PADUS/FeatureServer
```

Layer 0 holds one polygon per fee unit, designation or easement. The `_PADUS` suffix is the
current edition's service; an un-suffixed sibling on the same host still serves v3.0. Each
committed file records the edition under `source_citation`, read from the layer's own
`copyrightText` at pull time (PAD-US 4.1, doi 10.5066/P96WBCHS, at the first pull).

## Files

| File | What | Producer |
|------|------|----------|
| `<slug>/protected-areas.yaml` | PAD-US units within the radius, each with its measured distance | `watermark --site <slug> protected-areas` |
| `curation/<slug>.groundwater-dependence.yaml` | Reviewed, cited classifications merged into every pull | hand-authored |

## Method

1. The site's recorded parcels (`SiteProfile.parcels_relpath`) are unioned and projected to
   the site's UTM zone (`hydro_utm_epsg`).
2. PAD-US is queried for every unit intersecting the parcels' bounding box padded by the
   radius (default 5,000 m).
3. Each unit's distance is the nearest edge of the parcels to the nearest edge of its
   polygon, rounded to the metre. A unit beyond the radius is dropped. `bearing_deg` is the
   compass bearing along that nearest line, from campus to unit.
4. The site's curation overlay is merged in (below).

Fields are read by name and carried verbatim; a null stays null. `OBJECTID` and `GlobalID`
are not carried, because PAD-US mints them per edition.

## The groundwater-dependence overlay

PAD-US carries no hydrology. Whether a unit is fed by groundwater is stated by other
documents, so it is declared in `curation/<slug>.groundwater-dependence.yaml` with those
documents and merged into every pull as the unit's `groundwater_dependence` block.

Each entry is pinned to the PAD-US row it was reviewed against: unit name, state and feature
class, plus the acreage and local designation PAD-US showed at review time. A pull **refuses
to write** when a pin no longer holds:

| Outcome | Meaning |
|---------|---------|
| `stale` | no unit in the pull matches the entry |
| `conflict` | the unit is there, but its acreage or local designation has changed |
| `ambiguous` | more than one unit matches (PAD-US repeats names) |

Re-review the entry against the new pull. Do not edit the regenerated file.

An entry's `standing` is the most its citations can bear. A journal paper or an agency web
page is `reference`, never `verified`.

## Known gaps & caveats

- **The radius is a screening assumption.** A listed unit is near the campus. Nothing in the
  file says the campus affects it.
- **A polygon is the unit as PAD-US maps it.** It can be one owner's holding inside a larger
  named place. Urbana's Cedar Bog polygon is the 71 acres attributed to Ohio DNR; the National
  Natural Landmark listing gives 225 acres. The measured distance is to the PAD-US polygon.
- **Steward labels are carried as served**, including ones that read oddly (Cedar Bog's local
  designation is "Wildlife Area").
- **Easement boundaries are approximate.** NRCS easements carry the comment "GENERAL PLANNING
  ONLY" in PAD-US.
- **No hydrology is measured.** No water level, spring discharge or drawdown figure exists in
  this dataset for any unit.
- **Only the default radius is committed.** `--radius-m` with another value reports and does
  not write unless `--out` names a file.

## Regenerate

```bash
watermark --site urbana protected-areas
```

`--offline` replays the committed fixture under `tests/fixtures/hydrology/padus/`.
