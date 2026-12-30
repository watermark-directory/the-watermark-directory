---
scope: basin:maumee
scope_note: >-
  One NPDES inventory is pulled per basin and shared by every site that drains it, so this page
  documents the Maumee fileset for the Maumee sites reading it. The Lima-keyed columns it
  describes are fields of that shared basin file, not claims about the reading site.
---

# Network NPDES inventories (EPA ECHO)

Verified inventories of CWA-permitted facilities per watershed basin, pulled from
EPA's **ECHO Clean Water Act REST services** (`cwa_rest_services`) and bulk downloads.
The facility records and NPDES IDs come from EPA — nothing is fabricated or
inferred. The one exception is a **curated receiving water**, which is never invented
either: it is a document-cited correction declared in the
[curated overlay](#curated-receiving-water-the-refresh-path) and always marked as such on
the row. Fourteen basins are committed today, each with its own
`<basin>-wwtp.*` fileset: the **Maumee** (`watermark npdes`, the default), the **Great
Miami** (`watermark npdes --basin great-miami`, the Miami-basin sites — Urbana, Springfield,
WPAFB, Troy-Piqua, Hamilton-Middletown), the **Little Miami** (`watermark npdes --basin
little-miami`, the Scenic-River sites Xenia and Wilmington / Todd Fork, a single HUC-8
`05090202`), **Ohio Brush Creek** (`watermark npdes --basin ohio-brush-creek`, the
direct-to-Ohio-River branch at West Union / Adams County — a single HUC-8 `05090201`; #1120),
the **Portage** (`watermark npdes --basin portage`, the direct-to-Lake-Erie branch at
Bowling Green / Middleton Township — a single HUC-8 `04100010`; #1433), the **Scioto**
(`--basin scioto`, the Columbus / New Albany data-center cluster — three HUC-8s), the
**Muskingum** (`--basin muskingum`, Mansfield and Coshocton — all six HUC-8s of subregion
0504, the largest river basin lying wholly in Ohio), the **Sandusky** (`--basin
sandusky`, the Sandusky / Fremont / Tiffin / Bucyrus points — a single HUC-8 `04100011`), and
three single-HUC-8 basins opened by the 2026-11-02 sweep: the **Cuyahoga** (`--basin cuyahoga`,
Akron and Shalersville — `04110002`), the **Mahoning** (`--basin mahoning`, Lordstown and
Youngstown — `05030103`, crossing into Pennsylvania), and the **Hocking** (`--basin hocking`,
Lancaster and Athens — `05030204`). Three inventories use EPA bulk downloads.

- **Upper Wabash** (`--basin wabash --bulk`, Fort Recovery, 05120101)
- **Little Scioto–Tygarts** (`--basin little-scioto-tygarts --bulk`, Portsmouth, 05090103)
- **Middle Ohio–Laughery** (`--basin middle-ohio-laughery --bulk`, Cincinnati, 05090203)

**Every basin a registered site sits on now has a committed inventory, and two guards in
`tests/test_shared_registries.py` keep it that way.** Until they were added, three basins
screened an empty set: `muskingum` and `sandusky` were in no registry at all, and `scioto`
was registered here *and* in `basin._BASIN_POTW_INVENTORY` — with curated mainstem gages
already waiting for it — while its pull sat deferred on an ECHO throttle (the note that used
to stand in this paragraph). Seven registered sites therefore reported `total=0`, which reads
exactly like a basin with no dischargers. `basin._load_dischargers` returns `[]` for a
missing file **on purpose** — an absent inventory must never fall back to another basin's
rows — so that silence is a safety property and stays; what the guards remove is the chance
of a registered site sitting behind it unnoticed. Add a basin by registering it in
`watermark.hydrology.connectors.echo`, then pull it; never hardcode one into the connector.

## What the watershed is

Seven USGS **HUC-8** subbasins (subregion 0410, Western Lake Erie), queried one at
a time via `p_huc`:

| HUC-8 | subbasin | states |
|-------|----------|--------|
| 04100003 | St. Joseph | IN, MI, OH |
| 04100004 | St. Marys | IN, OH |
| 04100005 | Upper Maumee | IN, OH |
| 04100006 | Tiffin | OH, MI |
| 04100007 | Auglaize | OH |
| 04100008 | Blanchard | OH |
| 04100009 | Lower Maumee | OH |

Adjacent WLE subbasins **04100001** (Ottawa-Stony), **04100002** (Raisin), and
**04100010** (Cedar-Portage) are *not* Maumee drainage and are excluded.

## Files

Structured YAML, each with a `meta:` provenance block. `null` is a genuine ECHO
null (never an estimate); `true`/`false` flags are booleans.

- [**`maumee-wwtp.all-npdes.yaml`**](maumee-wwtp.all-npdes.yaml) — `meta:` +
  `facilities:` list of all active CWA-permitted facilities ECHO returns for the
  seven HUC-8s, deduplicated to one record per facility by FRS Registry ID
  (POTW + non-POTW + federal + private/package).
- [**`maumee-wwtp.potw.yaml`**](maumee-wwtp.potw.yaml) — same shape, restricted to
  the subset flagged `POTW` by ECHO's `CWPFacilityTypeIndicator` (municipal plants).
- [**`maumee-wwtp.huc-counts.yaml`**](maumee-wwtp.huc-counts.yaml) — `huc_counts:`
  per-HUC manifest (ECHO's reported count vs. rows actually pulled — they match, no
  pagination loss) plus `totals:` (raw / deduped / potw).

The three files above are **regenerated output** — never hand-edit them, the next pull
overwrites the edit. Reviewed corrections go in the one hand-authored file here:

- [**`curation/maumee-wwtp.receiving-water.yaml`**](curation/maumee-wwtp.receiving-water.yaml)
  — the curated receiving-water overlay re-applied on every pull (see below).

## Method

Per HUC-8: `get_facilities` (`p_huc=<HUC8>`, `p_act=Y`) returns a QID + summary
count; `get_qid` pages the rows as JSON, columns selected **by name** (mapped to
ECHO ColumnIDs). Deduplication keys on **FRS Registry ID**; a facility holding
multiple permits keeps its primary NPDES ID with the rest in
`npdes_ids_secondary`. Two distinct FRS IDs sharing a name are never collapsed.

Verified against `cwa_rest_services` metadata **CWA v2017-10-13 1325**. Numbers come from the
API's structured fields, not any text layer.

⚠️ **The ColumnIDs are resolved from `metadata` on every pull, never hardcoded.** Until
2026-11-02 the connector carried a fixed ObjectName → ColumnID table read off the 260-column
listing. By that date the service listed 262 columns and twelve IDs had shifted by two, under
the *same* version string — so a pull still succeeded, but selected the wrong columns and
returned `facility_type`, `longitude` and `receiving_water` as null on every row (a Cuyahoga pull
classified **0** POTWs). Nothing failed; the inventory was simply empty of meaning. The connector
now asks `metadata` for the current IDs and **refuses the pull** if a needed ObjectName has gone.
Every inventory committed before that date was pulled while the old table was still correct.

## Curated receiving water (the refresh path)

ECHO's `CWPStateWaterBodyName` is null for most of the Ohio rows (66 of 832 carry one),
including plants whose receiving water an Ohio EPA permit names outright. Those
corrections used to be typed straight into the files above — so the next
`watermark npdes --basin maumee` silently reverted them and regressed every downstream
screen (Lima WWTP and Van Wert WWTP fell back to `no_receiving_water`, taking the basin's
two starkest effluent-dominance findings with them). That is why the basin inventory sat
un-refreshed: a re-pull cost reviewed data.

Corrections now live in
[`curation/maumee-wwtp.receiving-water.yaml`](curation/maumee-wwtp.receiving-water.yaml)
and the connector re-applies them on **every** pull, so a refresh is non-destructive. Each
entry carries the FRS Registry ID it pins, the document that names the receiving water, and
the ECHO value observed when it was reviewed. Two modes:

- **`mode: field`** — the curated value is written into `receiving_water` (so derived flags
  like `ottawa_discharge` and every downstream screen see it), with ECHO's verbatim value
  preserved alongside as `receiving_water_echo` and the row marked
  `receiving_water_source: curated`.
- **`mode: caveat`** — `receiving_water` keeps mirroring ECHO verbatim and the correction
  rides beside it on `receiving_water_documented`. This is the reviewed posture for
  OH0135569 (#379), whose correction comes from ECHO's own facility report rather than an
  independent regulatory document, and which nothing downstream screens on.

**The overlay never overrides live ECHO silently.** If ECHO has moved off the reviewed
`echo_value`, the pull names what changed — and whether it can still write depends on what
moved:

- **`conflict`** (ECHO now supplies a *different* water) and **`stale`** (the facility is
  gone from a pull that covered its subbasin — a terminated or re-keyed permit) **refuse the
  write**. Nothing is emitted until a human reconciles the document against ECHO.
- **`superseded`** (ECHO now supplies the *same* water itself) does **not** block: the
  refresh completes normally, ECHO's own value stands in the field, the row carries no
  curation provenance, and the run reports that the overlay entry is now redundant and can
  be retired.

Each pull prints an outcome table and records the applied set in every emitted file's
`meta.receiving_water_curation`.

**Design flows (#2371).** The same file carries `design_flow_corrections`, reconciled under the
same rules, for a plant whose own permit states a design flow ECHO's `CWPTotalDesignFlowNmbr`
contradicts. There is no caveat mode: the cited figure is written into `design_flow_mgd`, the row
carries `design_flow_source: curated`, `design_flow_echo` (ECHO's figure in that pull) and
`design_flow_citation`, and each file records the set in `meta.design_flow_curation`. Two entries
today: **Defiance WWTP** (OH0024899), ECHO 12.0 MGD corrected to the permit's 6.0, and **Toledo
Bay View** (OH0027740), ECHO null corrected to the permit's 130. The 2026-12-11 Maumee files were
re-rendered with these two corrections rather than re-pulled, because ECHO's REST service
answered 403 on 2026-12-22; their `meta.pull` date is unchanged for that reason, and the next
pull re-applies the same values.

Adding a basin's overlay is a new `curation/<basin>-wwtp.receiving-water.yaml` plus a
catalog entry — no code change. A basin with no overlay pulls exactly as before.

## Headline counts (2026-12-11 refresh, #2070)

**2026-12-11** — all eleven basins re-pulled live, the first pull to stamp its own date into every
emitted file (`meta.pull.retrieved`, read off the cached responses rather than the clock, so a
replay never re-dates itself). ECHO's reported count matched the rows pulled for every HUC-8.

| basin | rows | facilities | POTW | POTWs with no `receiving_water` | previous pull (facilities / POTW) |
| --- | ---: | ---: | ---: | ---: | --- |
| Maumee | 1,154 | 1,077 | 130 | 80 | 2026-07-28: 1,579 / 130 |
| Great Miami | 341 | 338 | 81 | 42 | 2026-06-22: 286 / 81 |
| Little Miami | 139 | 137 | 37 | 22 | 2026-07-01: 126 / 37 |
| Ohio Brush Creek | 239 | 228 | 23 | 12 | 2026-08-05: 261 / 23 |
| Portage | 154 | 148 | 26 | 21 | 2026-08-14: 296 / 26 |
| Scioto | 464 | 449 | 123 | 87 | 2026-08-21: 362 / 123 |
| Muskingum | 805 | 772 | 149 | 103 | 2026-08-21: 630 / 149 |
| Sandusky | 150 | 147 | 31 | 25 | 2026-08-21: 124 / 31 |
| Cuyahoga | 176 | 173 | 27 | 20 | 2026-11-02: 153 / 27 |
| Mahoning | 237 | 234 | 39 | 26 | 2026-11-02: 213 / 39 |
| Hocking | 93 | 92 | 24 | 15 | 2026-11-02: 82 / 24 |

**The POTW count did not move in any basin.** What moved is general-permit and
construction-stormwater coverage. The Maumee lost 611 facilities (534 of them `OHGC` Ohio
construction-stormwater coverages, which end when a project does, and most of the rest Indiana
`INRA` Rule 5 construction permits) and gained 109. The Portage lost 166 (157 `OHGC`) and gained
18. Ohio Brush Creek also shrank (261 → 228); every other basin grew, mostly by general-permit coverage (`OHGS`, `OHGM`, `OHGN`, `OHG8`).
Among the departures, the Ohio individual permits are all non-POTW: Dynegy Miami Fort
(OH0009873), Lake Erie Business Park (OH0002909), Battelle Memorial Institute (OH0005461), The
Brook (OH0142239), the two Ohio Basic Minerals sites (OH0139734, OH0140007), Baker Elementary
(OH0129062), Queen of the Holy Rosary Church (OH0129054) and **Standard Power Conesville**
(OH0151673, Muskingum). Nothing else in the repository cites any of them. Standard Power operates
compute campuses, so its absence from an active-permit pull is a question for that permit's own
ECHO record, not a finding.

> ⚠️ **This pull is also where the dedup stopped trusting ECHO's row order** (#2243). ECHO now
> lists general-permit coverages under the same FRS ID as a plant's individual permit and
> sometimes returns the coverage first. Keeping the first row, as the connector used to, stripped
> Defiance, American-Bath and Toledo Bay View (Maumee), Alliance (Mahoning) and GB Fabrication
> (Muskingum) of their receiving water and dropped them out of the basin screen, American-Bath's
> cited Pike Run violation with it. The individual permit now wins the primary row, and a
> coverage's receiving water is never lent to the plant (it names a different outfall). Where the
> table still shows POTWs without a receiving water rising (Maumee 76 → 80, for example), that is
> upstream: ECHO itself returns null for the same permit (Pettisville, Harrod, Oakwood, Grand
> Rapids, Bucyrus, Yellow Springs, Cedarville, …). Only a cited overlay entry recovers one of those.

## Headline counts (2026-07-28 pull, Maumee)

**2026-07-28** (whole-basin refresh, #1698): 1,662 active-permit rows across the 7 HUC-8s
→ **1,579 facilities** after FRS dedup: **130 POTW**, 1,447 non-POTW, 2 federal. POTW
design flow present for 113/130 (the 17 blanks are mostly Michigan general-permit
stabilization lagoons that don't report a design-flow number).

Up from 1,006 facilities / 129 POTW at the previous pull. Nearly all of the growth (591 of
593 new rows) is **General Permit Covered Facility** coverage ECHO's WATERS geocoding now
resolves into these HUC-8s — construction/industrial stormwater, concentrated in the Lower
Maumee — not new wastewater outfalls; 20 expired Indiana construction permits dropped out.
Movements worth knowing about on the POTW side:

- **Toledo Bay View Park WWTP** (OH0027740, → Maumee River) is new to the inventory. ECHO
  carries no design flow for it, so it is counted but not screened.
- **Shawnee II WWTP** (OH0022675) design flow moved 2.0 → **3.0 MGD**, converging on the
  figure the routed model already used from Ohio EPA fact sheet 2PK00002.
- **Harrison Lake State Park** was re-keyed from an individual permit (OH0036170) to a
  general permit (OHGC10322) and lost its receiving water; **Miller City HS** gained a
  design flow (0.008 MGD) and lost its receiving water. Both move to unscreened.

## Great Miami River basin (`great-miami-wwtp.*`, #446/#455)

The Great Miami (subregion 0508, an Ohio River tributary) is two Ohio HUC-8 subbasins —
same `p_huc` method and field shape as the Maumee, but the Lima-specific
`in_lima_subbasin` / `ottawa_discharge` flags are omitted (a Maumee-only concept):

| HUC-8 | subbasin |
|-------|----------|
| 05080001 | Upper Great Miami (includes the Mad River) |
| 05080002 | Lower Great Miami |

Whitewater (**05080003**) is predominantly Indiana drainage and is excluded (mirroring
the Maumee's excluded WLE neighbors). **2026-06-22 pull:** 289 active-permit rows across the 2
HUC-8s → **286 facilities** after FRS dedup, **81 POTW**. The **City of Springfield WWTP**
(OH0027481, 25 MGD, → Mad River) is present, but ECHO carries no receiving-water value for
it, so the basin-screen reports it unscreened rather than guess — the same gap the Maumee's
curated overlay closes for Lima WWTP, and a candidate for a Great Miami overlay of its own
once its receiving water is document-cited. The **Hamilton WRF** (OH0025445, 32 MGD, the
basin's largest POTW) is a second such candidate for a different reason: ECHO gives it
`GREAT MIAMI RIVER, TWO MILE CREEK`, two different waters, and since #1120 a compound
receiving water is refused rather than resolved to the larger of the two — so it reports
`no_7q10`. The Little Miami's Lower East Fork Regional WWTP (OH0049379) and Yellow Springs
WWTP (OH0028215) are in the same position. A document-cited overlay entry naming the outfall's
actual water is what moves any of them back into the screened set.

Files: `great-miami-wwtp.all-npdes.yaml`,
`great-miami-wwtp.potw.yaml`, `great-miami-wwtp.huc-counts.yaml`. Those counts are from an
earlier pull (2026-06-22); for the current ones see the 2026-12-11 table above.

## Ohio Brush Creek basin (`ohio-brush-creek-wwtp.*`, #1120)

The network's first **direct-to-Ohio-River** branch — West Union / Adams County (#1117),
which drains straight to the Ohio with no Scioto or Miami loop. One HUC-8, same `p_huc`
method and field shape as the others, no Lima-specific flags:

| HUC-8 | subbasin |
|-------|----------|
| 05090201 | Ohio Brush-Whiteoak |

**Read the scope before reading the file.** Unlike every other basin here, this one's slug
is a part naming a whole. `maumee` covers seven subbasins because they are all one river's
tree; 05090201 is a WBD cataloging unit spanning **both banks of the Ohio River**, and the
pull says so without any outside dataset: its rows land in Kentucky counties (Campbell,
Pendleton, Bracken, Mason, Lewis) and Ohio ones (Clermont, Brown, Adams, Highland, Scioto),
which face each other across the river. Several separate creeks reach the Ohio inside the
unit — West Union's own receiver, Beasley Fork, drains to Ohio Brush Creek, while Whiteoak,
Twelve Mile, Four Mile and the rest reach the river independently. Each is therefore a
**sibling** of Ohio Brush Creek, not one of its headwaters: a discharger on one is neither
upstream nor downstream of a discharger on another.

> **No HUC-12 count or area is stated here.** The unit's WBD composition (how many HUC-12s
> it holds, how many of them are Ohio Brush Creek, its area) is not in the corpus — no WBD
> extract for 05090201 is committed, and `watermark wbd` has only ever been run for Lima's
> campus HUCs. Those figures were asserted in an earlier draft of this file and of the
> connector's caveats without a source behind them; they have been removed rather than
> given a citation they never had. Pulling the WBD HU12 sublayer for 05090201 would make
> them citable and is open work.

**2026-08-05 pull** (for current counts see the 2026-12-11 table above): 273 active-permit rows in the one HUC-8 → **261 facilities**
after FRS dedup, **23 POTW** (17.87 MGD of design flow, present for 22 of 23). The
two-bank geography makes it **majority-Kentucky**: 168 of the 261 carry KY permits
(Campbell 111, Lewis 22, Mason 22, Bracken 11, Pendleton 2) against 93 Ohio ones (Clermont
20, Brown 15, Adams 11, Scioto 3, Highland 1, and 43 for which ECHO returned no county).
Completeness therefore needs a cross-check against **both** Ohio EPA and Kentucky DOW; only
what ECHO federalizes is reflected here.

### What screens, and what does not

`receiving_water` is null for **118 of the 261** rows in that pull, and for 13 of the 23
POTWs. The assimilative screen (`watermark --site west-union basin-screen`) reports:

| outcome | POTWs | why |
|---|---|---|
| screened | 5 | name the Ohio River and nothing else; dilution 1,799:1 (Maysville STP) to 95,570:1, all `ok` |
| no receiving water | 13 | ECHO carries no `CWPStateWaterBodyName` |
| no 7Q10 | 5 | a named receiver the screen cannot use — see below |

The five `no 7Q10` rows are three different failures, and conflating them would misread all
three. **Three are ungaged tributaries**: Felicity WWTP → Bear Creek, Georgetown WWTP → Town
Run, Lewis County SD #1 → Grog Branch. **One is not a water body at all**: Western Mason
County Sanitation District reads `DOWNING DRIVE, MAYSVILLE STP` — a street address and the
name of the plant it sends flow to, i.e. a sewer connection, which is why it also has no
design flow of its own. **One names two different waters**: New Richmond WWTP (OH0021156,
1.1 MGD) reads `OHIO RIVER, TWELVE MILE CREEK`, and ECHO's field is a permit-level aggregate
over every outfall, so nothing in it says which water carries the design flow. The screen
refuses that row rather than crediting it with the larger of the two — at the Ohio's 9,464
cfs it would have published a 5,560:1 `ok` for a plant that may discharge to the creek.

Two consequences worth stating plainly rather than leaving to be inferred:

1. **No facility in this inventory names Ohio Brush Creek as its receiving water.** The
   creek's committed 7Q10 (0.50 cfs, USGS 03237500) is a denominator standing ready, not one
   in use.
2. **The West Union WWTP (OH0028088, 0.7 MGD) does not screen**, and neither do Peebles,
   Seaman or Winchester — the four Adams County POTWs off the Ohio River mainstem are
   exactly the four ECHO leaves blank. The `SiteProfile` attributes West Union's discharge to
   **Beasley Fork** on the Ohio EPA NPDES service, but that is a live-service reading, not a
   committed document, so it cannot support a curated-overlay entry (each entry carries the
   instrument that names the water). The 1993 consent order in the corpus is explicit that it
   **never names a receiving water**. Closing this needs the Ohio EPA permit for `0PC00019`
   ingested — and even then Beasley Fork is ungaged, so the plant would move from
   `no_receiving_water` to `no_7q10`, not into the screened set. Both halves are open work;
   neither is closed by inference.

The screened five exist because #1120 added the **Ohio River** mainstem to
`data/reference/hydrology/mainstem-gages.yaml` — USGS 03216600 at Greenup Dam, chosen as the
*upstream-end* gage: it sits east of every facility in the pull, on a river that only gains
drainage area downstream, so its 62,000 mi² understates what each facility's own reach
carries and the screen cannot overstate dilution. That entry's note — copied into
`low-flow-7q10.derived.yaml`, the file the screen actually reads — records what a reader is
owed about it: the mainstem is navigation-regulated in fact and unannotated on the record,
and one gage standing for the unit's whole river frontage makes a dilution ratio a magnitude
check rather than a reach-specific finding. The entry is **scoped to this basin**
(`basins: [ohio-brush-creek]`), because that conservatism argument is geographic: the
Muskingum and Mahoning basins meet the Ohio hundreds of river miles above Greenup, where the
river carries a fraction of the drainage area gaged here, so serving this denominator on the
bare name `OHIO RIVER` network-wide would commit exactly the overstatement it avoids.

Files: `ohio-brush-creek-wwtp.all-npdes.yaml`, `ohio-brush-creek-wwtp.potw.yaml`,
`ohio-brush-creek-wwtp.huc-counts.yaml`. There is no curated receiving-water overlay for this
basin yet.

## Portage River basin (`portage-wwtp.*`, #1433)

The network's first **direct-to-Lake-Erie** branch that does not run through the Maumee —
Bowling Green / Middleton Township (#1433), whose Water Pollution Control plant discharges to
Poe Ditch and thence to the North Branch Portage River. One HUC-8, the same `p_huc` method
and field shape as the others:

| HUC-8 | subbasin |
|-------|----------|
| 04100010 | Cedar-Portage |

**Read the scope before reading the file.** Like Ohio Brush Creek above, this slug is a part
naming a whole: 04100010 "Cedar-Portage" is a WBD cataloging unit covering the Portage River
*and* the frontal Lake Erie drainage beside it, and the pull says so without any outside
dataset. Its rows include the Lake Erie islands — Put-in-Bay, Kelleys Island State Park,
ODNR's South Bass Island campground — plus Catawba Island and Oregon on Maumee Bay, none of
which are Portage River drainage at all. Each is a **sibling** of the Portage, not one of its
headwaters: neither upstream nor downstream of a Portage discharger, and never entitled to
borrow its low flow.

The split is live at the network's own watershed point. Bowling Green's data-center campus
sits in HUC-12 `041000100703` (Cedar Creek-Frontal Lake Erie) while the city's WPC plant
discharges in `041000100301` (N Br Portage/Poe Ditch), so campus construction runoff does not
reach the plant's receiving water — a fact established from the permits in #1439 and
reproduced by this unit's own composition.

**2026-08-14 pull** (for current counts see the 2026-12-11 table above): 310 active-permit rows in the one HUC-8 → **296 facilities**
after FRS dedup, **26 POTW** (34.858 MGD of design flow, present for 23 of 26). Ohio-only,
spread across seven counties — for the POTWs, Ottawa 10, Wood 9, Seneca 2, Sandusky 2, Erie
1, Hancock 1, Lucas 1. **Bowling Green (OH0024139, 10.0 MGD) is the largest POTW in the
basin**, ahead of Fostoria's 8.25 and Oregon's 8.0.

> **ECHO's county spelling is not normalized in this pull.** Both `LUCAS` and `LUCAS COUNTY`
> come back, likewise Ottawa and Wood, and 154 of the 296 rows carry no county at all. A
> county tally taken off this file under-counts rather than resolving to zero, and must fold
> the two spellings together before it means anything.

### What screens, and what does not

`receiving_water` is null for **261 of the 296** rows in that pull, and for 21 of the 26
POTWs. The assimilative screen (`watermark --site bowling-green basin-screen`) reports:

| outcome | POTWs | why |
|---|---|---|
| screened | 1 | Bowling Green, on its own permit-bound at-outfall 7Q10 — **0.024:1, `violation`** |
| no receiving water | 21 | ECHO carries no `CWPStateWaterBodyName` |
| no 7Q10 | 4 | a named receiver the screen cannot use — see below |

The one screened row is Bowling Green itself, and it does **not** screen against a basin proxy:
`poe ditch (bowling green wpc outfall, rm 2.5)` in `low-flow-7q10.yaml` is `permits:`-bound to
`OH0024139` / `2PD00009`, so `screen_facility` takes the permit match ahead of any name match.
The binding is safe here in the way the Defiance entry's note requires — the fact sheet's 10 MGD
average design flow and the 10.0 MGD ECHO carries for this permit agree exactly, so a
permit-cited numerator is paired with a denominator that permit corroborates. The **bare** name
`poe ditch` deliberately resolves to nothing, so a future second discharger on the ditch cannot
inherit a low flow computed at this outfall alone.

The four remaining named receivers are Algire Creek (McComb), Wolf Creek (Evergreen Poplar),
Turtle Creek (Fenwick Marina) and `PORTAGE RIVER, URIE DITCH` (Bloomdale). Three are ungaged
tributaries with no NWIS daily-discharge record meeting the 20-climatic-year floor. The fourth
**names two different waters**, and ECHO's field is a permit-level aggregate over every outfall,
so nothing in it says which one carries the design flow — the screen refuses that row rather
than crediting it with the larger.

**No Portage mainstem gage is registered in `mainstem-gages.yaml`, and that is deliberate.**
Registering one would screen exactly zero rows today — the only mainstem-naming row is
Bloomdale's compound, which is refused on its own terms — while creating a live hazard: a
mainstem gage integrates a drainage area far larger than the North Branch or Poe Ditch above
it, so any later alias reaching Bowling Green's outfall would overstate its dilution by
orders of magnitude. That is the same defect class as the 17x overstatements found at Sidney
(#1992) and in #1995's routing table, and the cheapest place to not commit it is here.

**Bowling Green's own outfall is screened anyway, by the better number.** Ohio EPA's fact
sheet for `2PD00009` publishes a drainage-area-adjusted **7Q10 of 0.364 cfs** at the outfall
(Table 12, from USGS 04195500 over 1951-97) — the regulator's own denominator for this reach,
carried in `reference/hydrology/bowling-green/routing.yaml` with `source: document`. A cited
permit-scoped low flow beats a basin-wide screening proxy wherever one exists, which is why
this basin's zero screened rows are a statement about the other twenty-five plants and not
about the site.

One more property of the basin worth stating plainly: it drains a heavily tile-drained
lakebed plain (the Great Black Swamp), so summer low flows are small and a large share of the
receiving water below a POTW outfall is that plant's own effluent. Bowling Green's 15.47 cfs
design discharge against a 0.364 cfs 7Q10 is roughly **42x the river it enters**. Read an
assimilative ratio here as a statement about an effluent-dominated stream, not a diluted one.

Files: `portage-wwtp.all-npdes.yaml`, `portage-wwtp.potw.yaml`,
`portage-wwtp.huc-counts.yaml`. There is no curated receiving-water overlay for this basin
yet — closing the 21 null receivers means reading 21 permits' fact sheets, and each
correction needs its own citation.

## Scioto River basin (`scioto-wwtp.*`)

The Columbus / New Albany data-center cluster, plus Piketon (PORTS) and Portsmouth on the
lower river. Three HUC-8s, the same `p_huc` method and field shape as the others:

| HUC-8 | subbasin |
| --- | --- |
| 05060001 | Upper Scioto |
| 05060002 | Lower Scioto |
| 05060003 | Paint |

**2026-08-21 pull:** 377 rows → **362 facilities** after FRS dedup (**123 POTW**, 239
non-POTW). 86 of the 123 POTWs carry no `receiving_water` and 12 no design flow.

This basin is where the coverage gap took its worst shape. It was **already registered** in
both `echo.BASINS` and `basin._BASIN_POTW_INVENTORY`, and the curated Scioto gages — the
mainstem at Higby, the Olentangy near Worthington, Big Walnut Creek, Big Darby Creek — had
been sitting in `mainstem-gages.yaml` waiting for it. Only the pull was missing, so the code
advertised support while four registered sites screened nothing.

### What screens, and what does not

Unlike the Muskingum and Sandusky sections below, some rows here **do** screen, because this
basin's denominators are partly registered. Read them with the derivation's own label: each
is the 7Q10 **at the gage**, a screening proxy for a discharge reach that differs by
drainage-area ratio. A gage **downstream** of an outfall integrates a larger drainage area
and therefore **overstates** dilution — which is conservative for a `violation` finding and
the wrong direction for an `ok` one. Treat a comfortable ratio on a downstream-integrator
denominator as unproven rather than clean.

## Muskingum River basin (`muskingum-wwtp.*`)

Mansfield (Rocky Fork of the Mohican) and Coshocton (the Tuscarawas–Walhonding confluence),
with Newark and Zanesville tracked above and below them. All six HUC-8s of subregion 0504 —
the largest river basin lying wholly within Ohio:

| HUC-8 | subbasin |
| --- | --- |
| 05040001 | Tuscarawas |
| 05040002 | Mohican |
| 05040003 | Walhonding |
| 05040004 | Muskingum |
| 05040005 | Wills |
| 05040006 | Licking |

The set was enumerated from the **USGS Watershed Boundary Dataset itself**
(`hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer` layer 4), not typed from memory,
and every network point was located against the same service: mansfield → 05040002,
coshocton → 05040004, newark → 05040006, zanesville → 05040004.

**2026-08-21 pull:** 659 rows → **630 facilities** after FRS dedup (**149 POTW**, 481
non-POTW) — the network's largest POTW inventory, ahead of the Maumee's 130. 97 of the 149
carry no `receiving_water` and 17 no design flow.

**Unlike 04100010 and 05090201, this subregion IS one river's drainage tree.** Both of those
carry a "scope is wider than the name" caveat because a WBD cataloging unit is not a
watershed; that warning does **not** transfer here. The Tuscarawas and the Walhonding join at
Coshocton to form the Muskingum mainstem, and Wills Creek and the Licking enter below, so
every discharger in 0504 is genuinely upstream of the basin mouth and no unit is a
frontal-drainage sibling of another.

### What screens, and what does not

**8 of 149**, on two gages registered in `mainstem-gages.yaml`: the Tuscarawas at Newcomerstown
(03129000, DA 2,443 mi²) and the Muskingum at McConnelsville (03150000, DA 7,422 mi²). Both are
mouth-ward on their own mainstem, both carry a **cited `regulation` block quoting Straub 2001's
REMARKS verbatim** — 17 flood-control reservoirs above McConnelsville, eight plus an out-of-basin
diversion above Newcomerstown — and both are therefore `confidence: low` denominators integrating
thousands of square miles. Read a ratio here as a magnitude check, not a reach-specific finding.
All eight screened rows currently read `ok`.

Two things registered here later must still be true, and are why the Ohio River gage at Greenup
Dam is scoped `basins: [ohio-brush-creek]`: the Muskingum meets the Ohio hundreds of river miles
above it, and an unannotated gage means "not yet read against the published record", never
"unregulated".

⚠️ **Neither gage screens Mansfield, the network's own Muskingum point.** Its WWTP discharges to
Rocky Fork of the Mohican, and HUC-8 05040002 has **no usable gage at all**: every long record
ended between 1975 and 1993 (Mohican at Greer to 1982, Black Fork at Loudonville to 1991, Clear
Fork below Pleasant Hill to 1991, Touby Run to 1978) and every live gage is far under the
20-climatic-year floor (Black Fork at Shelby ~14 yr, Rocky Fork at Lucas ~3 yr, Touby Run at
W 6th ~2 yr). `rocky fork creek` and `mohican river` are deliberately unregistered, so those rows
stay `no_7q10`. Mansfield's denominator has to come from its permit's fact sheet, which this
corpus does not hold (#1429).

⚠️ **"Little Muskingum River" is a different river** — a direct Ohio River tributary in Washington
County (DA 210 mi²) that the 0504 pull picks up, and one POTW in the inventory names it. It is not
an alias of the Muskingum, so that row stays unmatched rather than borrowing a 35x-larger
denominator.

## Sandusky River basin (`sandusky-wwtp.*`)

The Sandusky / Perkins Township point, with Fremont, Tiffin and Bucyrus tracked upstream. One
HUC-8 — wholly in Ohio, and the largest single subbasin in subregion 0410, bigger than the
Auglaize:

| HUC-8 | subbasin |
| --- | --- |
| 04100011 | Sandusky |

All four network points sit inside this one unit, each located against the USGS WBD service.

**2026-08-21 pull:** 125 rows → **124 facilities** after FRS dedup (**31 POTW**, 93
non-POTW). 22 of the 31 carry no `receiving_water`.

It is a **sibling** of the Maumee and the Portage, not part of either — all three reach
Western Lake Erie independently — which is why `04100011` is absent from `MAUMEE_HUC8S` and
`PORTAGE_HUC8S`, and why no discharger here may borrow either basin's denominator.

### What screens, and what does not

**1 of 31 — and it is a violation.** The inventory contains exactly one discharger naming
"Sandusky River": **BUCYRUS WWTP**, 3.4 MGD, at the basin's headwaters.

That single row is why this basin's entry in `mainstem-gages.yaml` **deliberately does not use the
mouth-ward gage.** Registered is `04196000 Sandusky River near Bucyrus` (DA 88.8 mi²), the gage
1.5 mi west of the plant — not `04198000` near Fremont (DA 1,251 mi²), which the
"lowest gage on the mainstem" convention would have selected. Fremont integrates **14x** the
facility's drainage area, and `watermark.hydrology.basin`'s own rule forbids precisely that: a
discharger *"is never screened against a downstream river's larger 7Q10 (that would overstate
dilution into a false 'ok')."*

**The difference is the whole verdict.** On the Fremont gage this plant screens at ~4:1 and reads
`tight`; on its own reach it is a **violation** — a derived 7Q10 of 2.38 cfs (Straub's published
figure is 1.1) against a 5.26 cfs design flow, so the discharge runs roughly **two to five times
the river it enters** at low flow. The mouth-ward convention would have published "tight" over an
effluent-dominated stream. Both gages are carried in the entry — Fremont as a `cross_check_gage`,
labelled as the worked example.

Note what the regulation is here: the reservoirs Straub names 5.3–6.0 mi above the gage are
**Bucyrus's own municipal supply**. The city withdraws its drinking water above the gage and
discharges its effluent below it, and both sides of that loop sit inside the 88.8 mi² this
denominator describes.

⚠️ **A bay is not a river reach, and a 7Q10 does not describe one.** The network's own point
discharges to **Sandusky Bay** — the inventory carries the surface form `lake erie/sandusky bay` —
an embayment whose mixing volume is set by lake level, seiche and wind rather than streamflow. It
is deliberately not an alias, so that row stays `no_7q10`. A river 7Q10 served to a bay outfall is
not a conservative approximation, it is a category error.

⚠️ **If a downstream Sandusky River discharger appears in a later pull, do not leave it on this
gage.** A headwaters 7Q10 understates dilution for anyone below it — the safe direction, but still
wrong. The three downstream gages are carried as cross-checks for exactly that re-screening.

## Cuyahoga River basin (`cuyahoga-wwtp.*`)

The Akron and Shalersville points (registered 2026-11-02). One HUC-8, wholly in Ohio:

| HUC-8 | subbasin |
| --- | --- |
| 04110002 | Cuyahoga |

Both points were located against the USGS WBD service. ⚠️ **Cleveland is not in it.** The
Cleveland site's Census centroid falls in `04110003` (Ashtabula-Chagrin), so `cuyahoga` is that
site's *regional* grouping, not the HUC-8 its point drains to. NEORSD Southerly (175 MGD) is in
this inventory because it sits on the Cuyahoga; that is not a statement about where a Cleveland
campus would discharge.

**2026-11-02 pull:** 156 rows → **153 facilities** after FRS dedup (**27 POTW**, every one with a
design flow). 20 of the 27 carry no `receiving_water`, among them Akron WRF (90 MGD) and NEORSD
Southerly.

It is a sibling of the Black-Rocky, Ashtabula-Chagrin and Grand: each reaches Lake Erie on its
own, so no discharger here may borrow another's denominator.

### What screens, and what does not

**Nothing.** No Cuyahoga gage is registered in `mainstem-gages.yaml`, so every row reports
`no_7q10` or `no_receiving_water`: unscreenable, not unaffected. ⚠️ The river's last miles are
the Cleveland ship channel, a lake-influenced reach. A 7Q10 describes a free-flowing river, so
registering a lower gage must not extend an alias to an outfall at the lake.

## Mahoning River basin (`mahoning-wwtp.*`)

The Lordstown and Youngstown points (registered 2026-11-02). One HUC-8, **crossing into
Pennsylvania**:

| HUC-8 | subbasin |
| --- | --- |
| 05030103 | Mahoning |

**2026-11-02 pull:** 216 rows → **213 facilities** after FRS dedup (**39 POTW**, 3 without a
design flow). 25 of the 39 carry no `receiving_water`, among them Youngstown WWTP (35 MGD) and
Warren WPCF (16 MGD). ECHO's `p_huc` has no state filter, so the Pennsylvania reach below the
state line arrives in the same query: 39 rows hold PA permits (Lawrence County, among them
New Castle Sanitation Authority, 17 MGD). As with the Maumee's Indiana and Michigan rows, a
complete inventory needs the PA DEP permit list cross-checked against these rows. That
cross-check has not been done.

The Mahoning joins the Shenango in Pennsylvania to form the Beaver, which reaches the Ohio
hundreds of river miles above any other network basin.

### What screens, and what does not

**Nothing.** No Mahoning gage is registered, so every row reports `no_7q10` or
`no_receiving_water`. ⚠️ **The Mahoning is a regulated river:** Berlin Lake and Lake Milton
impound the mainstem above the Warren and Youngstown reach. A gage registered below them must
carry a `regulation` block in [`mainstem-gages.yaml`](../hydrology/README.md), which demotes the
derived 7Q10 to `confidence: low`. Its record must never be read as natural flow.

## Hocking River basin (`hocking-wwtp.*`)

The Lancaster and Athens points (registered 2026-11-02). One HUC-8, wholly in Ohio:

| HUC-8 | subbasin |
| --- | --- |
| 05030204 | Hocking |

**2026-11-02 pull:** 83 rows → **82 facilities** after FRS dedup (**24 POTW**, 2 without a design
flow). 15 of the 24 carry no `receiving_water`, among them Lancaster WPCF (10 MGD). Athens WWTP
(4.8 MGD) and Logan WWTP (1.6 MGD) name the Hocking River.

The Hocking meets the Ohio directly at Hockingport. It is a **sibling** of the Scioto and the
Muskingum, not part of either, so neither basin's denominator applies here.

### What screens, and what does not

**Nothing.** No Hocking gage is registered, so every row reports `no_7q10` or
`no_receiving_water`: unscreenable, not unaffected.

## Upper Wabash basin (`wabash-wwtp.*`, #2245)

The Fort Recovery point (registered 2026-12-15). One HUC-8, straddling the Ohio-Indiana line
and mostly Indiana, so most rows hold IDEM-issued permits:

| HUC-8 | subbasin |
| --- | --- |
| 05120101 | Upper Wabash |

**Built from the bulk downloads, not the live service.** ECHO's `get_facilities` answered for
this unit on 2026-12-15 and again on 2026-12-16 (**461** rows reported both days), but every
`get_qid` page of those rows came back HTTP 429 or a still-building `"Working"` result across
three spaced attempts over two days. EPA publishes the same records as two national files,
`echo_exporter.zip` (FRS facility, `FAC_DERIVED_HUC`) and `npdes_downloads.zip`
(`ICIS_FACILITIES`, `ICIS_PERMITS`), and `watermark npdes --basin wabash --bulk`
(`watermark.hydrology.connectors.echo_bulk`) reads them through the same dedup, curation and
writer as the live path. The files' own build date is recorded as `meta.pull.published`.
Each cached archive is checked against the sha256 its download recorded before a row is read,
so the published dates are the consumed archive's. A cached pair is reused unless
`--refresh-bulk` is passed; one reused past the hydro cache window is recorded as
`meta.pull.replayed: true`. To refresh, run
`watermark npdes --basin wabash --bulk --refresh-bulk` (EPA republishes the files weekly).
To rebuild every bulk-built basin at once (each whose catalog command carries `--bulk`), run
`watermark npdes --bulk --all-bulk-basins`: it reads each archive member once for all of them
and writes per-basin files identical to the one-basin runs.

A row is a **selected ICIS permit record**, not a confirmed active surface-water discharge:
the selection also admits Individual IU permits (non-NPDES, discharging to a POTW, e.g.
INP000629) and Associated Permit Records (e.g. INL023132). The POTW subset rests on ICIS
`FACILITY_TYPE_INDICATOR`, not the live `CWPFacilityTypeIndicator`. `npdes_ids_secondary`
lists only other permits that passed the same selection at the same FRS facility.

**2026-12-16 build** (files published 2026-12-13): 500 rows → **473 facilities** after FRS
dedup (**27 POTW**, 1 without a design flow). 5 of the 27 carry no `receiving_water`, all of
them Ohio permits, among them the Village of Fort Recovery (OH0025160, 0.25 MGD). Celina WWTP
(3.0 MGD) names Beaver Creek; the larger Indiana plants (Huntington 7.5 MGD, Peru 8.0 MGD,
Bluffton 6.0 MGD, Wabash 4.0 MGD) name the Wabash.

**What the bulk path cannot match, measured 2026-12-16:**

- **Membership is its own rule, not ECHO's.** The live service filters to `p_act=Y`
  server-side; no rule over the ICIS permit status reproduces its counts. Against the 25
  committed live HUC-8 counts, dropping expired permits under-counts every basin and keeping
  them over-counts every basin, and no expiry window closes the gap. The bulk path keeps each
  permit's **latest** ICIS version with status `EFF`, `ADC`, `EXP` or `NON`, and records the
  **primary** permit's status as `permit_status` on each deduplicated row. Dropping `EXP` from
  the 500 selected permits *before* deduplication gives exactly ECHO's 461 rows; dropping the
  39 `EXP` rows from the published 473-facility file leaves 434, because dedup has already
  folded some permits into one facility. The 27 POTWs are the same under either rule.
- **Field agreement.** On the Hocking and Maumee inventories, name, FRS id, POTW flag, permit
  type, HUC-8, county and formal-action count agree with the live rows. `receiving_water` is
  ICIS `STATE_WATER_BODY_NAME` upper-cased and agreed on about 72% of Maumee rows, because the
  live field comes from elsewhere. `design_flow_mgd` is the latest permit version's and was
  null on about 4% of rows that had one live. `compliance_status` is the Exporter's
  facility-level `CWA_COMPLIANCE_STATUS`, a different vocabulary from the live per-permit
  `CWPSNCStatus`. A blank `CWA_INFORMAL_COUNT` or `CWA_FORMAL_ACTION_COUNT` stays null.
- **`reported_count` is null** in the counts file: no live `QueryRows` was retrieved together
  with these rows.

Re-pull this basin live once ECHO serves its pages, and retire the bulk build then.

The Wabash is **not** an Ohio tributary basin: it reaches the Ohio River only at the
Indiana-Illinois line, so no Great Miami, Ohio Brush Creek or Ohio mainstem denominator
applies here.

### What screens, and what does not

**Nothing.** No Wabash gage is registered, so every row reports `no_7q10` or
`no_receiving_water`: unscreenable, not unaffected.

## Little Scioto–Tygarts unit (`little-scioto-tygarts-wwtp.*`, #2256)

The Portsmouth point (Project Dazzler, Green Twp), regrouped off `scioto` on 2026-12-18. Its
footprint drains straight to the Ohio **above** the Scioto confluence, so the Scioto inventory
never described its reach. One HUC-8, a corridor unit spanning both banks of the Ohio (WBD
`states=KY,OH,WV`, 2,610 km²):

| HUC-8 | subbasin |
| --- | --- |
| 05090103 | Little Scioto-Tygarts |

**Built from the bulk downloads.** The live `get_qid` read timed out on both attempts on
2026-12-18, so `watermark npdes --basin little-scioto-tygarts --bulk` read the cached archives
from the Wabash build (published 2026-12-13, retrieved 2026-12-16). Everything the Upper Wabash
section says about bulk membership and field agreement applies here unchanged.

**2026-12-16 build** (files published 2026-12-13): 187 rows → **174 facilities** after FRS
dedup (124 Kentucky permits, 50 Ohio), **30 POTW** (14 KY, 16 OH; 7 without a design flow).
Three POTWs carry no `receiving_water`: Portsmouth Lawson Run WWTP (OH0027197), Ironton WWTP
(OH0025852) and French Landing, LLC (OH0125059). Wheelersburg WWTP SD No 2 (OH0050016, 1.2 MGD)
names Pine Creek. Raceland's general permit (KYG200027) carries a `design_flow_mgd` of 999.0 and
receiving water `VARIOUS`, which is a placeholder, not a plant size.

**2026-12-21 rebuild** (files published 2026-12-20, `--bulk --refresh-bulk`, Portsmouth's
promotion review): 196 rows → **183 facilities** (126 KY, 57 OH). The POTW set is unchanged at
**30** (16 OH, 14 KY; 7 without a design flow; the same three without a receiving water). EPA's
newer files differ in nine added NON-POTW general-permit facilities, Deering Elem WWTP's and
Worthington WWTP's `compliance_status` (now "No Violation Identified"), and Ironton WWTP's
HUC-12 (050901030104 → 050901030105). No figure the screen reads changed.

**The screen reads 11 of 30 (2026-12-29, #2369).** No gage is registered for this unit. The Greenup
Dam entry is scoped `basins: [ohio-brush-creek]` because its conservatism holds only for frontage
**below** the dam (82.8604 W), and this unit's frontage runs across it. So the plants screen on cited
low flows bound to each permit in `reference/hydrology/low-flow-7q10.yaml`: 10,000 cfs for the seven
Ohio River plants above the dam, 10,600 cfs for three below it, both as Ohio EPA quotes them from
ORSANCO and as Kentucky's own fact sheets print them, and 0.0 cfs for West Portsmouth on Hygean Run. 18 rows report `no_7q10` and 1
`no_receiving_water`: unscreenable, never unaffected.

Files: `little-scioto-tygarts-wwtp.all-npdes.yaml`, `little-scioto-tygarts-wwtp.potw.yaml`,
`little-scioto-tygarts-wwtp.huc-counts.yaml`. The curated overlay
`curation/little-scioto-tygarts-wwtp.receiving-water.yaml` supplies the receiving water ECHO lacks
for Ironton (OH0025852) and Lawson Run (OH0027197).

## Middle Ohio–Laughery unit (`middle-ohio-laughery-wwtp.*`, #2597)

The 2026-12-30 run used EPA archives published December 20 and retrieved December 29.
For HUC-8 05090203, the connector selected 830 permit rows and retained 755 facilities
after deduplication by FRS Registry ID, including 32 publicly owned treatment works.
Mill Creek and Laughery Creek enter the Ohio separately. The inventory alone cannot
identify which sewer serves a downtown Cincinnati building or where it discharges.

Regenerate with `watermark npdes --basin middle-ohio-laughery --bulk`.

## Known gaps & caveats (read before using)

1. **No CWNS ID.** The ECHO CWA facility service has *no* CWNS column, so the
   requested CWNS cross-check for POTWs is not available from this API. POTW
   classification here rests solely on `CWPFacilityTypeIndicator`. (CWNS IDs would
   have to come from the Clean Watersheds Needs Survey, separately.)

2. **HUC geocoding (WATERS).** ECHO links facilities to HUCs via WATERS; not every
   NPDES ID geocodes, so a pure watershed query can miss facilities whose
   coordinates didn't resolve. `RadWBDHu8` is frequently null in the raw data — we
   use `FacDerivedHuc` (which reliably reflects the queried HUC-8) instead.

3. **Cross-state completeness.** Four subbasins (St. Joseph, St. Marys, Upper
   Maumee, Tiffin) extend into Indiana and/or Michigan. ECHO's `p_huc` *did*
   return IN/MI facilities (e.g. Auburn IN, Amboy Twp MI), but for a complete
   inventory this pull should still be cross-checked against **Ohio EPA**,
   **Indiana IDEM**, and **Michigan EGLE** NPDES permit lists; any facility in a
   state list but absent from ECHO should be flagged. *(Not yet performed — those
   state datasets are a follow-up; this is an ECHO-only inventory.)*

4. **"All" is the active CWA universe, not just process wastewater.** `p_act=Y`
   includes some non-NPDES Industrial-User/pretreatment permits and stormwater
   general permits alongside true wastewater dischargers. The `permit_type`
   (`CWPPermitTypeDesc`) and `facility_type` fields make the distinction visible
   — filter on them rather than assuming every record is a wastewater outfall.

5. **`ottawa_discharge` undercounts.** This optional flag is keyed on ECHO's
   `CWPStateWaterBodyName` string, which is null for most of the Ohio rows. **Lima WWTP
   (OH0026069, 18.5 MGD)**, the largest Lima-area POTW, is flagged only because its
   permit-cited receiving water is supplied by the curated overlay; every other
   Ottawa-River discharger ECHO leaves blank is still missing from the flag, and per the
   "no inference" rule none of them is guessed at. Use `in_lima_subbasin` (every
   Auglaize + Blanchard record) plus `county` for the broad Lima/Allen screen, and
   treat `ottawa_discharge: true` as a floor, not a complete list.

## Field reference

Each entry under `facilities:` carries these keys (`null` = ECHO returned nothing):

| field | ECHO ObjectName | note |
|-------|-----------------|------|
| frs_registry_id | RegistryID | dedup key |
| name | CWPName | |
| npdes_id | SourceID | primary permit |
| npdes_ids_secondary | (from NPDESIDs) | list of other permits at the facility |
| ownership | derived | Federal / POTW / NON-POTW |
| facility_type | CWPFacilityTypeIndicator | POTW vs NON-POTW |
| permit_type | CWPPermitTypeDesc | NPDES vs non-NPDES, individual vs general |
| design_flow_mgd | CWPTotalDesignFlowNmbr | `null` = ECHO returned no value |
| design_flow_missing | derived | `true` when design_flow_mgd is null |
| receiving_water | CWPStateWaterBodyName | sparse for OH; a curated `mode: field` row carries the document-cited value instead |
| receiving_water_source | curation | present (`curated`) only on a `mode: field` row |
| receiving_water_echo | CWPStateWaterBodyName | the verbatim ECHO value a curated row replaced |
| receiving_water_documented | curation | a `mode: caveat` correction, recorded beside the untouched field |
| receiving_water_citation | curation | the document naming the curated receiving water |
| huc8 / huc8_name | FacDerivedHuc | |
| huc12 | RadWBDHuc12 | |
| county | FacCountyName | |
| latitude / longitude | FacLat / FacLong | |
| compliance_status | CWPSNCStatus | current CWA status |
| informal_enf_count / formal_enf_count | CWPInformalEnfActCount / CWPFormalEaCnt | |
| in_lima_subbasin | derived | `true` for Auglaize or Blanchard |
| ottawa_discharge | derived | boolean; see caveat 5 |
| queried_huc8 | — | the `p_huc` this record was returned under |
| permit_status | ICIS `PERMIT_STATUS_CODE` | **bulk builds only** (the Upper Wabash): the primary permit's status; absent from live rows |

The table names the live service's fields. A bulk build (`--bulk`) reads the same fields from
the ICIS-NPDES and ECHO Exporter downloads; its Upper Wabash section above lists where they
differ.

<!-- catalog:begin (generated by `watermark catalog render`; do not edit inside) -->

**Cataloged datasets** — generated from `data/catalog/reference/`; run `watermark catalog render --apply` after editing an entry.

### `echo-cuyahoga-wwtp` — Cuyahoga-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:cuyahoga · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin cuyahoga`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/cuyahoga-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/cuyahoga-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/cuyahoga-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-great-miami-receiving-water` — Curated receiving-water overlay for the Great Miami ECHO NPDES inventory

Source: Hand-authored, document-cited corrections to ECHO's CWPStateWaterBodyName — Ohio EPA NPDES permit 1ID00001*ND and its bound fact sheet (Cleveland-Cliffs Steel Middletown Works), and permits 1PF00000*RD (City of Dayton WRF) and 1PD00020*OD (Tri-Cities North Regional WWA) · License: Public record (Ohio R.C. 149.43) — the cited permit and fact sheet are Ohio EPA records · Access: public · Site scope: basin:great-miami · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/curation/great-miami-wwtp.receiving-water.yaml` | application/x-yaml | no |

### `echo-great-miami-wwtp` — Great Miami-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:great-miami · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin great-miami`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/great-miami-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/great-miami-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/great-miami-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-hocking-wwtp` — Hocking-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:hocking · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin hocking`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/hocking-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/hocking-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/hocking-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-lima-dmr` — Lima WWTP discharge monitoring rows from EPA ECHO

Source: EPA ECHO eff_rest_services.get_effluent_chart · License: U.S. Government work (public domain) · Access: throttled · Site scope: site:lima · Refresh: static

Regenerate: `watermark dmr-rows OH0026069 --start 2007-01-01 --end 2026-11-30 --out data/reference/echo/lima/OH0026069.csv`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/lima/OH0026069.csv` | text/csv | no |

### `echo-little-miami-wwtp` — Little Miami-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:little-miami · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin little-miami`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/little-miami-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/little-miami-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/little-miami-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-little-scioto-tygarts-receiving-water` — Curated receiving-water overlay for the Little Scioto-Tygarts ECHO NPDES inventory

Source: Hand-authored, document-cited corrections to ECHO's receiving-water field: the Ohio EPA fact sheet for permit 0PD00007*PD (City of Ironton WWTP) and permit 0PD00013*PD with its bound fact sheet (City of Portsmouth Lawson Run WWTP) · License: Public record (Ohio R.C. 149.43) — the cited permit and fact sheets are Ohio EPA records · Access: public · Site scope: basin:little-scioto-tygarts · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/curation/little-scioto-tygarts-wwtp.receiving-water.yaml` | application/x-yaml | no |

### `echo-little-scioto-tygarts-wwtp` — Little Scioto-Tygarts-unit NPDES discharger inventory (EPA ECHO bulk downloads)

Source: EPA ECHO bulk downloads — echo_exporter.zip (FRS facility, FAC_DERIVED_HUC) + npdes_downloads.zip (ICIS_FACILITIES, ICIS_PERMITS) · License: U.S. Government work (public domain) · Access: public · Site scope: basin:little-scioto-tygarts · Refresh: quarterly (ttl 180d), last 2026-12-21

Regenerate: `watermark npdes --basin little-scioto-tygarts --bulk`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/little-scioto-tygarts-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/little-scioto-tygarts-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/little-scioto-tygarts-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-mahoning-wwtp` — Mahoning-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:mahoning · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin mahoning`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/mahoning-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/mahoning-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/mahoning-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-maumee-npdes` — Maumee-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:maumee · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin maumee`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/maumee-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/maumee-wwtp.potw.yaml` | application/x-yaml | no |
| `reference/echo/maumee-wwtp.huc-counts.yaml` | application/x-yaml | no |

### `echo-maumee-receiving-water` — Curated receiving-water overlay for the Maumee ECHO NPDES inventory

Source: Hand-authored, document-cited corrections to ECHO's CWPStateWaterBodyName — Ohio EPA NPDES permit 2PE00000*OD (Lima WWTP), Ohio EPA NPDES fact sheet 2PD00006 Table 12 (Van Wert WWTP), and the EPA ECHO detailed facility report for OH0135569; and to ECHO's CWPTotalDesignFlowNmbr — Ohio EPA fact sheet 2PD00013*VD (Defiance WWTP) and permit 2PF00000*OD (Toledo Bay View) · License: U.S. Government work (public domain) — the cited permits and fact sheets are Ohio EPA records · Access: public · Site scope: basin:maumee · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/curation/maumee-wwtp.receiving-water.yaml` | application/x-yaml | no |

### `echo-middle-ohio-laughery-wwtp` — Middle Ohio–Laughery NPDES discharger inventory (EPA ECHO bulk downloads)

Source: EPA ECHO bulk downloads — echo_exporter.zip (FRS facility, FAC_DERIVED_HUC) + npdes_downloads.zip (ICIS_FACILITIES, ICIS_PERMITS) · License: U.S. Government work (public domain) · Access: public · Site scope: basin:middle-ohio-laughery · Refresh: quarterly (ttl 180d), last 2026-12-29

Regenerate: `watermark npdes --basin middle-ohio-laughery --bulk`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/middle-ohio-laughery-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/middle-ohio-laughery-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/middle-ohio-laughery-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-muskingum-wwtp` — Muskingum-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:muskingum · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin muskingum`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/muskingum-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/muskingum-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/muskingum-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-ohio-brush-creek-wwtp` — Ohio Brush Creek-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:ohio-brush-creek · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin ohio-brush-creek`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/ohio-brush-creek-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/ohio-brush-creek-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/ohio-brush-creek-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-portage-wwtp` — Portage-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:portage · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin portage`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/portage-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/portage-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/portage-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-sandusky-wwtp` — Sandusky-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:sandusky · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin sandusky`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/sandusky-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/sandusky-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/sandusky-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-scioto-wwtp` — Scioto-basin NPDES discharger inventory (EPA ECHO)

Source: EPA ECHO — cwa_rest_services (CWA v2017-10-13) · License: U.S. Government work (public domain) · Access: throttled · Site scope: basin:scioto · Refresh: quarterly (ttl 180d), last 2026-12-11

Regenerate: `watermark npdes --basin scioto`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/scioto-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/scioto-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/scioto-wwtp.potw.yaml` | application/x-yaml | no |

### `echo-wabash-wwtp` — Upper Wabash-basin NPDES discharger inventory (EPA ECHO bulk downloads)

Source: EPA ECHO bulk downloads — echo_exporter.zip (FRS facility, FAC_DERIVED_HUC) + npdes_downloads.zip (ICIS_FACILITIES, ICIS_PERMITS) · License: U.S. Government work (public domain) · Access: public · Site scope: basin:wabash · Refresh: quarterly (ttl 180d), last 2026-12-16

Regenerate: `watermark npdes --basin wabash --bulk`

| file | type | lfs |
| --- | --- | --- |
| `reference/echo/wabash-wwtp.all-npdes.yaml` | application/x-yaml | no |
| `reference/echo/wabash-wwtp.huc-counts.yaml` | application/x-yaml | no |
| `reference/echo/wabash-wwtp.potw.yaml` | application/x-yaml | no |

<!-- catalog:end -->
