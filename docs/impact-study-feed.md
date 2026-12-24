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
| `facility_key` | the resolved primary campus (`null` for a facility-less site-level study) |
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

## 7. What deliberately did not change

- **No readiness coupling.** The study never locks; the projector consults the facility
  domain state only for the probes the frontend already ran (`facilityState`,
  `facilityLoadAvailable`), computed from the same `domain_states` inputs the manifest block
  gets — the shipped verdicts and the manifest readiness can never disagree.
- **No multi-facility rows.** The primary campus only; the key is threaded so a second
  campus later gets its own rows without a schema change.
- **No prose.** Narrative stays in the per-site MDX slots (`web/src/content/study/`); the
  feed carries data.
- **No catalog atom.** A pure projection over already-catalogued sources introduces no new
  dataset (the `open-questions` precedent).
