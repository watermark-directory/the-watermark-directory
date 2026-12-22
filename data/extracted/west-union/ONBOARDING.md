# Onboarding — West Union · Adams Co (west-union)

Living record for the West Union · Adams Co watershed point (basin: ohio-brush-creek), scaffolded by `bosc onboard`. Check items as you complete them; the site is **not** promoted (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`) until the gate is clear.

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [ ] **Data-center activity** — extracted permits/records + entity graph (corpus extraction; seed proposals via `bosc onboard --research`, #247)
- [ ] **Per-jurisdiction GIS** — parcels/zoning connector (the known lift; see docs/onboarding.md)

## Last onboard run

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/west-union/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | parcel geometry missing: reference/west-union/parcel-assemblage.geojson |
| climatology | ok | reference/hydrology/west-union/nasa-power-climatology.yaml |
| basin-screen | ok | 5/23 dischargers screened (0 violations, 0 tight) |
| econ-baseline | ok | reference/economics/west-union/baseline.yaml |
| rsei | ok | reference/rsei/west-union/inventory.yaml |
| consumer-energy | ok | reference/eia/west-union/consumer-energy.yaml (re-pulled 2026-12-22, #1980) |
| grid-profile | ok | reference/eia/west-union/grid-profile.yaml (keyed re-run, #1119) |

The **basin-screen** row was re-verified on 2026-08-05 after #1120 registered the
`ohio-brush-creek` basin and committed its ECHO inventory; it moved `skipped 0/0` → `ok 5/23`.
Every other row is from the last full onboard run (`onboard` writes this file only when it is
absent, so a human's checkmarks survive a re-run). The two EIA `error` rows both succeeded on the
2026-08-05 re-run. Their rows above now record that: the first run's `403 Forbidden` was an
unkeyed request, and the keyed re-run (#1119) cleared both. `consumer-energy` was re-pulled on
2026-12-22 (#1980) so its rows carry `asof: '2025'`. The committed file predated the connector's
`asof` stamp, which is why it read `asof: null`; it now matches every other Ohio site's pull of the
same state series byte for byte as the 17 other sites whose consumer-energy files carry the
same content (Coshocton among them); sites pulled before EIA's latest revision still differ. Both are **EIA API v2** pulls — `consumer-energy` via
`watermark.economics.connectors.eia`, `grid-profile` via `watermark.grid.interchange` (EIA-930)
— not BLS QCEW: QCEW is the series behind `econ-baseline`, which ran clean here, and an earlier
version of this note misattributed the deferral to a QCEW vintage move.

**What the 5/23 does and does not say.** The five screened POTWs are the ones whose ECHO
receiving water is the **Ohio River mainstem** and nothing else — none is on Ohio Brush Creek,
and none is in Adams County except Manchester. A sixth (New Richmond WWTP) names the Ohio River
*and* Twelve Mile Creek; ECHO does not say which carries its flow, so it is refused rather than
credited with the river's denominator. The West Union WWTP itself is still unscreened, for two
independent reasons that are both `[open]`: ECHO carries no receiving water for it, and its
documented receiver (Beasley Fork) is ungaged. See `data/reference/echo/README.md` § Ohio Brush
Creek basin.

## Flood zone (deferred, #1980)

The profile names `data/reference/west-union-gis/` as its NFHL reference directory, and the
directory does not exist. That is deliberate, not a missed pull, and every national-NFHL peer is in
the same state:

- The zone catalog (`watermark floodzone --catalog`) queries the national NFHL layer with
  `where 1=1`. It is a nationwide catalog, not a West Union one, so committing it here would
  attribute national counts to this site.
- The site-scoped check (`watermark --site west-union floodzone`) intersects the Buck Canyon
  parcels with the NFHL, but it stores nothing for a non-reference site. Its output file,
  `data/reference/hydrology/campus-floodzone.yaml`, is a single unscoped file that Lima's
  hydrology report reads, and a peer write would overwrite Lima's finding.

So the flood exposure of the campus stays `[open]` until that finding is site-scoped. A
2026-12-22 attempt to at least report it failed (FEMA's NFHL service reset the connection).

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [ ] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation.
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [ ] Self-research first pass reviewed (run with --research; triage data/research/<slug>-<date>/).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status->live + selectable->true for 'west-union' in data/sites.yaml, then run `watermark sites sync`; parity-gated. onboard never auto-promotes; only one live build (/bosc) exists today.
