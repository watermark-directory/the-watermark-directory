# H1 · Water & Coercion

The reference thesis: hyperscale compute lands where it can pull power and water, and a
data center's intake, discharge, and downstream effects are basin facts. Lima is the
live, fully-assembled reference.

The **directory hypothesis** is rendered from the site registry (`watermark.sites.SITES`) + the
basin network (`watermark.network`), grouped by drainage — two divides, nine basins. The
primary "assessment" is the assembled hydrology itself.

## Coercion sub-thesis (#903)

A second investigative thread under H1: the Clean Water Act as a locality-acceptance
mechanism. In municipalities with declining populations, the receiving WWTP may run lean on
influent — below the biological-treatment minimum that keeps it in NPDES compliance. A
datacenter's high-volume, consistent discharge provides the flow buffer the plant needs,
structurally compelling municipal acceptance. The CWA is the backstop that makes the need
non-negotiable.

Evidence cells for this sub-thesis are committed here as `data/hypotheses/water/<site>.yaml`
with `sub_thesis: coercion`, `group: coercion`, and fields:

- `wwtp` — the receiving sanitary district / treatment plant
- `gap` — the lean-flow deficit (design vs. actual influent, from ECHO DMR), once confirmed

Cells start `tag: open` and `signal: watch` until ECHO DMR data confirms the deficit.

### The cooling-cycling cohort (#1687)

The closed-loop cooling reconciliation (epic #1676; harness
`data/reference/oepa/cooling-reconciliation.yaml`) ran on seven sites: Bowling Green, New Albany,
Springfield, Troy-Piqua, Urbana, Van Wert and Wilmington. Each now has a cell. All stay `watch` /
`open`, because no outcome is a metered discharge or withdrawal instrument: the harness found
reservation ceilings (Troy-Piqua, Bowling Green), gaps (Springfield, Van Wert, Wilmington) and
accounts outside both state instruments (Urbana, New Albany). Each cell names its receiving plant
only where the record establishes it, and restates `gap` with what is and is not known. The one
measured figure, Piqua WWTP at 37.1% of design (2023 DMR), shows headroom, which cuts against the
lean-flow reading rather than for it. The open records live as per-site leads, and the requests are
queued under #1688.

Backing narrative: `docs/HYDROLOGY.md`, `docs/COURSE.md`.
