# The load and the grid — a city's worth of demand, and who carries it

> A `#233` extension narrative. Like [end-use-and-workloads.md](end-use-and-workloads.md)
> and [defense-nexus.md](defense-nexus.md) it is hand-assembled analysis over cited
> records, and it ends at the questions it cannot close. Every statement carries its
> register: `[verified]` (read from a cited record or a connector pull), `[inference]`
> (a labeled derivation), `[open]` (a question the record does not answer),
> `[reference]` (an outside-published figure or law). Two disciplines govern this page,
> because the two phrases people reach for are both softer than they sound. **The
> headline "313 MW" is _backup generation_, not the operating load — and the number
> behind it is redacted in the final permit.** And **"behind-the-meter" is a proponent
> _claim_, not a documented fact about this campus**, which the record classifies as a
> grid-served retail customer. What survives both disciplines is still large, and still
> the point: a single campus is a material fraction of its utility's entire load, for a
> headcount a big-box store would exceed.

The plainest way to say what this report is: the campus is a very large electricity
customer — on the order of a mid-size city's demand, on one corridor — and it is served
off the grid by AEP Ohio inside the PJM market. That much the record carries. The two
things most often said _about_ that load — its exact size, and whether it runs
"behind the meter" — are where the record gets thinner than the confidence around them,
and where the public-cost question actually lives. This walks the solid part, the soft
part, and the part that isn't in the record at all.

———

## the number everyone cites is the backup — and it's redacted

The figure in every summary is **~313 MW**. It is real, and it is worth being precise
about what it measures. It comes from the campus's Ohio EPA air permit: **114 diesel
emergency generators × ~2,750 ekW each ≈ 313 MW**
`[verified: OEPA Air PTI P0138965, draft — data/extracted/permits/3987141.epa.yaml]`.
That is **standby capacity** — the diesels that run when the grid drops — not the power
the campus pulls to do its work.

And the per-engine rating behind it does not survive into the final document. The
**final** permit, issued 2026-05-28, **redacts the engine make, model, and size as
Confidential Business Information / trade secret** (Comments 16, 19; Response 16),
confirming only the unit _count_ — 114 data-hall gensets plus one smaller HUBGEN, 115
emission units — and the emission _rates_. The **~2,750 ekW/engine figure behind the
~313 MW total comes from the _draft_ public notice, not the issued permit**
`[verified: data/extracted/permits/4132514.epa.yaml]`. So the most-quoted number about
this facility's power rests on a draft the final record withheld — the same
withholding-as-evidence pattern that runs through the rest of the corpus.

The **IT load for the permitted configuration** is an estimate. Backup capacity on a
hyperscale design tracks IT load at roughly N+1, which puts the IT load near
**~250–300 MW** (midpoint **275**) `[inference: N+1 backup ≈ IT]`, and the total
facility draw — IT plus cooling and losses, through the power-usage model — near
**~348 MW** `[inference: IT × PUE]`. This baseline describes the equipment covered
by P0138965. Actual use and ultimate campus capacity remain `[open]`.

## Conditional expansion at BOSC

The [Lyka record](../data/extracted/grid/aep-lyka-transmission-2026.project.yaml) documents
an unnamed customer's request for 500 MW initially and 900 MW ultimately (AEP-2025-OH016).
Attributing OH016 to BOSC is a high-confidence `[inference]`. AEP placed the request
west of East Lima on the Maddox Creek–East Lima 345 kV circuit (August 2025, p. 5).
It then proposed tapping that circuit to supply Lyka and running four circuits to
Bosc 1A/1B and 2A/2B (December 2026, pp. 26, 34–35). The proposal groups five
needs without explicitly assigning OH016 to BOSC. The M-3 tracker repeats the
request but leaves the project name, upgrade ID and solution blank.

If BOSC takes the full requested level as its peak facility draw, how much could go to IT?
The [power model](../src/watermark/facility/power.py) divides each level by the current
[evaporative cooling PUE](../data/reference/compute/rack-density.yaml). At fixed service,
the highest PUE (1.43) leaves the least for IT and the lowest (1.10) leaves the most.

| Conditional case | Facility MW | IT MW at PUE 1.265 | IT MW at PUE 1.43–1.10 | Campus GWh/year |
| --- | ---: | ---: | ---: | ---: |
| Initial | 500 | 395.3 | 349.7–454.5 | 3,942 |
| Ultimate | 900 | 711.5 | 629.4–818.2 | 7,095.6 |

