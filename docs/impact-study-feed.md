# The `impact-study` feed — design (#1804)

> feat. Phase 1 of the impact-study data-tier epic (#1803); the Python realization of the
> missing-impact-study frontend epic (PRs #1795-#1802).
> Status: **implemented** — the `impact-study` feed (`watermark.site.impact_study`,
> contract 1.44.0). The study ships as a committed, citable bundle artifact.

## 1. The problem

The missing-impact-study epic made each site's primary artifact the environmental + economic
impact study its community never received — but as a **frontend derivation**:
`web/packages/core/src/study.ts` composed every chapter's verdict (`data | partial | gap | na`)
and model (headline stats, gap findings, caveats) from the bundle's feeds at the Astro build.
The study was therefore not itself an artifact: nothing committed carried its verdicts, no
machine-readable gap inventory shipped with a bundle, and the curated gap → lead joins lived in
a TypeScript constant no export could validate.

## 2. What it is

A **post-pass projection** — like `open-questions` (#1568) and `facts` (#1587), it re-loads no
corpus and mints no claims. After `export_bundle` assembles the base feeds, the projector
re-derives each of the 15 study chapters from those same payloads and emits one row per
chapter, keyed `(chapter, facility_key)`:

```text
impact-study  ←  facility + hydrology-scenarios + thermal + grid + economics-baseline + …
                 (row counts + content probes → verdict; composers → the chapter model)
```

One `ImpactStudyItem` per chapter:

| field | meaning |
|---|---|
| `chapter` | the study chapter id (`water-supply`, `fiscal`, …) |
| `facility_key` | the resolved primary campus (`null` for a facility-less site-level study), or a further campus (§8) |
| `lead_ids` | the chapter-level curated gap → lead joins (the annex "residual asks") |
| `model` | the chapter's plain-JSON model, serialized with the frontend's own camelCase keys |

The `model` is byte-for-byte the frontend's `StudyChapterModel`: verdict + `statusReasons`,
`stats` (each wearing a `verified | inference | open` evidence tag), `gaps` (the fixed
three-line grammar — the requirement, the absence `[open]`, the ask), and the MUST-render
`caveats`. Display strings are formatted with JS semantics in Python (`Math.round` half-up,
`toFixed`, template-literal number printing) so the shipped strings are identical to what the
TS composers produce.

## 3. Parity is the contract

`studyChapterModel` prefers a shipped row **wholesale** (exact `(chapter, facility_key)`
match — a null key never wildcards onto a campus's rows), with the TS composers surviving as
the fallback for a bundle predating the feed. That preference is why drift would be silent:
a divergent projector doesn't fail a build, it changes a published verdict. Two gates make
that impossible to ship:

- **`web/packages/core/src/study.parity.test.ts`** — over every committed bundle, every
  shipped model must equal the TS-composed model (`composeStudyChapterModel`), canonicalized
  only for the null-vs-omitted optional spelling. Regenerating bundles with a drifted
  projector fails here; editing `study.ts` without re-mirroring the projector fails here too.
- **`study.guardrails.test.ts`** — the 26-bundle invariant sweep (status vocabulary, `na`
  semantics, the noun-phrase gap grammar, JSON round-trip) now runs against the shipped rows
  by construction.

## 4. Curation moved home

`STUDY_GAP_LEADS` — the strictly-curated per-site gap → lead joins (never a fuzzy keyword
match) — now lives in `watermark.site.impact_study`, its ONE owner. The export **refuses the
write** when a curated id stops reconciling against the site's own `leads` feed (the
drift-test discipline, moved to the producer), and the frontend's `studyGapLeads` became a
thin reader of the shipped row's `lead_ids`. A bundle predating the feed simply has no joins;
its gap panels degrade to the submit CTA alone.

## 5. Local assessments (contract 2.15.0)

The fifteen chapters are the questions every site can be asked. Some questions only arise in
some places: Lima's water is stored in off-stream reservoirs, so the governing frame for its
draw is the storage, not the river's flow on the day. A chapter for that would print a gap at
every site with no reservoir.

A **local assessment** is a module (`watermark.site.study_modules`) that attaches to a host
chapter and exists at a site only when a committed, cited record puts its subject there. It
rides the host's row as `modules`, which is omitted when empty.

| state | when | what ships |
|---|---|---|
| absent | no record places the subject at the site | nothing — the study is silent |
| `gap` | the subject is on the record, the screen is not | the three-line ask |
| `data` / `partial` | screened | stats and caveats; `partial` names what was withheld |

There is no `na`. Rules the build enforces:

- **The trigger is an artifact, never a profile flag.** `reservoir-drawdown` triggers on the
  supply file's own `meta.site`. A trigger with no source refuses the write.
- **A screen never ships without its trigger**, and a host chapter in the `na` watch state
  carries no module.
- **A module never moves its host's verdict**, the balance chapter, or readiness.
- **One composer, in Python.** The frontend keeps no module registry and no fallback
  derivation, because no bundle that predates the feed can carry a module. The parity suite
  does not apply; the guardrail sweep does.

The registered classes:

| module | host | triggered by | screened from |
|---|---|---|---|
| `reservoir-drawdown` | `water-supply` | the supply file's `meta.site` | the `water-budget` feed |
| `enclave-water-supply` | `water-supply` | the committed enclave profile | the `enclave` feed |
| `groundwater-dependent-ecosystem` | `groundwater` | a protected area a reviewed overlay classes as groundwater-fed | the PAD-US inventory itself |
| `waters-fill` | `stormwater` | a certification extraction stating impacts | the extraction itself |

A module screened from its own trigger record declares no feed and no ask: its trigger is
its screen, so it is either `data` or absent. A triggered module that composes no figure and
no ask refuses the export. `feed` names a feed only when that feed is dedicated to the
screen; `enclave` is not, because an enclave with no water systems still publishes it.

The campus flood overlay is deliberately **not** a module. It is reference-register context
the stormwater chapter already carries as a caveat at every site with a finding (#2373).

Add a class by appending a `ModuleDef` to `MODULES`. Never special-case a site.

The network hub (`/network`) lists every class against the sites that carry it, through
`localAssessmentIndex` in `@watermark/core`'s `study.ts`. It reads shipped rows only, so a
class no site triggers is not listed, and its denominator is the number of sites with an
exported study — a site without one was not looked at.

## 6. The fiscal chapter and the State's registers (contract 2.20.0)

The fiscal verdict starts from the site's own record: whether an executed agreement, the act that
authorized one, only a draft, or nothing is held. Beside it the chapter reads the
`local-incentives` feed, the reviewed match of each instrument to Ohio's CRA, enterprise zone and
TIF registers (`data/reference/odd-local-incentives/`).

| the site's own record | no qualifying report | a qualifying report |
|---|---|---|
| an executed agreement, or the act authorizing one | `partial` | `data` |
| only a draft, or nothing | `gap` | `partial` |

A report qualifies when its instrument is a reviewed match, it names its year, and its tax-forgone
figure is above zero. A zero qualifies only if the site's own register states a first tax year
earlier than the year the zero is about. Before the exemption begins, a zero would read as "no
cost" and say nothing. The first tax year itself does not qualify either: the State does not define
which tax year its figure covers, and Ohio real property tax is generally paid a year in arrears,
so a zero filed for that year can still describe the year before it. A blank figure counts for
nothing.

A State listing never substitutes for the site's own record, which is why the second row stops at
`partial`. Each `matched` or `not_found` instrument adds one dated sentence; `not_expected` and
`outside_register` add none. "Not on the register" is a fact about the register on that date, and
why is `[open]`. That sentence says what was searched (contract 2.21.0), because misses are not
equally strong: the CRA area number where the site's record states one, the register's name column
(company, or project for a TIF), and the one county if the name search was held to it. A search by
name only says so, as it cannot see an agreement filed under another name. Where the county's
newest row on that register is older than the instrument, the sentence gives both dates. A filed
figure is the local government's, not an auditor's, and is never called a cost. Fiscal stays
outside the balance chapter's aggregate at every verdict.

Both languages are held to `web/packages/core/src/study.fiscalRegister.fixture.json`.

## 7. Place baselines (contract 2.25.0)

Seven of the fifteen chapters are project screens. With no disclosed project they read `na`,
the watch state, and say nothing. That is honest about the screen. It also left the study
silent about the place, which has an air shed, a water supply and a receiving stream whatever
is proposed there.

A **place baseline** (`watermark.site.study_baseline`) is the other answer such a chapter can
give: what the record says about the place now, from records that exist with or without a
project. Those are the bundle's feeds and the site's `PlaceRecords`, which are committed
records keyed to the place that no feed carries. It rides the chapter's row as `baseline`, beside `model`, and is omitted where no
baseline is defined for the chapter.

- **It never reads the facility.** `build_study_baselines` drops the `facility` feed before
  any composer runs. The block is the same for a site with a project, a site without one, and
  a site whose project ended, and it renders in all three: under the screen, or under the
  watch panel.
- **It never moves a verdict.** The chapter `model` is untouched, so the parity suite still
  compares exactly what it compared. A `na` chapter stays `na` with a baseline under it, and
  the `inquiry` readiness domain, which counts verdicts, cannot rise on baseline content.
  `test_inquiry_does_not_rise_on_baseline_content` gives every chapter a substantive baseline
  at a site with no project and no records, and requires the verdicts not to move.
- **No fabricated baseline.** A baseline is `data`, `partial` or `gap`. There is no `na`. A
  defined baseline whose record is thin at a site is a `gap`, in the same three-line grammar
  as a chapter's. A chapter with no baseline **defined** ships no block, and that absence
  means "not built yet". It must not be written as a gap: several of the records a later
  baseline will read are already committed and not yet wired into a feed, and calling them
  missing would be false.
- **Composed in Python only**, like a local assessment. `study.ts` carries the type and a
  reader (`studyBaseline`) and no composer; `study.guardrails.test.ts` sweeps every bundle's
  blocks for the grammar.

Six baselines are defined.

`air` is the county's reported toxic air releases from the `rsei` feed. It is `partial` at
every site by its own scope, since it reads the Toxics Release Inventory and no ambient
measurement. It replaced a read of the same feed the watch panel made for itself at render
time, which appeared only where no project was disclosed.

`water-supply` is the county's entries in Ohio's register of large water withdrawals
(`data/reference/ohio-water-withdrawal/<county>.yaml`): how many facilities are registered,
what they reported taking from the ground and the streams in the latest filed year, how much
of that was public water systems, and the largest withdrawals by name. It is `partial` by
scope too: it reads what is taken, and no measure of what the sources can yield.

- **The year is the latest one most registrants have filed for.** A year still being filed
  would total a fraction of the county and read as a drop in its withdrawals.
- **A county not yet pulled is a gap that says so.** The register is public, so the gap says
  it "has not been pulled into this site's record" and does not read as a record someone
  withheld. `watermark water-withdrawal --county <name>` pulls one. Every Ohio county on
  the network is committed, so only a site outside Ohio reads the gap.
- ⚠️ **The register is keyed by state and county.** Fort Wayne is in Allen County, Indiana,
  whose name resolves to the same file as Allen County, Ohio. `load_place_records` reads the
  file only for an Ohio site and only when the register's own `meta` names that county; a
  test pins that Fort Wayne reads a gap and never Lima's county.

`groundwater` is the county's census of logged water wells
(`data/reference/ohio-waterwells/<county>.csv`): how many wells are on file, the median depth
to water when each was finished, the median well depth, and the aquifer materials the logs
name, ranked by how many wells tap each. It is `partial` by scope: it reads what drillers
recorded, and no repeat measurement of the water table.

- **Counts are `[verified]`; medians are `[inference]`.** A log states one well on one day.
  A median across decades of logs characterizes a water table no log states, and
  `watermark.hydrology.aquifer` tags the same statistic the same way. The percentile method is
  that module's, and a test pins the two together.
- **A blank cell is not a zero**, and a total depth of zero is a non-standard log. Both are
  left out of the figure they would distort, and each figure says how many logs it used.
- **A lone log does not set the date span.** The census carries a log dated 1199, two dated
  in the 2090s, and two dated more than a year after their county's census stops. A single log more than 50
  years before the next, or more than a year after the one before it, is left out of the
  span, and the span names it: "logs dated 1942–2020 (1 dated 1199 left out)". It stays in
  every count. The early bound is wide because a county's earliest logs are scattered; the
  late one is narrow because a register is continuous up to its last refresh.
- **Aquifer names are the logs' own.** "Sand & gravel" and "Gravel & sand" stay separate;
  merging them would be a reading of the logs, not a count of them.
- **The same state gate as the register**, plus one the CSV allows: a census in which any row
  names another county is refused whole. Every Ohio county on the network is committed, so
  only a site outside Ohio reads the gap.

`stormwater` is the rain the place gets: NOAA's Atlas 14 design-storm table (the 24-hour
storm that comes once in 2 years and once in 100, with every duration and period on file in
the table) and the precipitation of an average year from NASA POWER's climate averages. It is
`partial` by scope: it reads how much rain falls, and no measure of where it runs.

- **Keyed by the site's own point, in any state.** Both files are point queries at the
  profile's registered coordinate (`corridor_ddf_relpath`, `climatology_relpath`). The guard
  is the point: a file whose recorded point sits more than 0.01° from the site's is treated
  as absent. There is no state gate, because both sources are federal.
- **A site with the average and no storm table says so.** It shows the yearly figure with a
  stated gap beside it, and stays `partial`. Every site has the table today; the path is kept
  for a site onboarded before its Atlas 14 pull lands.
- **The yearly figure is a conversion**, from NASA's millimetres a day to inches a year, and
  its `sub` prints the source value. The committed file does not record which years the
  average covers, and a caveat says so.
- **"Once in N years" is NOAA's average recurrence interval** (the partial-duration series),
  which is why the label does not say "a 1-in-N chance each year".

`heat` is how low the streams here run: USGS's published low-flow statistics (SIR 2024-5075,
appendix 1, table 1.1) at the stream gages registered on the site's profile. It shows the
lowest 7-day and 1-day flow expected once in 10 years and the average flow at the first
registered gage the report lists, with every listed gage in the table. It is `partial` by
scope: it reads how little water the stream carries, and no measure of how warm it runs.

- **Keyed by gage number.** No two streams share one, so there is no name to confuse. The
  reader is `watermark.hydrology.published_low_flow`, which keeps the April-March year only
  and every figure as the publisher's own string (`0.00`, `1,280`).
- **The reader is strict.** The bytes are pinned by sha256 in the folder's README, so a row it
  cannot place raises. It finds 108 gages in the committed file.
- **A gage the report leaves out is named, never read as a dry stream.** The report does not
  list every gage, and its README records that absence is not evidence about the stream. A
  caveat names each registered gage it lacks; a site none of whose gages it lists reads a gap
  that says so (6 sites), as does a site with no registered gage (11) and Fort Wayne, whose
  gages are Indiana's.
- **Not the regulatory figure.** Ohio EPA's fact sheets cite their own low flows for the same
  streams, and the thermal screen divides by those. The two differ because the years differ,
  and a caveat says neither corrects the other.

`fiscal` is the local property-tax deals already filed for the county: the Ohio Department
of Development's community reinvestment area (CRA), enterprise zone (EZ) and tax increment
financing (TIF) registers (`data/reference/odd-local-incentives/`). It shows how many of each
are on the register, with each register's date range and the State's data date in the table.
It is `partial` by scope: it counts deals, and reads no figure for the tax they exempt.

- **Keyed by county FIPS, never by name.** The pull record (`pull.yaml`) names every county
  it covers with its FIPS code, and the loader matches the profile's `rsei_fips` against
  that. Fort Wayne's `18003` matches nothing, so it reads a gap and never Allen County, Ohio.
- **A register out of step with its pull record is treated as absent.** The loader counts a
  county's rows in each CSV against the pull record's own count and refuses on a mismatch.
- **Zero is a finding, not a gap.** The pull lists every network county, including those with
  no row. Adams County reads three zeros, beside the caveat that a register holds only what
  was filed.
- **No dollar figure, by rule.** That folder's README says an exempted value is not tax
  forgone, the TIF register publishes no dollar figure at all, and every CRA tax figure is a
  2022 report. A test keeps a `$` out of the block.
- **The caveats are the register's own limits**, each from that README: a deal never filed is
  not there; the CRA register lists agreements and not areas; the enterprise zone list repeats
  some agreement numbers; the State's map counts more TIF projects than its export returned
  for a few counties; and some TIF rows name no county. The last three appear only where they
  apply.
- **It reads the county's register, not the site's instrument.** `site-instruments.yaml`, the
  reviewed match of a project's own deal to a row, is not read. A project's deal is counted
  only if its local government filed it, like any other. That match belongs to
  the chapter's screen (§6), which reads it through the `local-incentives` feed. The two sit on
  one page and answer different questions: the screen, what the State lists for this project's
  instruments; the baseline, how many deals the county already has on file.

Every project-dependent chapter but `balance` now has a baseline. `balance` synthesizes the
screens and has no state of its own; a test keeps a baseline off it.

## 8. A second campus (contract 2.30.0)

A place can hold more than one live data center. Wilmington has two: the Cosler Farm campus and
the Ardent/TAC corridor. The site's own fifteen rows come first in the feed. Each further live
data center then gets fifteen rows of its own, keyed by its `facility_key` (#1837). A reader
matches the pair and never indexes the feed by `chapter` alone.

**The sizing models still run on the primary alone.** The water scenarios, the load share, the
dispersion runs, the drawdown screen and the flood overlay are site-level feeds that describe the
primary campus. A second campus's chapters therefore take a separate path
(`_sibling_chapter`, `siblingChapter` in `study.ts`) and read two things only:

- its own `facility` row. `it_load_grounding` grades the load alone, so a documented cooling method
  never passes an estimated load off as a filed one. A stated intake (`makeup_mgd`) is shown with its
  citation and makes the water chapter `partial`, because no screen has been run on it;
- facts about the place, labelled as the place's: county employment, the utility as a county
  benchmark, and the count of the place's land and legislative instruments, which says it is not
  sorted by project.

Everything else is a `gap`. Its wording says what the record *ties to this project*, never that a
document does not exist, because the site may hold one nobody has attributed.

- **No leads, local assessments or baselines ride these rows.** The first two were reviewed
  against the main project. The baseline is the place's, and it ships once.
- **The `inquiry` domain reads the site's own rows only**, so a second campus's gaps cannot lower
  it.
- **An ended project, a mill or an installation beside a campus gets no study**, and `study.ts`
  refuses to compose one for its key.

Every facility study uses `/network/<slug>/study/f/<facility-key>/`. The facility with
full models has a page per chapter. A second campus uses chapter anchors on its cover.
Running the models per facility waits for a second campus that discloses a load (#1837).

## 9. What deliberately did not change

- **No readiness coupling.** The study never locks; the projector consults the facility
  domain state only for the probes the frontend already ran (`facilityState`,
  `facilityLoadAvailable`), computed from the same `domain_states` inputs the manifest block
  gets — the shipped verdicts and the manifest readiness can never disagree.
- **No prose.** Narrative stays in the per-site MDX slots (`web/src/content/study/`); the
  feed carries data.
- **No catalog atom.** A pure projection over already-catalogued sources introduces no new
  dataset (the `open-questions` precedent).
