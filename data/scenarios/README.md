# Water-balance scenarios

Named what-if inputs for the hydrology water-balance model (`watermark.hydrology.scenario`).
Each scenario is a committed YAML of tagged inputs (value, unit, `source`, `citation`,
`confidence`, `asof`) that the model runs over.

## Files

| File | What |
|---|---|
| `baseline.scenario.yaml` | Current municipal loop, **no** data-center cooling draw (cooling demand 0.0 MGD). The reference case. |
| `buildout.scenario.yaml` | The corridor build-out case with campus cooling load. |

## Per-site scenarios (`<slug>/`)

Lima (the reference layout) keeps the flat files above; **every other site writes under its own
slug** — `scenarios_dir()` in `watermark.hydrology.scenario` is the single definition both the
writer and the exporter's reader use. It exists because they used to compute the location
independently and disagree (#1995): `watermark --site <peer> scenario --write` wrote the flat
path, overwriting Lima's committed `buildout.scenario.yaml`, while the peer that ran it still
exported an empty `hydrology-scenarios` feed.

| Dir | What |
|---|---|
| `sidney/` | The AWS "Project Galaxy" campus, driven by the **contracted** water account rather than by an IT-load screen (#1995) — see below. |

**Sidney is the network's inverse case**, and it is why the buildout intake has a document rung
at all. Everywhere else a campus discloses a load and hides its water; there AWS has disclosed no
MW and no floor area, but the City's executed Res. 26-26 service agreement states the gallons —
so `cooling_demand` carries `source: document` and cites the instrument, instead of being derived
from the investment-scaled IT-load bracket. The derived archetype basis still rides along on
`scenario.basis` as the cross-check, and it is worth reading beside the headline: the contracted
0.0126 MGD sits far below that basis's 0–4.03 MGD undisclosed-method bracket.

⚠️ **These are `live=False` artifacts — the CLI cannot regenerate them.** `watermark scenario
--write` always evaluates with `live=True`, which fills `receiving_live` from whatever the NWIS
cache or fixtures happen to hold; the committed files carry `receiving_live: null` and are the
model's *offline* output, which is exactly what `test_lima_committed_buildout_figures_are_regression_locked`
pins (`committed == evaluate(buildout, live=False)`). Regenerate with:

```python
from watermark.config import Settings
from watermark.hydrology import scenario as sc

s = Settings(site="<slug>", hydro_offline=True)
for scen in (sc.baseline_scenario(), sc.buildout_scenario(settings=s)):
    sc.write_scenario(sc.evaluate(scen, settings=s, live=False), settings=s)
```

`live=True` and `live=False` also differ by a balance warning, so the mode is not cosmetic.

## Air emissions scenarios (`<slug>.air-*.scenario.yaml`)

Evaluated backup-generation emissions scenarios (epic #1172, Tier-0), written by
`watermark air scenarios` (`watermark.air.scenario`) and slug-prefixed so a sibling site
never clobbers Lima's. Each rolls fleet annual tonnage against the air permit's
synthetic-minor NSR caps.

| File | What |
|---|---|
| `lima.air-baseline.scenario.yaml` | Readiness-testing baseline (idle load, 100 hr/yr) — compliant. |
| `lima.air-reliability_dispatch_event_central.scenario.yaml` | Event-anchored dispatch at the `[inference]` central intra-window duty (~18 hr/yr) — within caps. |
| `lima.air-reliability_dispatch_event_high.scenario.yaml` | Event-anchored dispatch at the captured PJM §202(c) order's full 72-hour authorized window (window `[verified]`; running it, once a year, is `[inference]`) — **breaches** the 235.62 tpy synthetic-minor NOx cap (311 tpy). |

## Conventions

Every input carries a `source` tag (`assumption` vs. measured/derived) and a
`citation`/`confidence` — keep these honest. An `assumption` is a stated modeling
input, not a fact; surface it as such in any report. Add a new scenario by copying
the structure and adjusting the tagged inputs.

## AERMOD dispersion runs (`air-dispersion/<slug>/<pollutant>/`)

The Tier-1 result a bundle can carry: one real AERMOD run per site and pollutant, written by
`watermark --site <slug> air run` on a machine that has the engine (`mise run aermod-build`) and
read by every `watermark export` after it. The export never runs AERMOD.

| File | What |
|---|---|
| `run.yaml` | The manifest: engine version banner and build, the deck's sha256, the met pair's identity and how its surface characteristics were chosen, AERMOD's message summary, the date. |
| `aermod.inp` | The deck that ran, verbatim. |
| `<period>.plt` | AERMOD's own `PLOTFILE` per averaging period, verbatim. |

`air run` may make a run as several AERMOD executions, each over a subset of the deck's
receptors (`--parts`). The files are the same three. `aermod.inp` is the whole deck, every data
row of a plotfile is still AERMOD's own, and the manifest's `parts` lists the executions. One
number in such a plotfile was printed by no execution: the receptor total in its header, restated
for the whole deck. The four runs committed here were each made as one execution (`parts` is
absent). See [A run made in parts](../../docs/AERMOD.md#a-run-made-in-parts).

**Regenerate, never hand-edit.** The export publishes a run only while `aermod.inp` still hashes
to the deck the current permit, fleet and profile generate; otherwise the run is marked `stale`
and its concentrations are withheld. `watermark --site <slug> air run --check` reports which,
without an engine. See [`docs/AERMOD.md`](../../docs/AERMOD.md).