Annual energy = facility MW × 8,760 hours × [0.90 load factor](../src/watermark/facility/consumption.py)
÷ 1,000. These are alternative campus totals. Neither case establishes contracted demand,
a construction schedule or how much capacity the customer would use. Both exceed the IT
range inferred from today's backup record even at the highest PUE. We would need evidence
of additional equipment or a different backup strategy to reconcile either with that record.
The 275 MW midpoint remains the baseline for grid, water, air and economics comparisons.

### Could the permitted equipment be an early buildout?

**Phased expansion is a working hypothesis** `[inference]`. The
[issued permit](../data/extracted/permits/4132514.epa.yaml) lists three groups of
38 hall generators and three groups of 12 cooling towers, plus a smaller hub engine.
The [CRA agreement](../data/extracted/legal/prr-mandamus/cra-agreement.cra.yaml)
applies terms by building (§3). Both are consistent with construction in stages.
The permit’s “Initial Installation” label establishes no sequence or phase count.

At the central PUE, the permitted configuration would draw about 70% of 500 MW
or 39% of 900 MW at peak. Spare service capacity could account for some of the
difference. Selective backup could also support more IT per generator. A revised
permit, site plan or electrical diagram tying equipment to specific stages could
distinguish these explanations. Neither service level sets an IT ceiling or a
construction date for the permitted equipment.

### Cooling demand and wastewater if service expands

The [water comparison](../src/watermark/hydrology/expansion.py) keeps the 275 MW IT
baseline separate from each possible service stage. Attribution of AEP-2025-OH016 to BOSC
is a high-confidence `[inference]`. Assume wet cooling like the [permitted towers](../data/extracted/permits/4132514.epa.yaml)
at both stages. Equipment, actual utilization, water contracts and future cooling design remain open.

| Full-load day | IT MW | Makeup MGD | Evaporation MGD | Blowdown MGD | Pump capacity used by blowdown | Zero-refill days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Permitted configuration | 275 | 3.92 | 3.14 | 0.78 | 31.4% | 761.8 |
| Initial 500 MW grid | 395.3 | 5.64 | 4.51 | 1.13 | 45.1% | 698.3 |
| Ultimate 900 MW grid | 711.5 | 10.15 | 8.12 | 2.03 | 81.2% | 573.1 |

Each day assumes 24 hours at the indicated IT load. Multiply IT MW by 24,000 kWh per
MW-day and the [assumed evaporative water use](../src/watermark/sites/_profiles.py)
of 1.8 L/kWh, then divide by 3,785,411.784 L per million US gallons. At five cycles of
concentration, blowdown equals evaporation divided by four. Makeup replaces both losses.
The 90% annual electricity load factor does not enter this full-load day. Varying only
the IT estimate gives 4.99–6.48 MGD of initial makeup and 8.98–11.67 MGD ultimately.

Relative to the baseline, each stage adds **1.72 or 6.23 MGD of makeup** and **0.34 or
1.25 MGD of blowdown**, respectively (differences before rounding). The [supply screen](../data/reference/hydrology/water-supply.yaml)
adds each total makeup, rounded to hundredths, to 15 MGD municipal production. This gives
20.64 or 25.15 MGD against a 30 MGD plant rating. The 14,413 MG storage calculation assumes
no refill and no return to storage. It cannot establish seasonal reliability or an allocation.

The [pump station](../data/extracted/lima/cole-st-drainage-tie-in.md) has 2.5 MGD firm
capacity across both mains. At the ultimate midpoint, five cycles leave a difference of
0.47 MGD before domestic and other flows. Four cycles instead imply **2.71 MGD blowdown**
(8.12 ÷ 3), exceeding the rating by 0.21 MGD. This sensitivity holds evaporation fixed.
The [indirect discharge notice](../data/extracted/oepa/2DP00130.npdes.yaml) names American
Bath. The model assigns no flow to any plant and makes no finding about approved throughput,
pollutant loads, downstream dilution or compliance.

### Grid emissions and local air quality

The link between BOSC and the unnamed AEP-2025-OH016 customer is a high-confidence `[inference]`.
The permitted configuration’s 275 MW IT estimate implies 347.9 MW total draw at central PUE. Each
alternative is already a facility load. Multiply each draw by 8,760 hours and 90%
once, then apply historical grid averages to the full electricity requirement.

| Whole campus | GWh/year | CO₂e (metric tonnes/year) | NOₓ (short tons/year) | SO₂ (short tons/year) |
|---|---:|---:|---:|---:|
| Permitted configuration | 2,742.8 | 1,139,693 | 578.7 | 565.0 |
| Initial 500 MW service | 3,942.0 | 1,637,961 | 831.8 | 812.1 |
| Ultimate 900 MW service | 7,095.6 | 2,948,329 | 1,497.2 | 1,461.7 |

The two increases from baseline are **498,268 and 1,808,636 metric tonnes CO₂e/year**
before rounding the totals. All inventories are `[inference]`. The centroid of the
[parcel union](../data/reference/periplus/bosc-parcels.geojson) (40.79653° N, 84.12301° W)
falls within RFC West and outside the multiple-subregion layer in the
[EPA eGRID2023 maps](https://www.epa.gov/egrid/egrid-mapping-files).
[EPA eGRID2023 revision 2](https://www.epa.gov/egrid/summary-data) gives RFCW annual
output rates of 916.054 lb CO₂e, 0.422 lb NOₓ and 0.412 lb SO₂ per MWh. Use annual
NOₓ throughout. One pound equals 0.45359237 kg and 2,000 pounds equal one short ton.
This location-based calculation makes no adjustment for delivery losses, power
contracts or backup generation. Differences describe the same historical generation
mix at different consumption levels. Marginal generation and future grid mix are unknown.

**Local air.** Keep the [permitted fleet](../data/extracted/permits/4132514.epa.yaml)
fixed in every case. With 100 hours of testing per engine, the 114 hall engines and
one smaller hub engine produce 69.941 short tons of NOₓ and 40.742 of CO annually.
With 18 additional hours at load the totals reach 147.814 and 58.890. With 72
instead they reach 381.435 and 113.332, above both caps (235.62 and 96.06).
These are conditional screens using the annual totals in the air scenarios.
Regional power plant emissions never enter the permit comparison.

Neither service level establishes full backup coverage, additional stacks or
dispatch hours. Holding these inputs and meteorology fixed leaves the existing
AERMOD screen unchanged. A larger fleet would need a new dispersion run. Likewise,
the 36 permitted cooling towers have combined limits of about 4.0 short tons PM₁₀
and 1.4 short tons PM₂.₅ per year. Quantifying drift at higher loads needs actual
circulation, drift fraction and dissolved solids. Local changes remain open.

———

## a city's worth of demand on one corridor

Take the inferred ~348 MW facility draw at a realistic load factor and the annual
energy is **~2,740 GWh/yr** `[inference: derived]`. Set against the grid it sits in,
the comparison is the finding:

| Against | Annual load | Campus share | Basis |
|---|--:|--:|---|
| AEP Ohio retail sales | ~48,653 GWh | **~5.6%** | `[connector: EIA-861, 2024]` |
| Ohio retail electricity | ~161,934 GWh | ~1.7% | `[connector: EIA]` |
| PJM total load | ~815,056 GWh | ~0.34% | `[connector: EIA-930, 2024]` |

The headline reads off the first row: **a single campus equals roughly 5–6% of its
serving utility's entire retail electricity sales** `[connector]`. By a different yard-
stick, its ~2,740 GWh/yr is the consumption of **~260,000 Ohio homes**
`[inference: derived, EIA-cited]`, ~1.8% of all the electricity sold at retail in the
state. This is one customer, on one corridor, sized like a small city.

Whether the grid can _physically_ carry it is not the worry. Over a representative
summer, PJM's in-balancing-authority generation runs ~5,747 MW above its own demand on
average, so a ~348 MW load sits comfortably inside that headroom without net imports
`[connector: EIA-930, screening]`. The question a load this size raises is not _can the
power be generated_ — it can. It is _who pays for moving it_.

———

## load, not jobs

This is the comparison the public record actually substantiates. Set the verified
columns side by side `[verified: ECONOMICS.md §2, the county's own production]`:

- a **~275 MW** IT load (inferred) and **3.1–3.84 MGD** of consumptive cooling water,
  against
- **~50 permanent jobs** and **~$4M** of payroll by 2030, on a **15-year / 75%** tax
  abatement over a **~$500M** build, with **$14.2M** of roadwork routed through the
  public Port Authority.

That is on the order of **~5–6 MW per job** `[inference]` — a community-scale electrical
load and a multi-MGD basin draw, for a headcount a single big-box store would exceed.
The structural argument the corpus _substantiates_ is exactly that: **the public
subsidizes load and consumption, not employment** `[inference]` — and does so, per the
land record, for a counterparty named only as a Delaware shell. It is the demand-side
mirror of the water finding: the burden scales with the megawatts, the public benefit
scales with the jobs, and the two are orders of magnitude apart.

———

## who carries the grid

A load this size has a price the campus sees and a price the public might. The campus's
own footprint in the PJM market, sized against published price signals, is large:
roughly **$96M/yr** in energy at the AEP-zone wholesale price and roughly **$34M/yr** in
capacity at the 2025/26 auction's clearing rate — a price that **spiked ~9×** over the
prior year `[reference: PJM Data Miner / RPM, screening, verify-flagged]`. Those are the
campus's costs, not the public's. The public-cost question is the one underneath them,
and it is **`[open]`**: who pays for the _interconnection and network upgrades_ a new
community-scale load requires — the campus, or the ratepayers on the same system?

The record sets up that question without answering it. The campus is classified a
**PUCO-regulated retail customer of AEP Ohio** — grid-served, not wholesale
`[verified: FERC seam, classification]`. Its ~2,740 GWh/yr lands as ~1.8% of Ohio retail
sales, the basis for a deliberately stylized **0.9–1.8%** consumer-price-pressure screen
that the corpus flags as a _sensitivity, not a forecast_ `[inference, low]`. The
proponents say the cost-causers pay: Google testified it takes service under PUCO-
approved tariffs and runs a 100 MW PJM virtual-power-plant; a competitor witness invoked
**"BYONG" (Bring Your Own New Generation)** to "deliver more than we utilize." But the
same testimony carries **no per-site disclosure** of who operates that way, or what share
`[verified: proponent-analysis.md]`. Whether _this_ campus's grid upgrades fall on the
campus or the rate base is not in the record.

———

## the behind-the-meter question

The phrase that travels with this facility is "behind-the-meter," and it deserves the
same discipline as the megawatts. Behind-the-meter co-location — a large load wired
directly to a generator, bypassing the grid it would otherwise pay into — is a live and
unsettled federal question: FERC **rejected** the Susquehanna–Amazon co-location
amendment (`ER24-2172`, 2024-11-01) and opened a technical conference on the broader
issue (`AD24-11-000`) `[reference: FERC dockets, verify-flagged]`. It is real, and it is
exactly the kind of arrangement that would move who-pays from PUCO to FERC.

For _this_ campus, it is **`[open]`**. The record classifies the campus as grid-served
retail. The 114 generators are **emergency backup**, explicitly not primary generation
`[verified: air permit]`; whether any _primary_ on-site generation exists, and on what
fuel, is **unproven** in the corpus `[open]`. The developers' public FAQ lists
"behind-the-meter power" among its efficiency claims `[reference: AEDG]`, but a marketing
claim is not a documented interconnection. So the honest statement is the narrow one:
behind-the-meter is the policy seam this load _sits next to_, and a posture its
proponents _market_ — not an arrangement the record shows for the Lima campus.

———

## where this stops

Strip it to what the record will and won't carry. It will carry the scale: a campus that
is ~5–6% of its utility's entire retail load, ~260,000 homes of annual consumption, for
~50 jobs — load, not jobs, with confidence. It will carry the grid it sits in: AEP Ohio,
PJM, a capacity price that just spiked ninefold. What it will _not_ carry is three things
the public-cost verdict actually needs:

- **the real operating load** — the figures are nameplate and inferred, and the nameplate
  behind the famous "313 MW" is redacted in the issued permit `[open]`;
- **who bears the grid cost** — whether the interconnection and upgrades fall on the
  campus or the rate base is not disclosed `[open]`;
- **whether any of it runs behind the meter** — claimed and marketed, not documented
  `[open]`.

A megawatt is easy to print and hard to hide; that is why the load is the solid part of
this story. Who pays to carry it, and on whose meter, is the part the record keeps — and
until that is disclosed, the honest reading is the one the numbers already force: the
public is being asked to host a city's worth of demand for a small town's worth of jobs,
and to take the cost allocation on faith.

———

## sources

- The ~313 MW backup, the IT-load and facility-draw inferences, the load-vs-jobs
  mismatch, and the consumer-price-pressure screen — [ECONOMICS.md](ECONOMICS.md)
  §1, §3, §6 (hand-assembled over cited records)
- The redaction of the per-engine rating in the final permit — `data/extracted/permits/4132514.epa.yaml`
  (Comments 16, 19; Response 16); the ~2,750 ekW draft figure — `data/extracted/permits/3987141.epa.yaml`
- The serving utility, the grid shares, the PJM headroom and market footprint, and the
  FERC jurisdictional seam — `docs/GRID.md` §#94–#97 (epic #93); the datasets under
  `data/reference/eia/`, `data/reference/pjm/`, `data/reference/ferc/`
- The proponents' grid-cost and BYONG claims, and the absence of per-site disclosure —
  [legal/proponent-analysis.md](legal/proponent-analysis.md)
- The abatement, jobs, capital, and roadwork terms — the county's PRR production,
  CRA Res #548-25; [DOSSIER.md](DOSSIER.md) §6
- The water consequence of the same load — [HYDROLOGY.md](HYDROLOGY.md),
  [toxics-and-the-corridor.md](toxics-and-the-corridor.md)
