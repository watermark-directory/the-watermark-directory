"""The content-bundle contract — typed models for every feed the frontend reads.

These Pydantic models *are* the contract (issue #53, Tier 1). Each ``export_X`` in
the ``watermark.site.*`` modules returns one of these, and :mod:`watermark.site.export` writes
them under ``data/site/bundle/`` with a ``manifest.json`` and a JSON Schema per feed
(generated from these models, so schema and code never drift).

Two primitives carry provenance into every figure-bearing feed (issue #60), so a
consumer can render ``[verified] cite p.X`` or an approximate ``~`` value purely from
the bundle — no re-deriving:

* :class:`Citation` — where a value came from. Its ``source_kind`` maps onto the
  dossier's evidence discipline exactly as :class:`watermark.hydrology.model.ProvenancedValue`
  does (``document``/``connector`` → ``verified``; ``assumption``/``derived`` →
  ``inference``); ``verified`` is a derived boolean the frontend reads directly.
* :class:`Figure` — a number that preserves the ``~`` approximate marker as *data*
  (``approximate: true``), not as formatted text.

The already-provenanced feeds (rsei, lei, economics-baseline, hydrology-scenarios)
export their existing :mod:`watermark` Pydantic models unchanged — they already satisfy the
#60 discipline through ``ProvenancedValue`` / an inventory ``meta.source`` — so this
module only models the feeds whose renderers worked off dataclasses or raw dicts.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, computed_field, model_validator

from watermark.air.aermod.dispersion import ConcentrationScreen
from watermark.air.aermod.runs import DispersionRun
from watermark.air.aermod.schedules import OutageWeather
from watermark.air.aermod.windows import PlacementExperiment, WindowRun
from watermark.air.residential import ResidentialInventory
from watermark.facility.power import ServiceExpansion
from watermark.facility_plan import BuildingPlan
from watermark.provenance import Confidence as Confidence
from watermark.provenance import EvidenceRegister, source_is_verified
from watermark.provenance import SourceKind as SourceKind
from watermark.site.readiness import State, Tier  # the readiness vocabulary SSOT (#1220)
from watermark.sites import (
    CoolingModelType,
    DcEndUse,
    FacilityKind,
    FacilityLifecycle,
    GensetRatingBasis,
    IndirectDischarge,
    ItLoadGrounding,
)  # the facility vocab (#1628 / #1664 / #1771)
from watermark.sites._model import (
    CampusInfrastructure,
    FacilityBoundary,
    FiledCampusCapacity,
    HB176Assessment,
    HB176Review,
    PermitEquipment,
    ProjectPoint,
)

# --- bundle contract version ---------------------------------------------------
# Bumped per the back-compat policy in data/site/bundle/README.md: PATCH for additive
# optional fields, MINOR for new feeds, MAJOR for a breaking field change/removal.
# 1.1.0: added the `concepts` feed (issue #68, the wiki concept-glossary store).
# 1.2.0: source-document rendering (epic #274) — `DocumentItem` gains real
#   `media_type`/`render_class` (#275), `RecordItem` gains the `source_doc_*` join (#276).
# 1.3.0: `DocumentItem` gains `published` — the default-deny public allowlist flag (#280).
# 1.4.0: adds the `network` object feed — the cross-site basin synthesis (watermark.network; #308/#323).
# 1.5.0: adds the `hypotheses` + `hypothesis-assessments` feeds — the boom-origin hypotheses and their
#   (site x hypothesis) evidence cells (watermark.hypotheses; #308). The directory reads these instead of
#   the formerly-hardcoded frontend tables, so each cell now ships with a Citation.
# 1.6.0: adds the `catalog` feed — the published data catalog (watermark.catalog projected to
#   CatalogItem + the reconcile observed snapshot; epic #631 Phase 3 / #659).
# 1.6.1: the manifest gains `site` — the network-site slug a bundle is for, so it self-identifies
#   (per-site bundle scoping; #762).
# 1.7.0: adds the per-site `leads` feed — the open-leads board read from a committed per-site store
#   (`data/site/leads.yaml`, slug-scoped), so a peer carries its own leads, not Lima's (#796).
# 1.8.0: adds the optional `ask-embeddings` feed — all-MiniLM-L6-v2 document vectors for hybrid
#   BM25 + vector retrieval (#329); absent when `watermark export --no-embeddings` is used.
# 1.9.0: `hydrology-scenarios` rows gain `cooling_model` (top-level, on the scenario, and on its
#   basis) plus the basis honesty flags `method_disclosed` / `is_bracketed` and the hybrid
#   `seasonal_months` — the cooling-model typology (epic #1060). An `unknown` model means the
#   method is undisclosed: render the bracketed range, never a single headline (#1057).
# 1.10.0: keep annual time series (issue #1111). `economics-baseline` trend points (`YearTotal`)
#   gain `establishments` and now span a decade (QCEW 2014-2024, not two years); adds the
#   `consumer-energy` feed — the EIA state price/sales dataset with each series' full annual
#   history (`points`) plus its latest cited value, so the site can chart price trends.
# 1.11.0: adds the `catalog-index` object feed — the hydrated catalog of addressable "grabbable"
#   atoms (handle grammar `<kind>:<site>:<local_id>`) the user-authored Stories write/read paths
#   resolve against, plus `catalog_version` for handle-drift revalidation (epic #1090 / #1093).
# 1.12.0: adds the `economics-demand-pressure` object feed (#1105) — the facility demand→consumer-
#   price-pressure sensitivity (`FacilityDemandPressure`): households-equivalent, demand share, and
#   the STYLIZED price-pressure band, each a `ProvenancedValue`. Facility-gated — absent for a thin
#   site with no documented facility (mirrors `derive_demand_pressure`'s own gate).
# 1.13.0: adds the `routed-hydrograph` object feed (#1184) — the loop's design-storm hydrograph
#   routed down the cited confluence graph via Muskingum-Cunge (`RoutedHydrographNetwork`): the
#   routed vs. naive-summed outlet hydrograph series, the peak `attenuation_pct` + `lag_hr`, the
#   per-reach attenuation/lag table, and the `site` label. Absent when the topology or reach
#   table is missing.
# 1.14.0: the cooling `basis` (`CoolingBasis`, embedded in `hydrology-scenarios`) gains the optional
#   `makeup_high` ProvenancedValue — the campus intake at the upper consumptive bound (#1153), read
#   by refill instead of back-calculating consumptive_high/consumptive_fraction across incompatible
#   per-archetype bases. Additive/optional: absent (null) for the fraction-uncertainty archetypes.
# 1.15.0: `economics-baseline` surfaces QCEW wages (#1109) — the county total and each sector gain
#   `avg_annual_pay` (USD/year) and `avg_weekly_wage` (USD/week) `ProvenancedValue`s (already in the
#   fetched CSV, previously dropped). Optional/backward-compatible: a suppressed or zero-wage slice
#   omits the field rather than asserting a fabricated $0.
# 1.16.0: adds the `energy-burden` object feed (#1110) — median household income (Census B19013)
#   with derived electricity / gas / combined household energy burden (% of income), a fully
#   `[derived]` consumer-impact metric alongside `consumer-energy`. Present only where the site's
#   committed baseline carries income; absent (section degrades) otherwise.
# 1.17.0: the manifest gains the `readiness` block (#1220/#1222) — the standing domain-activation
#   readiness (`SiteReadiness`): the five domains' `absent|seeded|live` states plus the derived
#   `tier` (`stub|backdrop|case|reference`), recomputed at every export from feed counts + the
#   profile (watermark.site.readiness). The frontend reads it instead of re-deriving section gating.
# 1.18.0: adds the air-quality & backup-generation dispatch feeds (epic #1172, #1181) —
#   `air-scenarios` (Tier-0 emissions scenarios + synthetic-minor NSR cap check, #1177) and
#   `air-dispersion` (Tier-1 AERMOD concentration screen vs NAAQS, event-anchored, #1182).
#   Dispersion is facility+permit-gated (absent → section locks); dispersion runs carry
#   `available=False` when the AERMOD binary/met is absent (deck + NAAQS basis real, no
#   fabricated concentration). Both reuse the domain models (watermark.air), like hydrology-scenarios.
# 1.19.0: adds the `air-dispersion-field` collection feed (epic #1237 / #1232) — the gridded AERMOD
#   concentration surface per pollutant (`DispersionField`) the deck.gl FieldLayer renders: the
#   receptor grid reshaped into per-averaging-period `values[]`, the model-grid→lon/lat `geo_ref`
#   corner box, per-period NAAQS lines, and a fixed `provenance: assumption` marker (the CBI-redacted
#   stack ⇒ [inference]). Reference-site gated; `available=False` with empty `values` when the AERMOD
#   binary/met is absent (geometry real, no fabricated concentration).
# 1.20.0: adds the `reach-network` object feed (epic #1237 / #1235) — the real river-centerline
#   geometry (`ReachNetwork`) the deck.gl FlowLayer particle-advection viz advects over: one
#   downstream-oriented `ReachLine` (lon/lat polyline) per model reach node, keyed by `node_id`
#   so the frontend joins flow magnitude (routed-hydrograph) + deficit (hydrology-scenarios) by
#   node. Geometry is verbatim NHDPlus via USGS NLDI (watermark.hydrology.reach_geometry),
#   committed under data/reference/hydrology/reaches/. Reference-site gated like routed-hydrograph;
#   absent when the committed centerline file is missing (nothing invented).
# 1.21.0: adds the `greenops` object feed (#1076/#1084) — Watermark's own compute footprint
#   (`GreenopsReport`): the usage → electricity → water derivation, with headline stats,
#   compute-by-function / AI-by-task / monthly-electricity / water breakdowns, and a methodology
#   block, every figure a `ProvenancedValue` tagged reference/derived/assumption (never verified —
#   our own consumption is modeled, not metered). Global like `network`: emitted into every
#   bundle identically from the committed data/reference/greenops/footprint.yaml (a modeled
#   placeholder when that artifact is absent, so the feed is never skipped).
# 1.22.0: adds the `water-seasonal-field` object feed (epic #1237 / #1236) — the seasonal
#   evaporation / net-atmospheric-withdrawal climograph the deck.gl FieldLayer renders as a
#   cartesian month-axis strip (Phase 2, water). The field scalar is net atmospheric withdrawal
#   (reference ET0 - precip, mm/day, from the cited NASA POWER normals + FAO-56 ET0); the deficit
#   boundary (net=0) is the threshold isopleth. The per-month low-flow `multiple` rides along for
#   the SSR table/probe and is [inference] (it screens the modeled buildout draw). Reference-site
#   gated; `available=False` with empty `months` when the climate/scenario inputs are absent.
# 1.23.0: adds an optional quantitative range to `ProvenancedValue` (#760) — `low`/`high`
#   absolute bounds around the central `value`, distinct from the qualitative `confidence`.
#   A measured/derived estimate whose honest representation is a band ("226 ± ~35 ac") now
#   carries the spread as data rather than prose in the citation, so the bundle/frontend and
#   the uncertainty engine (#271) consume it uniformly. Both bounds optional (a document-
#   verbatim figure stays a single value); back-compatible — every feed embedding a
#   `ProvenancedValue` gains the two nullable fields.
# 1.24.0: adds the `contacts` collection feed — the curated per-site directory of human contact
#   points (petitioners, organizers, officials, community groups, outlets) a reader can reach.
#   Slug-scoped committed YAML (`data/site/contacts.yaml`, sibling reads its own `<slug>/`),
#   modeled like `leads` (#796): every contact names a real `source` (no fabricated people, per
#   the data-discipline rules) and carries only *public* routing (`links`) — private hand-off
#   addresses stay server-side. The spine the petition-connect + bulletin surfaces reference;
#   absent → the feed is skipped and the section degrades. Back-compatible (additive feed +
#   the `contact` catalog kind).
# 1.25.0: adds the `facts` collection feed — the normalized `(subject, predicate, value, unit,
#   status, evidence)` projection over the bundle's already-provenanced numeric facts (#1587,
#   epic #1579 Phase 3). A `catalog-index`-style post-pass (`watermark.site.facts`): it mints no
#   values and copies no payloads, it re-keys each `ProvenancedValue` already in the economics /
#   greenops / hydrology / air feeds (plus the derived facility `PowerBasis`) into one flat,
#   queryable table so a fact question is a tiny retrieval + arithmetic, not a whole-record pull.
#   `status` is the evidence-discipline tag derived from each value's `source_kind`
#   (`watermark.provenance.evidence_tag`: document/connector→verified, reference→reference,
#   assumption/derived→inference; `open` is reserved for unquantified facts). `evidence` reuses
#   the shared provenance shape but `page` stays null where the source `ProvenancedValue` carries
#   none — never invented (chain of custody). Powers the `get_facts` MCP tool. `rsei`/`records`
#   projection + `aggregate_facts` (#1588) are deferred follow-ups. Back-compatible (an additive
#   collection feed; registered in the `catalog` like any dataset, no new catalog-index kind).
# 1.26.0: adds the `passages` collection feed + its `passage-embeddings` companion — the page-level
#   excerpt index the `search_passages` MCP tool returns instead of a whole extracted record (#1589,
#   epic #1579 Phase 3). `passages` carries one `PassageItem` per text-bearing page of a *published*
#   source PDF (scoped to the default-deny publish allowlist #280, so no non-published source text
#   ships): `document_id` joins to the `documents` feed / `get_document` by `DocumentItem.rel`, `page`
#   is the 1-indexed printed page, `text` is the pypdf text-layer extraction verbatim (garbled OCR for
#   scans — a locator, never a transcription; image-only pages are omitted). `passage-embeddings` is
#   the all-MiniLM-L6-v2 vector companion (the same 384-dim space as `ask-embeddings`) for the hybrid
#   BM25+vector search; like `ask-embeddings` both feeds are always emitted (empty when the source PDFs
#   are absent / `--no-embeddings`) so the schema set stays stable. Not cataloged (a retrieval index,
#   like `ask-embeddings`). Back-compatible (two additive feeds, no changed shapes).
# 1.27.0: adds the `open-questions` collection feed (#1568, epic #1560 workstream B) — the aggregated
#   still-open threads of the corpus, each with provenance. A post-pass projection
#   (`watermark.site.open_questions`) over the just-assembled `leads` + `hypothesis-assessments` feeds:
#   every `[open]`-tagged lead (wired to the `lead:kind:question` / `lead:status:unanswered` label
#   vocabulary) + every `[open]`-tagged hypothesis cell, ported from yidam's `open-questions` model
#   (open ⇔ the `[open]` tag). Skipped for a site with no open threads, so `hasFeed("open-questions")`
#   is false and the section degrades rather than shipping an empty list. Not cataloged (a derived
#   view — the underlying leads are already cataloged). Back-compatible (one additive feed).
# 1.27.1: `DocumentItem` gains optional version/duplicate-cluster metadata — `duplicate_cluster`,
#   `canonical_document_id`, `version`, `supersedes` (#1590, epic #1579 Phase 3), projected from the
#   curated custody manifest (`data/site/document-versions.yaml`) by watermark.site.docversions so
#   retrieval can collapse a filing's versions to the canonical one while retaining a superseded
#   version's distinct evidence (`deduplicate` / `version_policy` args on search_corpus/passages).
#   Additive/optional — absent for a document with no declared cluster (PATCH, back-compatible).
# 1.28.0: adds the `corpus-index` collection feed (#1573, epic #1560 workstream C) — the at-a-glance
#   map of the yidam corpus mirror, one `CorpusNodeItem` per projected node with its display `kind`,
#   in/out degree, line count, and freshness (last commit of the committed source it derives from).
#   A post-pass over the just-built `Mirror` (`watermark.site.corpus_index`): `links_in`/`links_out`
#   are the resolved edge counts, `lines` replicates `write_mirror`'s serialization for parity with
#   `yidam corpus-index`, and `updated` is the newest git commit date over the node's backing corpus
#   file(s) (null when a node is aggregated/code-derived — never fabricated). Always emitted (every
#   site's mirror has ≥1 node), so the schema set stays stable. Not cataloged (a derived view of the
#   corpus, like `open-questions`). Back-compatible (one additive feed).
# 1.29.0: the manifest gains an optional `exports` block (#1574, epic #1560 workstream D1) — the
#   graph exports (RDF Turtle + JSON-LD, GraphML) of the corpus mirror (#1561), rendered by
#   `watermark.site.graph_exports` and written under the bundle's `exports/` as downloadable
#   research artifacts (the wiki graph page links them). Each `ExportRef` names a file, its media
#   type, format, and node/edge counts. Additive/optional — absent when the mirror wasn't
#   projected for this bundle (a redirected/test export); the frontend degrades to no downloads
#   (one additive manifest field, no changed feed shapes, back-compatible).
# 1.30.0: adds the `corpus-nodes` retrieval feed (#1575, epic #1560 workstream D2) — the searchable
#   substrate behind the wiki "ask this concept" affordance. A second post-pass over the same
#   `Mirror` the `corpus-index` map is built from (`watermark.site.corpus_nodes`), but carrying each
#   node's *searchable text* (`text`, the one canonical `node_text` the semantic index also embeds,
#   so the lexical and vector surfaces tokenize the same content), its evidence tag when it bears one
#   (`evidence`), its page key (`ref`, a concept slug today), and its undirected 1-hop adjacency
#   (`neighbors`) so the frontend can scope client-side lexical retrieval to one concept's corpus
#   neighborhood — no server, offline. Always emitted (the mirror is never empty), so the schema set
#   stays stable. Not cataloged (a derived retrieval index, like `corpus-index`/`open-questions`).
#   Back-compatible (one additive feed).
# 1.30.1: the `rsei` feed (the `RseiInventory` model) gains a per-facility `top_water_chemicals`
#   array — each facility's cumulative pounds released *to water* by chemical (the media-3 breakdown,
#   reconciling to `pounds_by_media["water"]`), the input the chemical-specific toxic screen reads
#   (WS-07 / #1607). Additive/optional (absent facilities default to `[]`), so an existing rsei.json
#   without it stays valid — PATCH, back-compatible.
# 1.30.2: each `hydrology-scenarios` `AssimilativeCheck` gains `effluent_credited_ratio` +
#   `effluent_credited_flag`, and its long-reserved `upstream_returns` field is now *computed*
#   (WS-15 / #1615): the permitted effluent already in the reach (Σ other WWTPs sharing the
#   receiving water) credited into a second, effluent-credited dilution ratio, presented alongside
#   the conservative cited-7Q10-only `dilution_ratio` (unchanged). Additive/optional (all three are
#   null when a plant is alone on its stream), so an existing feed row stays valid — PATCH,
#   back-compatible.
# 1.30.3: each `routed-hydrograph` reach (the `ReachRouting` model) gains `subreaches` + `courant`
#   — the sub-reach discretization the Muskingum-Cunge routing ran at (WS-09 / #1609): the reach is
#   split into `subreaches` Courant≈1 steps routed in series (curing the coarse-single-step
#   coefficient blow-up the old output clamp masked), and `courant` (c·Δt/Δx, ≈ 1) is the routing
#   validity flag. Additive with defaults (`subreaches=1`, `courant=0.0`), so an existing
#   routed-hydrograph.json without them stays valid — PATCH, back-compatible.
# 1.31.0: adds the `facility` collection feed (#1628, epic #1626 F2) — the machine-readable
#   projection of the now multi-facility `SiteProfile.facilities`: one `FacilityItem` per disclosed
#   campus carrying its lifecycle `status`, structured `operator` / `end_use`, IT-load bracket,
#   site-plan disclosure, cooling archetype, and resolved geometry link. The manifest gains an
#   optional `facility` summary block (`FacilitySummary`: the primary campus's status + the facility
#   count) the frontend reads for the per-site status badge (retiring the hardcoded TS
#   `FACILITY_STATUS` dict), and the `network` feed's `NodeActivity` gains `facility_status` /
#   `operator` / `end_use` / `facility_count`. Facility-gated (feed skipped, block absent for a
#   facility-less site). One new feed → MINOR, back-compatible (the manifest block + activity fields
#   are optional, so a pre-1.31 bundle degrades to `investigation`).
# 1.32.0: the `defense-contractors` feed's `DefenseContractorItem` gains a resolved federal-dollar
#   join (#1662, ME-C): each seed prime carries the USASpending awards its matched corpus entities
#   resolve to (`awards` — `ContractorAward` with `total_obligations`, `nexus`, a defense-vs-civilian
#   `defense_share`, the trailing `annual_obligations` flow, and the top `by_psc` / `by_naics`
#   category mix), plus a rolled-up `total_obligations` scalar + strongest `nexus`. The federal
#   dollars already reached the entity graph; this joins them to the feed that names the contractor.
#   Additive/optional (a contractor with no matched award keeps empty `awards` / null totals), so a
#   pre-1.32 defense-contractors.json stays valid — MINOR, back-compatible.
# 1.32.1: each `hydrology-scenarios` `ScenarioResult` gains three optional provenanced fields
#   (#1633, epic #1626 F7) — `receiving_summer_30q10` + `receiving_1q10` (the cited seasonal design
#   low flows) and `campus_routed_discharge` (the demand node's own routed industrial discharge,
#   Lima's FM-2). They surface figures already grounded in the balance / low-flow table so the
#   frontend dilution model reads them per-site instead of hardcoding Lima's floors + FM-2 constant.
#   All three default null (a scenario without them stays valid) — PATCH, back-compatible.
# 1.33.0: the `economics-baseline` feed is made honest about the federal / military employment the
#   county QCEW cannot see (#1661, ME-B). `IndustryEmployment.latest` gains `government` — the
#   federal/state/local ownership slices (QCEW own 1/2/3, agglvl 71) the private-ownership sector
#   mix structurally cannot show, closing the total-vs-sectors reconciliation (at a federal enclave
#   the federal row is the county's largest employer yet carries no NAICS sector). `EconomicBaseline`
#   gains `unit_caveat` (the county-straddle caveat promoted from prose `note` to a structured field)
#   and `coverage_note` (a standing caveat documenting the excluded uniformed active-duty military).
#   All additive/optional (government defaults `[]`, unit_caveat null, coverage_note a model default),
#   so a pre-1.33 economics-baseline.json stays valid — MINOR, back-compatible.
# 1.33.1: each `hydrology-scenarios` `AssimilativeCheck` gains the acute pair `acute_low_flow` +
#   `acute_dilution_ratio` + `acute_flag` (WS-08 / #1608). The screen matches the design flow to
#   the criterion type — chronic aquatic-life dilution at the cited 7Q10 (`dilution_ratio`,
#   unchanged) and **acute** at the cited **1Q10** — because banding an acute limit with the
#   chronic design flow understates the constraint (a standard reviewer objection). All three are
#   null when the fact sheet omits the 1Q10; a cited 1Q10 = 0 cfs (a stream that runs dry at design
#   low flow) yields a 0:1 acute ratio (no acute capacity). Additive/optional, so an existing
#   hydrology-scenarios.json row stays valid — PATCH, back-compatible.
# 1.34.0: the `records` feed's closed RecordGroup enum gains two genres (#1746, epic #1744;
#   fulfills the Findlay TAXONOMY-GRANTS lead): `enforcement` (an `order` payload block —
#   consent decrees, OEPA Director's Final Findings & Orders, closure/extension letters) and
#   `finance` (an `award` block — WPCLF/OWDA loans, principal-forgiveness awards, federal
#   grants). Until now these genres had no honest bucket and were filed under `permits-epa`
#   with a disclosed TAXONOMY NOTE. Enum growth is additive for feed READERS (a pre-1.34
#   records.json remains valid) but a pre-1.34 records.schema.json rejects the new group
#   values — MINOR, back-compatible for data, schema refresh required.
# 1.35.0: adds the `grid` object feed (#1642, GP-E E1) — the per-site **grid backdrop**
#   (`watermark.grid.model.GridProfile`): the cited electric-service chain (serving utility,
#   holding company, balancing authority, wholesale RTO, retail regulator — each a `CitedFact`),
#   the EIA-861 utility annual profile (retail sales / customers / average price), the EIA-930
#   balancing-authority annual load, and, where a campus is disclosed, the `load_share` block
#   expressing its draw as a share of the utility / BA / state denominators. This was the richest
#   per-site grid artifact in the repo and it reached only a CLI-produced reference file
#   (`SiteProfile.grid_relpath`), never the bundle — so the presentation tier had no feed carrying
#   the grid backdrop and filled the vacuum with hand-copied Lima constants (`gridLoad.ts`'s
#   `AEP_OHIO_RETAIL_GWH` / `OHIO_RETAIL_GWH`), a second uncontrolled copy of the EIA
#   denominators. Grid identity joins the **backdrop floor** (`watermark.site.readiness`): it
#   describes the *place*, not the campus, so a facility-less peer carries it with `load_share`
#   null rather than nothing at all. Exported as its own already-provenanced Pydantic model like
#   `rsei` / `economics-baseline` (`ProvenancedValue` + `CitedFact` carry the #60 discipline), so
#   no new model is defined here. One new feed → MINOR, back-compatible (a reader that doesn't
#   know `grid` is unaffected; a pre-1.35 bundle simply has no grid backdrop to render).
# 1.36.0: the `defense-contractors` feed carries its evidence discipline in the type system
#   instead of in prose (#1663, ME-D). `DefenseContractorItem` gains `tag` + `tag_basis` — the
#   register of the item's corridor-presence claim (`open` when nothing matched, `inference` for a
#   bare owner/party name-pattern hit, `verified` only when a UEI-pinned award's curated `nexus`
#   corroborates it), retiring the page's "leads, not verdicts" callout as the *only* carrier of
#   that caveat. `ScanParcel` gains the pair the old scan conflated: `record_tag` for the GIS
#   columns themselves (verbatim from the county service → `verified`) and
#   `attribution` / `attribution_tag` / `attribution_basis` for what the scan claims the parcel IS
#   — at Lima, the `[inference]` JSMC identification that previously existed only as a free-text
#   prefix inside `meta.army_controlled_note`. The attribution text + register are sourced from the
#   site profile's `GisDefenseMeta` (never parsed out of the note), so a peer states its own.
#   All six fields carry defaults, so a pre-1.36 defense-contractors.json stays valid — MINOR,
#   back-compatible.
# 1.37.0: adds the `drawdown` object feed (groundwater well-drawdown thread) — the reference
#   site's Theis cone-of-depression screen (`watermark.hydrology.drawdown.DrawdownResult`) over the
#   ODNR well-log census + the literature aquifer parameters. Carries the `[inference]` apex
#   drawdown (a transmissivity-bracketed `ProvenancedValue`), the radius of influence, the count of
#   domestic census wells within it, the cone profile for the AquiferSection figure, and the
#   hypothetical-pumping scenario + caveats. Its headline is the inverse finding: a hyperscale
#   groundwater stress DEWATERS the low-transmissivity limestone aquifer — corroborating the
#   campus's reliance on municipal surface water. Reference-gated by construction (only a site with
#   a committed well-log census + a resolvable cooling basis produces it; `load_drawdown` returns
#   `None` otherwise → feed skipped), and exported as its own already-provenanced model like `grid`
#   / `rsei`, so no new model is defined here. One new feed → MINOR, back-compatible (a reader that
#   doesn't know `drawdown` is unaffected; a pre-1.37 bundle simply has no cone to render).
# 1.38.0: adds the `dewatering` object feed + the `geo/dewatering` map layer — the DOCUMENTED peer
#   of `drawdown`. Where `drawdown` screens a single HYPOTHETICAL cooling-makeup well, `dewatering`
#   models the real, documented wellfield the developer installed to lower the water table for site
#   grading (`watermark.hydrology.dewatering.DewateringImpact`): 44 [verified] ODNR well-log/sealing
#   records as a superposition of Cooper-Jacob cones, evaluated at each nearby domestic census well.
#   Carries the per-well cones (transmissivity-bracketed T + radius of influence), the domestic
#   census wells inside the composite cone with their [inference] superimposed drawdown, the field
#   capacity / operating window / `as_of` snapshot date, and caveats. The wells/rates/dates are
#   [verified]; every drawdown is [inference], bracketed. The `geo/dewatering` layer projects the
#   same wellfield onto the deck.gl map (well points sized by radius of influence + the impacted
#   domestic wells), reusing the shared `geo.schema.json`. Site-gated by construction (only a site
#   with a committed `SiteProfile.dewatering_wellfield_relpath` produces them; both self-skip
#   elsewhere), and the object feed is exported as its own already-provenanced model like `grid` /
#   `drawdown`, so no new model is defined here. One object feed + one geo layer → MINOR,
#   back-compatible (a pre-1.38 bundle simply has no wellfield to render).
# 1.39.0: the `dewatering` feed gains two optional fields answering "where did the pumped water go?"
#   — `discharge_screen` and `reservoir_recharge` (`watermark.hydrology.dewatering_discharge`). The
#   discharge screen compares the USGS reach gain between the bracketing gages (Ottawa @ Lima 128 sq
#   mi → near Kalida 350 sq mi) over the documented pumping window vs. a prior-year baseline,
#   restricted to baseflow days, against the expected ~7.6 cfs discharge — its honest headline a
#   NEGATIVE result (`outcome: not_separable`): the signal is swamped by the 222 sq mi of incremental
#   drainage, and the upstream low-flow floor is unchanged, so the surface record can neither confirm
#   nor exclude the discharge (the NPDES authorization is the `[open]` owed record). The reservoir
#   read characterizes the Auglaize supply gage's recharge conditions over the same window. Gage
#   discharge is `[verified]` USGS daily values; every attribution is `[inference]`. Both are read
#   from the committed `dewatering-discharge.yaml` report (regenerated by `watermark
#   dewatering-discharge --write`), so the export stays offline/deterministic. Two additive optional
#   fields on an existing model → MINOR, back-compatible (a pre-1.39 bundle carries a cone with no
#   discharge screen; a reader that doesn't know the fields is unaffected).
# 1.40.0: the `dewatering` feed's impacted wells become vulnerability-aware + directional (the "why
#   does a shallow dry well slip past us?" thread). Each `ImpactedWell` gains `available_column_ft`
#   (the well's own buffer before going dry = total depth - static level), `column_consumed_frac`,
#   and `goes_dry` — because a very shallow well is dewatered by a decline a deep one shrugs off, so
#   the flat >1 ft threshold under- and over-states real risk; the screen now also admits a well the
#   drawdown would push past its OWN column even below 1 ft. And `DewateringImpact` gains a
#   `hydraulic_gradient` (regional water-table gradient fit from census head `dem_elev - static`) +
#   a per-well `gradient_position` (up/down/cross-gradient) — the groundwater analog of the discharge
#   screen's upstream/downstream, since a radial cone is direction-blind but a down-gradient well sees
#   the field ~upstream of it. All `[inference]`. Additive optional fields on an existing model →
#   MINOR, back-compatible (a pre-1.40 reader is unaffected).
# 1.41.0: adds the `thermal` object feed (#1719, epic #1715 Phase 4) — the receiving-water
#   temperature-rise / CWA §316(a) screen (`watermark.hydrology.thermal.ThermalDischargeInventory`),
#   the **third cooling axis**. The platform already published cooling *volume*
#   (`hydrology-scenarios`) and discharge *chemistry* (the toxics screen); the discharge's *heat*
#   reached only a committed reference file. Each row is one facility's heat load read against the
#   reach's Ohio numeric temperature criterion (OAC 3745-1-35 Table 35-11, by geographic zone) at
#   the cited design low flows: the fully-mixed ΔT and mixed temperature, the reach's thermal
#   assimilative capacity, the Great Lakes RIS tolerances the mixed temperature crosses, and the
#   OAC 3745-1-06 (O)(5) closed-cycle-blowdown exemption. Rows carry `kind` — a `data_center` row's
#   heat load is MODELLED from the disclosed IT load (`[inference]`, with its three heat-partition
#   `scenarios` and the derived-vs-observed `calibration`), a `permitted_discharger` row's is the
#   permittee's own ECHO-DMR reported effluent temperature x flow (`[verified]`, with the `dmr`
#   block naming the permit's numeric limit or its absence). Never conflate them: read `kind`
#   before quoting a number. Site-gated by the artifact's own `meta.site`, so a peer cannot inherit
#   the reference site's corridor; exported as its own already-provenanced model like `grid` /
#   `drawdown` / `dewatering`, so no new model is defined here. One new feed → MINOR,
#   back-compatible (a pre-1.41 bundle simply has no thermal screen to render).
# 1.42.0: the federal-enclave seam (#1664, epic #1659 ME-E) — two new feeds and one additive
#   field. `enclave` (object) publishes a federal installation's OWN land / water / wastewater /
#   power / toxics: the DoD MIRTA boundary measured against the acreage its grounding record
#   states, its EPA SDWIS community water systems, its EPA ECHO NPDES discharges, an `[open]`
#   electrical load, and — the point of the cluster — its own EPA RSEI/TRI row together with the
#   plain statement of why the site's county backdrop cannot contain it (a straddling enclave
#   reports TRI from the county the profile did NOT pick as its economic unit) and why even that
#   row cannot carry the CERCLA mass. `geo/enclave` publishes the boundary as a map layer and is
#   the second geometry signal the `places` domain activates on, so a site that will never have a
#   county CAMA parcel is no longer structurally locked out of the domain. `FacilityItem` gains
#   `kind` (`data_center` | `federal_installation`, defaulting to the former, so every existing
#   row is unchanged) — a consumer must branch on it rather than read a `federal_installation`'s
#   absent IT load as an undisclosed campus MW. Two new feeds + an optional field → MINOR,
#   back-compatible (a pre-1.42 bundle simply has no enclave to render).
# 1.43.0: the economic argument as disciplined scenario bands (#1665, epic #1659 ME-F) — one
#   new feed. `economics-scenarios` (object) publishes what lived only in prose and in a
#   hardcoded frontend array: the discrete what-if `profiles` (building share x jobs, each
#   priced for forgone property tax / un-abated tax kept / sales-tax exemption / net subsidy /
#   per-job), the ledger `lines` as bands over those corners, the `load_per_job` ratio (the
#   §3 "subsidizes load, not employment" magnitude), the `withheld` inputs that keep the bands
#   wide with the record that would collapse each, the modeling `constants` as cited
#   `ProvenancedValue`s, and the cited industry `axes` (the GovCloud authorized-region premium,
#   the DCTE / AI-rack refresh curve, jobs-per-MW, the subsidy-per-job benchmark) each carrying
#   every published source pooled into it. The DISCIPLINE is in the type system, not the prose:
#   a band refuses `low == high`, and every axis / line / withheld input refuses the `verified`
#   tag and any confidence above `low` — a scenario structurally cannot serialize as an
#   assertion, and the GovCloud profile is a labeled counterfactual, explicitly not a defense
#   finding. INSTRUMENT-gated on `SiteProfile.abatement_parameters_relpath`, so a peer with no
#   abatement agreement on the record simply has no feed and its report locks rather than being
#   priced off another county's mills. One new feed → MINOR, back-compatible (a pre-1.43 bundle
#   simply has no scenario bands to render).
# 1.44.0: the impact study as a typed bundle artifact (#1804, epic #1803 P1) — one new feed.
#   `impact-study` (collection) ships the missing-impact-study's data spine: one row per study
#   chapter, keyed `(chapter, facility_key)`, each carrying the chapter's verdict
#   (`data | partial | gap | na` — row counts + content probes, never presence alone), its
#   headline `stats` (each wearing a `verified | inference | open` evidence tag), its gap
#   findings (the fixed three-line grammar: the requirement, the absence, the ask), the
#   MUST-render caveats, and the strictly-curated `lead_ids` joins onto the site's own leads
#   board. A pure post-pass PROJECTION over the feeds already assembled (`watermark.site.
#   impact_study`, the `open-questions` pattern): it mints no claims and reads no corpus —
#   the same sources the frontend's TS composers read, which it replaces row-for-row (the
#   frontend prefers a shipped row wholesale; a parity suite over every committed bundle
#   pins the two derivations equal, so the cutover cannot silently change a published
#   verdict). Emitted for every site — a facility-less site's project-dependent chapters
#   read `na` (watch state), never `gap`. One new feed → MINOR, back-compatible (a pre-1.44
#   bundle simply composes chapter models at the frontend build instead).
# 1.45.0: the cooling-cycling reconciliation reaches the bundle (#1805, epic #1803 P2) — one
#   new feed. `cooling-reconciliation` (object) ships THE SITE'S OWN candidate row(s) of the
#   committed claim-vs-record water account (`data/reference/oepa/cooling-reconciliation.yaml`,
#   epic #1676: the A3 harness, the A4 secondary corroborators, the B1-B3 provenance slots) —
#   claim (archetype + source + citation), the predicted account at screening grade, the
#   documented / reserved / disclosed slots kept structurally distinct, outcome
#   (`discrepancy | corroborated | reservation_conflict | gap`) + tag + finding, the
#   records-sought lead, and the corroborator stances — validated back through the producer's
#   own `ReconciliationRecord` model and shipped verbatim, so the feed is byte-consistent with
#   the reference artifact by construction. The harness's discipline rules ride the feed as
#   MUST-render `caveats` (a ceiling is not an instrument; a self-report never upgrades the
#   source; corroborators never change the outcome; a back-solved CoC is a bracket). Site-gated
#   on the rows' own `site` key and self-skipped when the site has no row (#1364), and the
#   Intel positive-control row (`is_control`) is excluded explicitly — a calibration vector
#   never ships as site data, even on a `new-albany` bundle. One new feed → MINOR,
#   back-compatible (a pre-1.45 bundle simply renders the water chapter without the
#   reconciliation block).
# 1.45.1: `FacilityItem` gains the disclosed backup-generation columns (#1771) —
#   `genset_count` / `genset_mw` / `genset_rating_basis` and the CITED total
#   (`genset_total_mw` + `genset_total_approximate` + `genset_total_citation`). They are
#   disclosed campus data that belonged in the facility inventory regardless; the immediate
#   consumer is `gridLoad.ts`, which carried Lima's 313 MW / 114 gensets / 2,750 ekW as TS
#   literals duplicating `SiteFacility.genset_*` with nothing pinning the copies together. The
#   total ships as the record's own `~313 MW` rather than the components' 313.5 product, and
#   the rating basis (`draft_only` for Lima's CBI-redacted rating, `derived` for Fort Wayne's
#   heat-input back-derivation) is what lets a consumer grade the figure without parsing permit
#   prose. Additive + optional → PATCH; a pre-1.45.1 bundle just carries no genset columns.
# 1.46.0: the `records` feed's closed RecordGroup enum gains the two genres Urbana's corpus
#   carries (#1724): `litigation` (a `case:` block — a filed court instrument's structured read:
#   caption, court, docket, the parties, counts and relief pleaded) and `land-assembly` (a
#   `conveyances:` list — a recorded transfer chain, one entry per deed, sourced to a county
#   CAMA layer). Both are whole-document payloads, and `land-assembly` is kept distinct from
#   `deeds` on purpose: that group is instrument-level, a per-deed read of a recorder PDF, while
#   a register is a compiled chain. Until now neither genre had a bucket, so a site whose worked
#   corpus was a complaint plus a land register published an EMPTY records feed and read
#   `record: seeded` over real extractions. Enum growth is additive for feed READERS (a pre-1.46
#   records.json stays valid) but a pre-1.46 records.schema.json rejects the new group values —
#   MINOR, back-compatible for data, schema refresh required.
# 1.47.0: the `records` feed's closed RecordGroup enum gains `labor` — a statutorily required
#   notice of a plant closing or mass layoff, filed with a state workforce agency (Ohio's WARN
#   Act / the federal Worker Adjustment and Retraining Notification Act of 1988). Findlay's
#   corpus carries two (#1460: Goodyear's Tall Timbers Mold closure, Michigan Sugar's warehouse),
#   and no existing group fits one: it is not a permit, not an enforcement order, not an award,
#   not a deed, and not a pleading. Filing it under the nearest bucket would present a workforce
#   instrument as an environmental one, which is the misfiling this enum exists to prevent. Its
#   payload key is `layoff_notice:` and NOT the already-taken `notice:`, which belongs to the
#   R.C. 1311.04 Notice of Commencement extractions in `recorder/` and `legal/` — those are
#   deliberately left unclaimed here so this bump can't silently reclassify them. Enum growth is
#   additive for feed READERS (a pre-1.47 records.json stays valid) but a pre-1.47
#   records.schema.json rejects the new group value — MINOR, back-compatible for data, schema
#   refresh required.
# 1.48.0: the shared `Citation` gains `pages` — the whole 1-based span a claim was read from —
#   and the `records` builder finally populates the `page` that has been null on every record
#   the bundle has ever shipped (#1584). It had the page all along: `DocExtraction.pages_read`
#   carries the 0-based indices, and the builder was formatting them into the prose `note` as
#   `"pages [16, 17]"` — off by one against every other page cite in the bundle, unparseable,
#   and invisible to the field a consumer actually reads. `page` is now the first page and
#   `pages` the span, both 1-based; `pages` is null for a single-page read and stays a LIST
#   because a read is often non-contiguous (one Lima permit record cites pages 1-4, 37, 40,
#   84-85, 93). The immediate consumer is the public MCP server, which now returns a structured
#   `citation` object on every result instead of burying provenance in prose. `Citation` is
#   `extra="forbid"`, so this refreshes every schema that embeds it (records, timeline,
#   meetings, places, people, catalog, exhibits, …) — MINOR, back-compatible for data, schema
#   refresh required.
# 1.49.0: the `greenops` feed reports carbon, counts inference, and says which of its numbers
#   are real (#1643, epic #1637 GP-F). Four additive shapes on `GreenopsReport`:
#   * `carbon` (`CarbonAccount`) — a first-class CO2e figure plus a fifth `headline` entry.
#     eGRID's whole purpose is this number and the page reported every dimension except it;
#     the factor was used only to build a prose sentence. Dual-reported per the GHG Protocol:
#     our derived **location-based** total (electricity x the subregion's output rate, each
#     fleet priced at its OWN subregion) alongside AWS's own location-based *and* market-based
#     estimates, which were read from the export and never surfaced. A market-based figure
#     prices contracted procurement, not the physical grid — published beside, never instead.
#   * `energy` (`EnergyBreakdown`) — electricity split infrastructure vs **model inference**.
#     Inference was scoped out entirely: tokens converted only to a display call count, no
#     Wh/token coefficient anywhere, so the electricity/carbon/water headlines structurally
#     could not represent a Claude-driven platform. It is now priced per 1,000 OUTPUT tokens
#     by model class against a new committed factor table (decode dominates; applying an
#     output-basis coefficient to an input+output total would overstate a cache-heavy agentic
#     workload several-fold) and folded into the same chain everything downstream reads.
#   * `basis` (`illustrative | measured`), on the report and on each source export — stamped
#     from the connector's fetch path, never by hand. The committed exports are fixture-derived
#     samples and now say so, in the feed and on the page, instead of round placeholder
#     magnitudes reading as a measured footprint.
#   * `low`/`high` on the derived figures. Every coefficient (W/vCPU, PUE, the WUE rows, the
#     new per-token ones) carries a dated citation and a band, propagated through the chain —
#     the published spread runs to an order of magnitude and was previously invisible.
#   `WueBenchmark.basis` also gains a third value, `upstream`: the generation increment is a
#   term you ADD to a site WUE, not a WUE of its own, and typing it as `source` is what let the
#   water headline sum two bases the model's own docstring forbade summing. Water is now
#   tenant-attributed (we operate no data center — it is the provider's cooling, apportioned by
#   billed IT-kWh, with PUE divided back out of a per-IT-kWh benchmark). All four report fields
#   are optional/defaulted, so a pre-1.49 greenops.json stays valid; a pre-1.49
#   greenops.schema.json rejects the new keys — MINOR, back-compatible for data, schema refresh
#   required.
# 1.50.0: the `cooling-reconciliation` feed learns that an instrument can be BLIND, and that a
#   prediction can be refused (#1686, epic #1676 B6 — the New Albany / Intel positive control).
#   The harness's two record sources are jurisdictional, not universal: the withdrawal registry
#   meters withdrawals from waters of the state, and the NPDES record covers discharges to them.
#   A campus that BUYS its water from a municipal system and sends its wastewater to a POTW
#   sanitary sewer is outside both — so both return ~0 for it by construction, and the
#   classifier was reading that ~0 as "documented ≈ 0 → corroborated dry". Four additive shapes
#   on `CoolingWaterAccount` + one new outcome:
#   * `route` (`CoolingWaterRoute`) — the cited supply/discharge determination that says whether
#     the instruments reach this facility at all. Set only where the record establishes it.
#   * a fifth `ReconcileOutcome`, **`route_blind`** — the negative read is invalidated (a ~0 from
#     a blind instrument never corroborates a claim) while a POSITIVE signal still adjudicates,
#     so `discrepancy` / `reservation_conflict` / a genuinely-corroborated wet claim are
#     unchanged. The pin is kept and the records request is re-aimed at the City-held meter.
#   * `nonprocess_makeup` — a documented, metered withdrawal that IS on record but is NOT the
#     cooling account (Intel's construction-phase groundwater: 0.0435 MGD, ~89% returned,
#     peaking in May while July-August are the year's lowest). A fifth register, never folded
#     into `documented_*`.
#   * `prediction_refused`, and `it_load` / `predicted_makeup` / `predicted_consumptive` /
#     `predicted_blowdown` become **nullable**. Every archetype in `cooling_models` is
#     IT-load-parameterized, so a facility with no IT load — a semiconductor fab, cooled by
#     process heat rather than servers — has no derivable account, and emitting one would
#     fabricate. The four move together with the reason; a renderer shows the refusal and never
#     substitutes a zero.
#   The artifact's meta also gains a `reference_band` (per-IT-MW evaporative makeup / consumptive
#   / blowdown / CoC), archetype-derived and explicitly NOT read off the fab that was supposed to
#   ground it. Existing rows are unchanged and stay valid; a pre-1.50 schema rejects the new keys
#   and a pre-1.50 CONSUMER must handle the nullable predicted side — MINOR, back-compatible for
#   data, schema refresh required.
# 1.51.0: the `cooling-reconciliation` feed learns that a blind instrument still reaches the
#   SUPPLIER (#1684, epic #1676 B4 — Urbana, the origin of the closed-loop framing). One additive
#   shape on `CoolingWaterAccount`:
#   * `supplier_withdrawal` — the reported withdrawal of the municipal SYSTEM that supplies a
#     `route_blind` facility. The registry meters the city, not its customers, so a municipally
#     supplied campus is absent from it while its supplier is fully in it. A sixth register,
#     alongside `documented_*` (metered, this facility), `reserved_*` (a negotiated ceiling),
#     `disclosed_*` (a self-report), and `nonprocess_makeup` (metered, this facility, not the
#     cooling account): it is the SUPPLIER's account, aggregating every customer on the system,
#     so it can never corroborate or contradict one facility's cooling claim. It is carried
#     because it is the DENOMINATOR — Urbana's campus discloses no water figure at all (only the
#     comparison "water use comparable to a standard office building", which is why nothing lands
#     on `disclosed_makeup`), while the City of Urbana reported 1.76 MGD in 2024 and an
#     evaporative read of the same campus at its screening IT load would draw 0.49-1.64 MGD.
#     Valid only alongside a cited municipal supply `route` (a model validator enforces it).
#   Existing rows are unchanged and stay valid; a pre-1.51 schema rejects the new key — MINOR,
#   back-compatible for data, schema refresh required.
# 1.52.0: a hypothesis states its QUESTION (#1917, epic #1911 phase 5). One additive field on
#   `watermark.hypotheses.Hypothesis`, carried straight into the `hypotheses` feed:
#   * `question` — the question the hypothesis exists to answer, in the interrogative. `claim`
#     survives unchanged as the CANDIDATE ANSWER under test and `predicted_evidence` as its
#     answer key; before this the registry held an answer key with no stated question, and every
#     surface presented three assertions where the honest object is three open questions.
#     Required (a hypothesis cannot be constructed without one) and lint-enforced non-empty and
#     interrogative by `watermark hypotheses check`, so a claim cannot creep back into the slot.
#   Existing rows gain a key; a pre-1.52 schema rejects it — MINOR, back-compatible for data,
#   schema refresh required.
# 1.53.0: the `records` feed's closed RecordGroup enum gains `local-legislation` — an act of a
#   LOCAL legislative body, journalled in its own minutes (#1438, epic #1433). Bowling Green's
#   record is the first in the fleet that arrives almost entirely in this form, because the
#   instruments that made that campus are municipal-scale: Wood County Commissioners' Resolution
#   23-01249 authorizing a 75% / 15-year Community Reinvestment Area exemption; the Middleton
#   Township trustees' R.C. 519.12 roll calls rezoning the land, two of them in the SELLERS' names
#   before the buyer's name appears anywhere in that township's record; the Wood County Planning
#   Commission's recommendations one step upstream of each. No existing group fits: `plans` is a
#   plan document, `finance` (`award:`) is a grant or contract award, `deeds` and `land-assembly`
#   are conveyances, and filing a zoning roll call under the nearest of those would present a
#   land-use act as something it is not — the misfiling this enum exists to prevent. The
#   discriminator is deliberately the ACT and not its subject: a rezoning and a tax abatement are
#   the same kind of instrument voted by different boards, so the subject rides in the payload's
#   own `subject_matter` rather than fragmenting the genre. Its payload key is `resolution:`,
#   which nothing in the corpus previously used. Enum growth is additive for feed READERS (a
#   pre-1.53 records.json stays valid) but a pre-1.53 records.schema.json rejects the new group
#   value — MINOR, back-compatible for data, schema refresh required.
# 1.54.0: a `passages` row says which read produced its text (#1966). One additive field on
#   `PassageItem`:
#   * `method` (`PassageMethod`, `pdf_text` | `ocr` | `pdf_text_damaged`, default `pdf_text`) — the
#     embedded text layer, OCR of the rendered page, or a text layer that was broken and could not
#     be re-read. It exists because the text layer is not always merely noisy: two OEPA permits
#     embed subset fonts whose `ToUnicode` CMap maps character codes to raw GLYPH INDICES, and
#     pypdf decodes those runs faithfully into nonsense — `July 1, 2026`, the start date of
#     van-wert's final effluent limitations, extracted as `-XO\` followed by C0 control bytes,
#     every code shifted down by 0x1D. Those control bytes are only the detectable half: codes
#     landing on a printable character shift silently onto other printable characters, so such a
#     page is re-read WHOLE by OCR rather than patched. 50 rows across two documents change read
#     (49 to `ocr`; wilmington's `1MP00060.pdf` p. 127 renders blank, so it degrades to
#     `pdf_text_damaged`); `method` is what lets a consumer see that they did. `text` also gains an
#     invariant that holds for every row and every method: no C0 control byte ever ships.
#   Existing rows gain a key (defaulted, so a pre-1.54 artifact still loads); a pre-1.54
#   passages.schema.json rejects it — MINOR, back-compatible for data, schema refresh required.
# 1.55.0: the study grows the two chapters that read the RECORD (#1969, epic #1968). `impact-study`
#   goes 13 rows to 15 per site — `assembly` (Part I, after `project`) and `governance` (Part III,
#   after `fiscal`). No model changes: same `StudyChapterModel`, two more rows, so a pre-1.55
#   impact-study.schema.json still validates every row.
#   They exist because none of the thirteen keyed on the extracted corpus. `data` came from
#   `method`/`labor`/`missing` (methodology, QCEW baseline, absence register) and `partial` from the
#   facility profile + grid backdrop, so **van-wert (case tier, 6 records) and springfield (backdrop
#   tier, 0 records) shipped identical verdict vectors** — 3 data / 4 partial / 6 gap. A study that
#   cannot tell a worked record from a floor-only pull cannot carry a readiness signal, which is
#   what #1971 needs it to do.
#   Both screen the site's OWN records feed by group — `assembly` on `land-assembly`/`deeds`,
#   `governance` on `local-legislation`/`litigation` (plus `meetings` as an optional status
#   signal) — and NEITHER is `project_dependent`: speculative assembly precedes the announcement
#   (the Lima story), and Mansfield carries a governance record with no facility at all, so a
#   project gate would read the corpus's first documented REFUSAL as "nothing to say here".
#   MINOR, back-compatible: additive rows, no schema refresh.
# 2.0.0: the readiness block's fifth domain is renamed `story` -> `inquiry` and its predicate is
#   replaced (#1971, epic #1968). **MAJOR — this is a breaking rename of a manifest field**, not an
#   additive change: `manifest.readiness.domains.story` is GONE, and a reader keyed on it now hits a
#   missing key rather than a stale value. That is deliberate. A compatibility alias would preserve
#   exactly the thing the epic exists to remove — a domain whose signal is authored prose — under a
#   name that no longer describes it.
#   The old predicate was `slug in STORY_SLUGS and leads > 0`: a hand-maintained Python mirror of a
#   TypeScript overlay of MDX directories, and the ONLY domain whose signal was "did a human write
#   prose." It also gated the tier, so it was the terminal blocker on every site — van-wert read
#   `absent` while carrying three merged investigations, and findlay read `live` for a walk that was
#   `comingSoon` and could not be opened. #1457 proposed flipping fort-wayne to `reference` by
#   committing a leads YAML.
#   `inquiry` reads the site's own `impact-study` verdicts — whether the study ANSWERS — under two
#   conditions: a substantive count (>= 8 of 15 chapters at `data`/`partial`) AND at least one of
#   the two corpus-keyed chapters (`assembly`/`governance`, 1.55.0) substantive. The second is what
#   makes it a record signal: nine of the fifteen chapters derive from connector pulls, the facility
#   profile and the grid backdrop, so a count alone lets a site with zero records out-score a worked
#   corpus.
#   `STORY_SLUGS` is deleted and the `leads` feed is no longer ANDed into any domain — it keeps its
#   own frontend facet signal.
#   The TIER drops to the four record-bearing domains (`backdrop`/`facility`/`places`/`record`);
#   `inquiry` is reported and never gates. On the committed cohort that PROMOTES two sites —
#   fort-wayne and wpafb, both already carrying all four live — and demotes none.
# 2.1.0: the `records` feed's closed RecordGroup enum gains EIGHT genres, closing the gap between
#   the record a site holds and the record a site shows (#1993). `watermark.site.records._classify`
#   recognized 137 of the 263 committed extractions and missed 126; a triage of all 126 against the
#   taxonomy's own rules publishes 32 and excludes 97 (meetings-pipeline machinery, analysis
#   digests, standing watches, derived footprints, custody manifests, documented absences — each
#   verified against the code that consumes it), with the remainder spun out. The eight:
#   * `siting-cases` — a filing in a state utility-siting proceeding for ONE delivery point: an
#     OPSB certificate application or Letter of Notification, a construction notice, a Staff Report
#     of Investigation, or the PJM M-3 need that motivates them. Deliberately OUTSIDE the
#     `permits-*` family and neutral about outcome: an LON under O.A.C. 4906-6-07 is an APPLICATION
#     with a live intervention docket, and a "Permits —" heading would tell a reader a 29-mile
#     345 kV line is permitted when the case is pending.
#   * `tariffs` — a filed retail electric tariff sheet read verbatim at sheet-and-page level (a
#     Schedule DCT, a Rate GT territory definition). It is neither an authorization nor an award:
#     it is the price and the conditions a utility has on file for a class of load. Also a
#     commission's order approving one customer's contract terms under the rate statutes (#1451),
#     or setting a utility's general rates, water included (#1454).
#   * `agreements` — an executed instrument between a public body and a private party: a mutual
#     NDA, a roadwork development agreement, an intergovernmental wastewater treatment agreement, a
#     statutory Community Reinvestment Area agreement. `finance` (`award:`) is a grant or contract
#     AWARD, and filing a 75%/15-year R.C. 3735.65 exemption there would present an exemption as a
#     grant — the misfiling #1724 refused; `local-legislation` is the ACT that authorized the
#     contract, not the contract.
#   * `incentive-package` — a per-site REGISTER of the incentive and development instruments for
#     one campus: the executed agreements plus the legislative chain that authorized them. Distinct
#     from `agreements` for the same reason `land-assembly` is distinct from `deeds` — a record is
#     one per FILE, and a register cannot honestly be presented as a single executed instrument.
#   * `state-legislation` — a General Assembly bill read section by section against its own printed
#     text. NOT `local-legislation`, whose whole discriminator is that a LOCAL body voted it and
#     journalled it in its own minutes; a statewide bill is a different level of government and, as
#     introduced, is not law at all.
#   * `wetland-determinations` — a USACE Wetland Determination Data Form: a dated field delineation
#     at one sampling point. NOT `permits-epa`, which is an agency ACTION: the form is filled by the
#     APPLICANT'S consultant, and this corpus's own copy records a USACE field scientist disagreeing
#     with its negative finding. The corpus loader keeps `wetlands` separate from `actions` for the
#     same reason.
#   * `statutory-notices` — a notice a party must SERVE or RECORD under a named R.C. section as a
#     precondition to a private act: an R.C. 1311.04 Notice of Commencement, an R.C. 3735.671 /
#     5709.83 notice served on a school district before a tax exemption.
#   * `agency-policy` — an adopted, signed public-records availability and retention policy of a
#     public body, produced in a records request. Dated, adopted and signed, so an instrument — but
#     `plans` is a plan document, `local-legislation` is an act journalled in minutes, and the
#     `permits-*` family is authorizations.
#   Enum growth is additive for feed READERS (a pre-2.1 records.json stays valid) but a pre-2.1
#   records.schema.json rejects the new group values, and `RecordGroup` is ENFORCED — `watermark
#   export` raises for an affected site until the enum lands, so enum, frontend labels, schema
#   regeneration and the committed bundles are one atomic change. MINOR, back-compatible for data,
#   schema refresh required.
# 2.2.0: a `slug-scoped` dataset's `observed` block is THIS SITE's, not the network's aggregate
#   (#2066), and the reference build alone gains `observed_network` — the dataset's membership
#   across the network. MINOR, back-compatible for readers, schema refresh required.
#   `data/catalog/_observed.yaml` keyed observations by dataset id alone, with no site dimension,
#   even for datasets it marked `site_scope: slug-scoped` — which resolve a `{site}`-templated
#   relpath and therefore have a DIFFERENT FILE PER SITE. One aggregate record was rendered into
#   every site's `catalog.json`, where it reads as a fact about that site. For
#   `parcel-assemblage` that record was `file_count: 11 / size_bytes: 531148` — the sum across all
#   eleven sites' files, not any one of them: mansfield's own file is 29,769 bytes, and lima,
#   new-albany and piketon have NO SUCH FILE and still published `exists: true` over half a
#   megabyte of their siblings' bytes. Two sites could also disagree about the same dataset purely
#   by export recency, since the aggregate moves whenever ANY site's copy does.
#   That last property is why the drift check was unusable: `export --check --all` reported
#   "26 of 26 committed bundle(s) drifted" **on a clean tree**, every one of them on
#   `catalog — fields: observed`, so a real regression was indistinguishable from the baseline.
#   `observed` is now the site's own record, and a site with no file of its own resolves to
#   `exists: false` rather than inheriting a sibling's checksum.
#   The aggregate was worth keeping SOMEWHERE — `/about/catalog` is network-global — but not as
#   sha/size/count, which move on every re-pull of any site and would have kept the reference
#   bundle churning. `observed_network` is the membership figure instead (`sites_present` of
#   `sites_total`), which moves only when the SET of sites holding a dataset changes.
# 2.3.0: the `records` feed's closed RecordGroup enum gains `inspections` — a `inspection:` payload
#   block, the agency inspection / compliance-review genre added in #2077 for the 30 Ohio EPA
#   inspection letters on the Lima WWTP. It is deliberately NOT `enforcement`: an inspection
#   IMPOSES NOTHING, and these letters say so in their own words — "The recommendation(s) set out
#   below are not Orders. The recommendations are offered by Ohio EPA in an effort to provide
#   compliance assistance to your facility." Filing them under `enforcement` would publish
#   compliance assistance as an enforceable term, which is the same misfiling the `layoff_notice`
#   and `statutory_notice` keys were named to avoid. The group carries the agency's own
#   `Sig. Non-Compliance` determination per visit, which is what makes a decade of inspections
#   readable as a series rather than a pile. Enum growth is additive for feed READERS (a pre-2.3
#   records.json stays valid) but a pre-2.3 records.schema.json rejects the new value — MINOR,
#   back-compatible for data, schema refresh required.
# 2.4.0: the `records` feed's closed RecordGroup enum gains `compliance-reports` — a
#   `progress_report:` payload block, the periodic self-report genre added in #2079 for the nine
#   paragraph-33 semiannual reports the Lima consent decree requires "until termination". It is
#   neither `enforcement` nor `inspections`, and both exclusions are the point: a progress report
#   reports AGAINST obligations rather than imposing them (reading nine of them as `order` would
#   publish nine near-duplicates of the decree they answer), and it is the RESPONDENT reporting on
#   itself rather than the agency visiting the plant, which is what an `inspections` row means. The
#   group carries the clause-(f) discharge inventory — a self-reported CSO/SSO/bypass series with
#   frequency, duration and volume that no other feed in this corpus holds; the DMR feed is
#   permit-limit monitoring, not overflow events. Enum growth is additive for feed READERS (a
#   pre-2.4 records.json stays valid) but a pre-2.4 records.schema.json rejects the new value —
#   MINOR, back-compatible for data, schema refresh required.
# 2.5.0: the `records` feed's closed RecordGroup enum gains `permits-pretreatment` — the two
#   municipal-pretreatment payload blocks added in #2172 for Lima's 2026-09-22 WWTP production:
#   `industrial_permit:` (a City-issued industrial discharge permit) and `pretreatment_report:`
#   (the POTW's annual program report to Ohio EPA). Deliberately NOT `permits-npdes`, which
#   renders as "Permits — NPDES": an NPDES permit is a STATE authorization to discharge to a water
#   of the state, and an IDP authorizes nothing of the kind — it governs what a plant may put into
#   a public sewer, under a city ordinance and a 40 CFR categorical standard, and reaches a stream
#   only through the POTW's own permit. Publishing one under the NPDES heading would tell the
#   reader the state licensed a discharge it never saw. The annual report shares the group rather
#   than borrowing `compliance-reports`, which is a report filed UNDER an enforcement instrument
#   (Lima's paragraph-33 series): this is an ordinary permit-required program report, and filing it
#   beside consent-decree deliverables would imply the pretreatment program is itself under
#   enforcement. What the group carries that nothing else in this corpus does is the two counts
#   that must be read together — significant industrial users and effective control documents —
#   plus the appendix limits tables the permits themselves set. Enum growth is additive for feed
#   READERS (a pre-2.5 records.json stays valid) but a pre-2.5 records.schema.json rejects the new
#   value — MINOR, back-compatible for data, schema refresh required.
# 2.6.0: the `air-scenarios` feed's synthetic-minor cap check is corrected (#2096/#2097/#2098/
#   #2110). `PollutantTonnage` gains `annual_tpy` (testing baseline + dispatch, the figure the
#   rolling-12-month cap is actually measured against) and `cap_status` (`within | exceeded |
#   unknown | uncapped`); `AirScenarioResult` gains `role`, `modeled_units`, `auxiliary_units` and
#   `caps_known`, and `any_cap_exceeded` widens to `bool | null`: a fleet with no wired permit has
#   no cap to compare against, and the old `false` there published "compliant" for a question
#   nobody had asked. Additive for feed READERS (a pre-2.6 air-scenarios.json stays valid) but a
#   pre-2.6 air-scenarios.schema.json rejects the null — MINOR, schema refresh required.
# 2.7.0: the `air-dispersion` screen models the permitted fleet, not one engine (#2099). The deck
#   carries one AERMOD POINT per unit (Lima: P001-P114 + the separately-rated P115), so
#   `DispersionResult` gains `modeled_sources`, `fleet_emission_g_s` and `layout` (a
#   `FleetLayout`, the assumed array); `source_emission_g_s` keeps its meaning, ONE unit's rate.
#   Both air-dispersion feeds' caveats now state the direction of each omission (no background
#   biases LOW) instead of reading as a conservatism disclaimer. Additive for feed READERS, but a
#   pre-2.7 air-dispersion.schema.json rejects the new keys — MINOR, schema refresh required.
# 2.8.0: the `air-dispersion` screen compares ambient air, at the statistic the standard names
#   (AQ-08/AQ-09). `DispersionResult` gains `ambient_boundary` (the facility-parcel fenceline the
#   screen respects, an `assumption`) and `no2_conversion` (ARM2 / full); each
#   `ConcentrationScreen` gains `statistic` + `rank` (e.g. the 8th-highest daily maximum 1-hr
#   NO2, not a first-high), where the peak fell, whether it sits on the grid edge, and the
#   in-property peak the boundary left out. `air-dispersion-field` nulls the in-property cells.
#   Additive for feed READERS; a pre-2.8 air-dispersion.schema.json rejects the new keys —
#   MINOR, schema refresh required.
# 2.9.0: runtime from the record (AQ-12/AQ-13). Each `air-scenarios` row gains `hour_checks` —
#   per-engine hours against the permit's own non-emergency cap and PTE basis, with what a
#   crossing does and does not establish — and the baseline's hours come from the permit, not a
#   generic federal allowance. The `air-dispersion` captured `event` gains
#   `authorization_windows` (every backup-generation window, as a set), `other_orders`, the
#   statutory window beside the order window, and `uncaptured_extensions`. Additive for feed
#   READERS; a pre-2.9 schema rejects the new keys — MINOR, schema refresh required.
# 2.10.0: the `economics-baseline` feed stops publishing disclosure-suppressed QCEW cells as
#   measured zeros (found in review of #2248). BLS withholds a cell that would identify an
#   employer (`disclosure_code = N`) and writes `0` into its employment, wage and LQ columns; the
#   connector read those by name and committed them as "0 jobs, LQ 0.0" with connector
#   provenance — Pike County's 2024 mix carried ten such sectors. Each `latest.sectors[]` and
#   `latest.government[]` row gains `suppressed: bool`, and `annual_avg_employment` widens to
#   nullable: a suppressed row carries establishments (still published) and NO employment / pay /
#   LQ, which the model enforces both ways. Additive for feed READERS of the new key, but a
#   pre-2.10 economics-baseline.schema.json rejects the null employment — MINOR, schema refresh
#   required.
# 2.11.0: a `timeline` row can locate the record it rests on. Every row's citation named only
#   the extraction YAML, with `page`/`pages` null, while reading `verified: true` (found in
#   review of #2293). For the wastewater-compliance genres (enforcement orders, agency
#   inspections, progress reports) the row gains `source_doc_rel` — the catalogued source
#   document, the `RecordItem.source_doc_rel` join — and its citation carries the 1-based
#   `page`/`pages` the extraction's envelope declares. A pageless source (a native Word letter,
#   `pages_read: []`) and every other category keep null locators: none is invented. Additive
#   for feed READERS; a pre-2.11 timeline.schema.json rejects the new key — MINOR, schema
#   refresh required.
# 2.12.0: `FacilityItem.genset_rating_basis` gains a fourth grade, `draft_pending` — a
#   per-engine rating stated on a DRAFT air permit whose final has not issued (Sidney's draft
#   PTI P0141118). It is not `draft_only`: that grade means the issued permit REDACTS the rating
#   (Lima), and every consumer renders it as a withheld record — a claim that is false where
#   there is no issued permit yet. Additive for feed READERS that treat the grade as an open
#   string; a pre-2.12 facility.schema.json rejects the new enum member — MINOR, schema refresh
#   required.
# 2.13.0: adds the `water-budget` object feed (#1363) — the reservoir-drawdown budget
#   (`watermark.hydrology.models.SupplyBudgetProfile`). The volume axis has so far reached the
#   site only as `hydrology-scenarios`' "N x the Ottawa 7Q10" figure, which is the worst-case
#   bound: the supply is off-stream upground storage, so the governing frame is the draw on
#   that storage. The feed carries the supply system (`[reference]` — reservoirs, capacities,
#   source rivers, plant capacity), the storage split by source river, the `WaterBudget`
#   (`[inference]` — campus makeup and its share of gross demand, consumptive vs returned,
#   drought-reserve days baseline -> buildout, the annual refill burden) and, when its storage
#   total agrees with the supply system's, the sequent-peak `RefillAdequacy`. Gated on the
#   supply file's own `meta.site`, and withheld for a site whose cooling basis is bracketed —
#   so a peer never inherits another city's reservoirs. MINOR — one additive feed, fully
#   back-compatible (a pre-2.13 bundle simply has no budget to render).
# 2.14.0: the `grid` feed's `ServingUtility` gains `county_benchmark` — true when the EIA-861
#   utility is the county's BENCHMARK, not the disclosed campus's own retail utility
#   (`SiteProfile.serving_utility_is_county_benchmark`). Springfield is the first: DP&L #4922 is
#   the Clark County benchmark while the 5C CMH01 campus connects through ATSI's Benjamin
#   Substation tap (retail utility Ohio Edison, [inference]). Readers label the utility and the
#   campus `share_of_utility_pct` as a share of the benchmark instead of the campus's supplier.
#   Omitted from the dump when false, so no other site's feed bytes change. Additive for feed
#   READERS; a pre-2.14 grid.schema.json (additionalProperties: false) rejects the key — MINOR,
#   schema refresh required.
# 2.15.0: an `impact-study` row gains `modules` — the LOCAL assessments attached to its chapter
#   (`watermark.site.study_modules`). A local assessment is a class of screen that only some
#   sites can carry (Lima's reservoir drawdown is the first), so it exists at a site only when
#   a committed, cited record puts its subject there: no such record, no module, and the study
#   stays silent instead of printing a gap for a question that does not arise. Each module
#   carries its own verdict (`data | partial | gap`), the record that triggers it, and the same
#   stats / gaps / caveats grammar a chapter uses; it never moves its host chapter's verdict.
#   Omitted from the dump when empty, so no other site's feed bytes change. Additive for feed
#   READERS; a pre-2.15 impact-study.schema.json (additionalProperties: false) rejects the key
#   — MINOR, schema refresh required.
# 2.16.0: adds the `campus-floodzone` object feed (#2373 follow-up) — the site's OWN committed
#   FEMA finding (`watermark.hydrology.floodplain.CampusFloodzoneFeed`): the Special Flood Hazard
#   Area zones that intersect the recorded campus PARCELS (`in_parcels_zones`), those within
#   `nearby_buffer_m` of them, the FIRM and citation, plus `source_path`, the committed file it
#   was read from. A parcel intersection, never a building-footprint one. The impact study's
#   `stormwater` chapter reads it as an optional feed (baseline context, the rule `discharge`
#   already applies to `rsei`) and carries it as a cited caveat. MINOR — one additive feed; a
#   pre-2.16 bundle simply has no finding to render.
# 2.17.0: the `air-dispersion` feed's `any_naaqs_exceeded` widens to `bool | null`, the rule the
#   `air-scenarios` cap check has obeyed since 2.6. A row whose engine did not run (the AERMOD
#   binary is absent in every committed export) holds no screens, and the old `false` there
#   published "no standard exceeded" for a screen that never ran. `null` now means nothing was
#   compared; `false` means at least one period was compared and none is over. Additive for feed
#   READERS (no frontend code reads the field), but a pre-2.17 air-dispersion.schema.json rejects
#   the null — MINOR, schema refresh required.
# 2.18.0: an `air-dispersion` row can carry a result (the committed-run path). The export no
#   longer calls the AERMOD engine — a concentration computed at export time exists only on a
#   machine with the engine, and CI and production export without one, so no published row in the
#   network ever held one. A row is now read from a COMMITTED RUN (`data/scenarios/air-dispersion/<site>/<pollutant>/`,
#   written by `watermark air run`) and gains `run`: that run's manifest — the engine banner and
#   binary hash, the hash of the deck it executed, the met pair's identity and how its surface
#   characteristics were chosen, AERMOD's message summary, the date — plus `state` (`current` /
#   `stale`) and `reasons`. A run whose deck no longer matches the one the current permit, fleet
#   and profile generate is `stale`: the row keeps `run`, publishes no screens and reads
#   `available: false`. `run` is null where no run is committed, and such a row's `note` now
#   says that instead of "binary not located" (it no longer depends on the exporting machine).
#   Three corrections ride along. (1) Per-period `exceeds_naaqs` is `bool | null` on both feeds'
#   rows (`air-dispersion.screens[]`, `air-dispersion-field.periods[]`): null when there is no
#   peak or no standard, never `false` beside a null peak. (2) The caveats of a row with no
#   result describe the deck and open by saying nothing was run, instead of "each screened value
#   is…" beside zero screens. (3) The fleet caveat tells units at the fleet's own permit rate
#   (Portsmouth's P095-P186) from units rated separately. Additive for feed READERS of `run`; a
#   pre-2.18 schema rejects the new key and the nulls — MINOR, schema refresh required.
#   Each row also carries `standards` (the standard and statistic for every period that has one,
#   run or no run), so a pollutant whose run is stale keeps its rows on the table with the peak
#   withheld. `run.terrain` and the new `run.model_options` are AERMOD's own statement of what
#   it ran (its plotfiles' MODELING OPTIONS USED line), never the deck's request;
#   `run.warning_tally` lists its warnings by message code, and `run.plotfiles[].statistic` is
#   each plotfile's own header.
# 2.19.0: an `air-dispersion` row's `run` gains `parts`: how the committed run was executed.
#   AERMOD is single-threaded, so `watermark air run` can run a deck as several executions at
#   once, each over a subset of its receptors, and put the plotfile rows back in the order one
#   execution writes them (`watermark.air.aermod.split`). The committed artifact is the same
#   either way (the unsplit deck and one plotfile per period). `parts` is empty for one
#   execution; otherwise it lists, per execution, its receptor count, the sha256 of the part deck
#   it ran, of its own `aermod.out` and of each plotfile it wrote, and its own warning count. For
#   such a run `run.output_sha256` is over the parts' `aermod.out` texts concatenated in part
#   order, and `run.warnings` / `run.warning_tally` are the whole deck's as worked out from the
#   parts' listings (a message every part repeats is counted as in the part that has most of it;
#   an `RE`-pathway message, which one part holds, is summed). No value a reader renders moves.
#   Additive for feed READERS; a pre-2.19 air-dispersion.schema.json rejects the new key — MINOR,
#   schema refresh required.
# 2.20.0: adds the `local-incentives` collection feed: what Ohio's CRA, enterprise zone and TIF
#   registers say about each of a site's incentive instruments, one row per reviewed entry in
#   `data/reference/odd-local-incentives/site-instruments.yaml` (`watermark.site.local_incentives`).
#   A row carries the review status and the key it was matched on, the register's data date, the
#   rate and term as listed, and every annual report as filed: tax paid and tax forgone under the
#   source's own column names, a blank kept null. The impact study's `fiscal` chapter reads it, and
#   can now reach `data`. A site with no reviewed entry ships no feed. MINOR: one additive feed; a
#   pre-2.20 bundle has no register reading and its fiscal chapter reads as it did.
# 2.21.0: a `local-incentives` row for a miss (`not_found`) gains what the miss rests on:
#   `search_area`, `search_text`, `search_scope` and `search_county` as reviewed, plus
#   `county_newest_date` (the latest date on any row the register holds for that county) and
#   `instrument_adopted` (the date in the site's own register). All six are null on every other
#   status. The fiscal chapter's sentence for a miss now says what was searched, and gives both
#   dates where the county's newest row is the older. No verdict moves. Additive for feed READERS; a
#   pre-2.21 local-incentives.schema.json rejects the new keys — MINOR, schema refresh required.
# 2.22.0: `catalog[].observed.standing` (#2420) — where a dataset stands against its own clock:
#   `current` (dated, inside its allowance), `overdue` (dated, past it), `undated` (on a schedule
#   with no date to measure) or `uncheckable` (`on-demand` / `static`: on no schedule at all).
#   `stale` is unchanged and equals `standing == "overdue"`. It exists because `stale: false`
#   meant all of the other three, and the catalog pages rendered every one of them as "fresh":
#   14 of 311 datasets could ever have read otherwise. `null` on a copy the site does not hold.
#   Additive for feed readers; a pre-2.22 schema rejects the new key — MINOR, schema refresh
#   required. A reader that finds no `standing` must show unknown, never fresh.
# 2.23.0: `catalog[].last_changed` (#2420) — the date this site's own copy of a dataset last
#   changed in the repository, from git (the newest commit over the site's files of it). Before
#   it a site had no date of its own for any source: `last_refreshed` is one hand-typed value for
#   the whole network and `observed.asof` is null on every row, because no committed dataset
#   states its own date. It is a floor, not a check date (an identical re-pull leaves no commit),
#   and it moves when a branch merges, like `corpus-index.updated`. `null` when git cannot say,
#   including on a shallow clone, which is refused and not dated to HEAD.
#   Also `catalog[].own`: whether the dataset is the site's own. It is false only on the
#   reference build, which carries every site's rows for the network-global `/about/catalog`
#   page; a per-site listing of "this site's sources" there had no way to leave out another
#   site's parcel layer. Both additive for feed readers; a pre-2.23 schema rejects the new
#   keys — MINOR, schema refresh required.
# 2.24.0: the facility lifecycle does not end at `live` (#2418). `FacilityLifecycle` — the
#   `status` of `facility[]`, `manifest.facility` and `network[].activity.facility_status` —
#   gains `operating` (the disclosed build complete and in service; `live` now means in service
#   in whole or in part) and three ENDED stages: `withdrawn`, `rejected`, `decommissioned`.
#   `facility[].status_reached` / `status_citation` and `manifest.facility.status_reached` are
#   set only on an ended stage: the furthest progress stage reached, and the citation for the
#   ending. No committed profile uses a new stage yet, so no exported value changes.
#   An ended data center is not a campus: `network[].activity.it_load_mw` is null for it while
#   `has_disclosed_facility` stays true and `facility_status` carries the ended stage.
#   A reader that switches on `status` must handle the four new members; one that floors an
#   unrecognized stage to `investigation` would show a rejected project as never disclosed.
#   Additive fields, a widened enum — MINOR, schema refresh required.
# 2.25.0: a study chapter can carry its PLACE BASELINE (#2419). `impact-study[].baseline` is a
#   new optional block beside `model`: what the record says about the place itself, from feeds
#   that exist whether or not a project is disclosed. It never touches `model`, so every
#   verdict, the `na` watch state and the `inquiry` readiness domain are unchanged. One chapter
#   defines a baseline today, `air` (the county's TRI air releases, from the `rsei` feed); the
#   other chapters' rows are byte-identical. Additive field — MINOR, schema refresh required.
# 2.26.0: adds the `commitments` collection feed (#2421): a site's commitments ledger, one row per
#   promise read off one of its incentive instruments (`data/extracted/<slug>/commitments.yaml`,
#   `watermark.site.commitments`). A row carries the party, quantity, unit, place and period, its
#   own evidence tag, what the record holds of the instrument (`instrument_held`, read from the
#   site's register), every later record joined to it, and the comparison's `standing`:
#   `matched` (the same measure, place and period), `inference` (a later record bears on it and
#   one of the three does not match; the `*_matches` flags say which) or `open` (no later record
#   is held; `holder` names who has the number). No field is a verdict. A site with no ledger
#   ships no feed, and no other feed or readiness domain reads this one. MINOR: one additive feed.
# 2.27.0: a second non-data-center facility kind (#2418). `FacilityKind` — the `kind` of
#   `facility[]` — gains `paper_mill`: a mill grounded by its own issued discharge permit
#   (Defiance's First Quality Tissue Midwest, Ohio EPA NPDES 2IA00004*AD). Like a
#   `federal_installation` row it carries none of the data-center columns, which the model
#   forbids for it. No field is added. A reader that switches on `kind` must handle the new
#   member, and one that sizes a campus must refuse it: the frontend's `campusToSize` returns
#   null for a `paper_mill` primary, and the study's project-dependent chapters read `na` with
#   a sentence that names the kind. A pre-2.27 schema rejects the new value — MINOR, schema
#   refresh required.
# 2.28.0: a document can have a REDACTED PUBLIC COPY. `documents[].entries[].redaction` is a new
#   optional block on both halves of the pair: `role` (`original` or `copy`), the `counterpart`
#   rel, what was `removed` (by kind, never the content) and the `reason`. An `original` always
#   carries `published: false`. A copy is Watermark's derivative, so a reader must not present
#   it as the file as received. Additive field — MINOR, schema refresh required.
# 2.29.0: facility.kind admits steam_electric_station (Ohio EPA NPDES fact sheets).
# 2.30.0: a second campus gets its own study (#1837). `impact-study` carries the site's own 15
#   rows first, then 15 more per further live data center, keyed by its `facility_key`. The
#   site's rows are unchanged. A reader must match `(chapter, facility_key)` and never index the
#   feed by `chapter` alone. A second campus's rows read its own facility row and the place's
#   records; no site-level screen is attributed to it. New on `facility[]`: `it_load_grounding`,
#   the grade of that facility's load and nothing else, and `makeup_mgd` / `makeup_citation`, the
#   cooling-water intake an instrument states. Additive fields — MINOR, schema refresh required.
# 2.31.0: facility discharge basis, equipment inventory and optional building and equipment plans.
# 2.31.1: optional source points, ambient screens and hall scenarios with discrete residential runs on air-dispersion-field.
# 2.32.0: catalog[].last_checked records successful per-site connector runs (#2420).
# 2.33.0: battery manufacturers, industrial wastewater identity and primary facility kind.
# 2.34.0: treatment_works in facility.kind and the primary kind in the manifest.
# 2.34.1: optional cited project points and boundary selectors on each facility.
# 2.34.2: optional facility.design_capacity for a filed whole-campus design.
# 2.34.3: optional facility.infrastructure documents the scope of a permit or agreement.
# 2.35.0: dry_air separates water-free heat rejection from a disclosed sealed loop.
# 2.35.1: optional facility.service_expansion keeps requested service outside current IT load.
# 2.35.2: optional facility.service_expansion.water for conditional wet-tower comparisons.
# 2.35.3: conditional service expansion in economics-scenarios, isolated from the ledger.
# 2.35.4: optional facility.service_expansion.air regional inventories.
# 2.35.5: optional facility.hb176 review and conditional funding scenario.
# 2.35.6: optional evidence-only HB 176 assessment for facilities without a scenario.
CONTRACT_VERSION = "2.35.6"

# SourceKind / Confidence now live in watermark.provenance (shared with watermark.hypotheses +
# hydrology.ProvenancedValue, #605); re-exported here so importers of watermark.site.feeds are
# unchanged.
RecordGroup = Literal[
    "agency-policy",
    "agreements",
    "deeds",
    "enforcement",
    "finance",
    "incentive-package",
    "compliance-reports",
    "inspections",
    "labor",
    "land-assembly",
    "litigation",
    "local-legislation",
    "permits-epa",
    "permits-idem",
    "permits-npdes",
    "permits-pretreatment",
    "permits-sos",
    "plans",
    "siting-cases",
    "state-legislation",
    "statutory-notices",
    "tariffs",
    "wetland-determinations",
    "opc",
]
# What the frontend document viewer dispatches on — derived from the *real* file
# (extension + content sniff), never from hand-authored genre metadata (epic #274).
RenderClass = Literal["image", "text", "html", "pdf", "office", "other"]


# --- shared provenance primitives (issue #60) ---------------------------------
class Citation(BaseModel):
    """Structured provenance for a feed item or a single figure.

    Mirrors :class:`watermark.hydrology.model.ProvenancedValue`'s evidence discipline so the
    whole bundle speaks one provenance language: ``source_kind`` says where the value
    came from, ``source`` is the citable artifact (a repo-relative ``data/`` path, an
    external dataset label, a permit/instrument number), ``page`` locates it within a
    multi-page source, and ``verified`` is derived so a consumer never re-computes it.

    ``page`` is the **first** page the claim was read from and ``pages`` the whole span when
    a read covered more than one — both 1-based, both **only where the source genuinely
    carries them** and never invented (the chain-of-custody discipline in the root
    ``CLAUDE.md``). Structuring the span is what lets a consumer cite a page without parsing
    prose: the records builder used to stuff the raw 0-based ``pages_read`` list into ``note``
    as ``"pages [16, 17]"``, which is a locator no machine (and no reader) can act on (#1584).
    """

    model_config = ConfigDict(extra="forbid")

    source: str | None = None  # repo-relative artifact path, dataset label, or doc id
    source_kind: SourceKind = "document"
    page: int | None = None  # 1-based first page within the source, if applicable
    # Every 1-based page the claim was read from, ascending — set only when the read spans
    # more than one page (a single-page read is fully described by `page` alone).
    pages: list[int] | None = None
    confidence: Confidence = "medium"
    note: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def verified(self) -> bool:
        """True when grounded in a record or a live gauge (``[verified]`` in prose)."""
        return source_is_verified(self.source_kind)


class Figure(BaseModel):
    """A number that keeps the ``~`` approximate marker as data, not formatted text.

    ``approximate`` is the transcription ``~`` lifted out of the YAML string so a
    consumer renders the tilde from the bundle; ``citation`` ties the figure to its
    source page/file. Dollar totals are high-confidence (``approximate=False``);
    transcribed quantities marked ``~`` in the source set ``approximate=True``.
    """

    model_config = ConfigDict(extra="forbid")

    value: float | int | None = None
    approximate: bool = False
    unit: str | None = None
    citation: Citation | None = None


# --- facts feed (#1587) --------------------------------------------------------
# The evidence-discipline vocabulary a normalized fact renders as: the three tags a
# `source_kind` maps to (`watermark.provenance.evidence_tag`), plus `open` for an asserted-
# but-unquantified fact (a known predicate with no value yet — a lead). A projection over the
# provenanced feeds yields only verified/inference/reference; `open` rides along for the
# readiness/leads tie-in (deferred). Aliased to the shared `watermark.provenance.EvidenceRegister`
# (#1663) rather than re-spelled, so the vocabulary can't drift from the peer that
# `watermark.connectors.gis_schema` — which can't import this heavy module — speaks.
FactStatus = EvidenceRegister


class FactEvidence(BaseModel):
    """Where a normalized fact came from — the `Citation` shape, projected from a value's
    provenance.

    A `ProvenancedValue` (the carrier of every typed numeric fact — economics, greenops,
    hydrology, air, facility power) records provenance as a single free-text ``citation``
    with **no structured page**, so a projected fact keeps that text verbatim in
    ``citation`` and lifts a repo-relative artifact path into ``source`` only when the text
    *is* one. ``page`` is populated **only** where the source genuinely carries one and is
    **never invented** — the chain-of-custody discipline (root CLAUDE.md): a value with no
    page yields ``page=null``, honestly.
    """

    model_config = ConfigDict(extra="forbid")

    source: str | None = None  # repo-relative artifact path / dataset label / doc id, when known
    source_kind: SourceKind = "document"
    page: int | None = None  # 1-based page, only where the source carries it — never fabricated
    citation: str | None = None  # the ProvenancedValue free-text citation, verbatim
    confidence: Confidence = "medium"
    asof: str | None = None  # ISO date/datetime for a live (connector) value

    @computed_field  # type: ignore[prop-decorator]
    @property
    def verified(self) -> bool:
        """True when grounded in a record or a live gauge (``[verified]`` in prose)."""
        return source_is_verified(self.source_kind)


class FactItem(BaseModel):
    """One normalized ``(subject, predicate, value, unit, status, evidence)`` fact.

    The `facts` feed is a projection (`watermark.site.facts`), not a new extraction: every row
    re-keys a `ProvenancedValue` the bundle already ships (or the derived facility
    `PowerBasis`) into a flat, queryable tuple, so ``get_facts`` answers a fact question with a
    tiny retrieval instead of a whole-record pull. ``subject`` is a stable ``<kind>:<id>`` key
    (mirroring the catalog handle grammar) with a human ``subject_label``; ``predicate`` is a
    normalized snake_case field name; ``status`` is the evidence-discipline tag
    (`watermark.provenance.evidence_tag`) derived from the value's ``source_kind``; ``feed``
    names the source bundle feed the fact was projected from (a pointer, not a copy).
    """

    model_config = ConfigDict(extra="forbid")

    subject: str  # canonical key, e.g. "facility:lima", "county:39003", "naics:39003:62"
    subject_label: str  # human display, e.g. "Allen County, Ohio"
    subject_kind: str  # site | county | state | facility | sector | hydrology-scenario | ...
    predicate: str  # normalized snake_case field name, e.g. "genset_count", "demand_share_pct"
    value: float | int | None = None  # None ⇒ an asserted-but-unquantified fact (status=open)
    unit: str | None = None
    status: FactStatus
    approximate: bool = False  # the transcription `~` marker, as data
    low: float | None = None  # quantitative uncertainty band (#760), carried through
    high: float | None = None
    evidence: FactEvidence
    feed: str  # the source bundle feed this fact was projected from


# --- facility feed (#1628) -----------------------------------------------------
class FacilityItem(BaseModel):
    """One disclosed data-center campus — the machine-readable projection of a
    :class:`watermark.sites.SiteFacility` (#1628, epic #1626 F2).

    A site holds N of these (``is_primary`` marks the modeled campus that drives the water/power/air
    math). Each carries the structured facts the model now holds instead of freetext comments: the
    lifecycle ``status``, the ``operator`` / ``end_use`` (each with its citation), the IT-load bracket
    (``None`` when the load is entirely ``[open]`` — a rezoning-only campus), the disclosed backup
    generation (#1771), the site-plan disclosure, the cooling archetype, and the resolved geometry
    link (facility-level, or inherited from the site). Nothing here is re-keyed by hand — it is
    projected from the validated model, so a provenance travels with its value across the seam.
    """

    model_config = ConfigDict(extra="forbid")

    project_points: tuple[ProjectPoint, ...] = ()
    map_boundary: FacilityBoundary | None = None
    key: str  # the facility's stable slug (unique within a site)
    name: str  # display identity, e.g. "Project BOSC"
    is_primary: bool  # the first/modeled campus (drives the water/power/air math)
    # The lifecycle stage (2.24.0 widened it): the progress line investigation | confirmed |
    # construction | live | operating, or an ENDED stage withdrawn | rejected | decommissioned.
    status: FacilityLifecycle
    # Ended stages only (2.24.0, #2418): the furthest progress stage the project reached before
    # it ended, and the citation for the ending. Both null on a progress stage. An ended row
    # keeps its disclosed figures below as the record of what was proposed or once ran; no
    # campus model reads them (`SiteProfile.campus` is None for it).
    status_reached: FacilityLifecycle | None = None
    status_citation: str | None = None
    # What KIND of facility this row is (#1664). Every row before the enclave seam was a
    # `data_center`, which is the default, so this discriminates rather than reclassifies. A
    # `federal_installation` row carries none of the data-center columns below (they are forbidden
    # at the model level, not merely absent) — its land/water/wastewater/toxics live in the
    # `enclave` feed. A `paper_mill` row (2.27.0, #2418) carries none of them either: what its
    # discharge permit states is in the committed extraction `operator_citation` names. A
    # consumer must branch on this rather than reading an all-null IT load as "a campus that
    # hasn't disclosed its MW yet".
    kind: FacilityKind = FacilityKind.DATA_CENTER
    # Only the facility's own direct permits. An empty list leaves direct discharge open.
    npdes_permits: tuple[str, ...] = ()
    npdes_citation: str | None = None
    indirect_discharge: IndirectDischarge | None = None
    operator: str | None = None
    operator_citation: str | None = None
    end_use: DcEndUse | None = None  # None ⇒ end use is [open] (never asserted — Lima's question)
    end_use_citation: str | None = None
    facility_type: str | None = None  # the freetext site-plan type, retained alongside end_use
    hb176: HB176Review | None = None
    hb176_assessment: HB176Assessment | None = None
    hb176_federal_lease: str | None = Field(default=None, min_length=1)
    infrastructure: CampusInfrastructure | None = None
    service_expansion: ServiceExpansion | None = None
    design_capacity: FiledCampusCapacity | None = None
    it_load_mw: float | None = None  # central IT load; None ⇒ load entirely [open]
    it_load_low_mw: float | None = None
    it_load_high_mw: float | None = None
    # The two IT-load groundings are kept DISTINCT (not coalesced) so a consumer can tell a
    # permit-grounded load (Lima/Fort Wayne — the [verified] backup → N+1 inference) from a
    # non-permit screening/derivation bracket (Urbana — [inference]) structurally, not by parsing
    # prose (#1697 discipline; #1628 review). Exactly one is set on a disclosed load; both None on
    # an [open] load. `air_permit_relpath` is the committed extraction the permit basis points at.
    air_permit_citation: str | None = None
    air_permit_relpath: str | None = None
    it_load_citation: str | None = None  # a NON-permit derivation basis (screening bracket)
    # The grade of the LOAD alone (2.30.0, #1837); None = the load is [open]. The manifest's
    # `facility` domain cannot stand in for it: a documented cooling method lifts that to `live`
    # while the load is still a screening estimate.
    it_load_grounding: ItLoadGrounding | None = None
    # --- disclosed backup generation (#1771) ----------------------------------
    # The air permit's genset fleet: the count, the per-engine rating, and the grade of that
    # rating (`draft_only` = on the draft, CBI-redacted in the issued permit — Lima;
    # `draft_pending` = on a draft whose final has not issued — Sidney; `derived` = no
    # electrical rating on the record, back-derived — Fort Wayne, from engine output). All None
    # for a facility with no disclosed on-site generation.
    genset_count: int | None = None
    genset_mw: float | None = None  # MW each (ekW)
    genset_rating_basis: GensetRatingBasis | None = None
    # The CITED backup total and its own citation — transcribed from the record, never the
    # product of the two columns above. The distinction is the whole point of the field: Lima's
    # record says `~313 MW` (approximate, hence the marker) while 114 x 2.75 = 313.5, so a
    # consumer that derives the total silently restates the site's most-cited number. `None` =
    # no total is on this fleet's record; a consumer needing one derives it and must label it
    # derived. The producer reconciles a cited total against its components, so they can't fork.
    genset_total_mw: float | None = None
    genset_total_approximate: bool = False  # the transcription `~` marker, as data
    genset_total_citation: str | None = None
    gross_floor_area_sqft: int | None = None
    disclosed_investment_usd: float | None = None
    disclosure_citation: str | None = None
    cooling_model: CoolingModelType
    # The provenance CLASS of the cooling archetype — `assumption` (asserted)
    # vs `reference`/`document` (disclosed) — so the evidence grammar has a typed
    # field to key on instead of regexing the citation (#1628 review).
    cooling_model_source: Literal["document", "connector", "reference", "assumption"]
    cooling_model_citation: str
    # The cooling-water intake an instrument states for this facility (2.30.0, #1837), with its
    # citation. None = the record states none.
    equipment: PermitEquipment | None = None
    building_plan: BuildingPlan | None = None
    equipment_plan: BuildingPlan | None = None
    building_footprint_acres: float | None = None
    building_footprint_citation: str | None = None
    makeup_mgd: float | None = None
    makeup_citation: str | None = None
    blowdown_mgd: float | None = None
    blowdown_citation: str | None = None
    blowdown_is_ceiling: bool | None = None
    parcels_relpath: str | None = (
        None  # resolved geometry link (only when the artifact exists on disk)
    )
    footprint_relpath: str | None = None


class FacilitySummary(BaseModel):
    """The manifest's compact **facility** block (#1628) — the primary campus's lifecycle status +
    the facility count.

    The cheap per-slug source the frontend reads for the site's facility-status badge (retiring the
    hardcoded ``FACILITY_STATUS`` dict in ``web/packages/core/src/sites.ts``), mirroring how the
    ``readiness`` block is read. Absent (``Manifest.facility is None``) for a facility-less site, so
    the reader defaults to ``investigation``.
    """

    model_config = ConfigDict(extra="forbid")

    status: FacilityLifecycle  # the PRIMARY campus's lifecycle stage — drives the site badge
    # Set only when `status` is an ended stage (2.24.0): how far the project got, so the status
    # rail can fill the steps it reached and stop there.
    status_reached: FacilityLifecycle | None = None
    count: int  # number of disclosed facilities on the site
    primary_name: str
    primary_operator: str | None = None
    primary_kind: FacilityKind = FacilityKind.DATA_CENTER
    primary_end_use: DcEndUse | None = None


# --- records feed --------------------------------------------------------------
class RecordItem(BaseModel):
    """One committed extraction, contractor-/genre-agnostic (mirrors records.py).

    ``fields`` is the raw payload block verbatim (so the ``~`` marker survives in any
    transcribed scalar); ``approximate_paths`` lists the dotted field paths whose value
    carried that marker, and ``citation`` is the structured provenance footer.
    """

    model_config = ConfigDict(extra="forbid")

    rel: str  # path relative to data/extracted — the stable record id
    group: RecordGroup
    title: str
    confidence: str | None = None
    warnings: list[str] = Field(default_factory=list)
    fields: dict[str, Any] = Field(default_factory=dict)
    approximate_paths: list[str] = Field(default_factory=list)
    citation: Citation
    # The real source document this record was read from (epic #274 / #276), joined
    # against the documents catalog so a stale/removed source_path yields ``None``
    # (no broken link) rather than a 404. Connector-only records carry ``None``.
    source_doc_rel: str | None = None  # the source file's data/documents rel
    source_doc_render_class: RenderClass | None = None  # from the documents feed (#275)
    source_doc_published: bool = False  # cleared for public serving (allowlist, #280)


# --- timeline feed -------------------------------------------------------------
class TimelineEntry(BaseModel):
    """One dated event, traceable to the extraction(s) that supplied it."""

    model_config = ConfigDict(extra="forbid")

    date: str  # as transcribed (ISO where legible; "" when undated)
    category: str
    title: str
    ref: str = ""  # logical id (instrument / permit no) for cross-doc dedup
    parties: list[str] = Field(default_factory=list)
    detail: str = ""
    source: str  # primary extraction path, relative to data/extracted
    also_sources: list[str] = Field(default_factory=list)
    # The document the primary extraction was read from — a `data/documents`-relative path,
    # joined on the same terms as `RecordItem.source_doc_rel` (set only when the envelope's
    # `source_path` resolves to a catalogued file). `citation.source` stays the reviewed
    # extraction and `citation.page`/`pages` locate the read within THIS document. None for a
    # category whose builder carries no envelope, or a source the catalog does not hold.
    source_doc_rel: str | None = None
    citation: Citation


# --- entities + relationships feeds -------------------------------------------
class EntityNode(BaseModel):
    """A resolved party in the entity graph, keyed by its canonical name."""

    model_config = ConfigDict(extra="forbid")

    key: str  # canonical, normalized key — the cross-feed reference id
    display: str
    kind: str
    classification: str
    relation_class: str | None = None
    relation_basis: str | None = None
    variants: list[str] = Field(default_factory=list)
    signals: list[str] = Field(default_factory=list)
    roles: dict[str, int] = Field(default_factory=dict)
    parcels: list[str] = Field(default_factory=list)
    addresses: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    lei: str | None = None
    uei: str | None = None
    federal_obligations: float | None = None


class RelationshipEdge(BaseModel):
    """A directed edge between two entity keys, traceable to one document."""

    model_config = ConfigDict(extra="forbid")

    src: str  # source entity key (resolves into the entities feed)
    rel: str
    dst: str  # destination entity key (resolves into the entities feed)
    date: str = ""
    ref: str = ""
    source: str = ""
    relation_class: str | None = None
    relation_basis: str | None = None


# --- people feed ---------------------------------------------------------------
class PersonItem(BaseModel):
    """A curated individual profile (only expanded-research ones are published)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: str
    entity_key: str | None = None  # resolves into the entities feed
    aliases: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    affiliations: list[str] = Field(default_factory=list)
    summary: str | None = None
    expanded: bool = False
    tags: list[str] = Field(default_factory=list)
    sources: list[Citation] = Field(default_factory=list)
    body: str = ""


# --- places feed ---------------------------------------------------------------
class PlaceLocation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: str | None = None
    confidence: str | None = None
    asof: str | None = None
    bbox: list[float] | None = None  # [minx, miny, maxx, maxy], WGS84


class PlaceTrack(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    collections: list[str] = Field(default_factory=list)
    since: str | None = None


class PlaceRelationship(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    entity: str  # resolves into the entities feed


class PlaceItem(BaseModel):
    """A curated place (POI) profile — the place peer of a person profile."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: str
    kind: str
    depth: str
    parcels: list[str] = Field(default_factory=list)
    members: list[str] = Field(default_factory=list)  # composite member slugs
    aliases: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    location: PlaceLocation | None = None
    track: PlaceTrack | None = None
    relationships: list[PlaceRelationship] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    body: str = ""


# --- candidates + defense-contractors feeds -----------------------------------
class CandidateItem(BaseModel):
    """A demand-fit cloud-consumer candidate (curated, not corpus-derived)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    tier: int
    kind: str
    sector: str | None = None
    location: str | None = None
    workload_classes: list[str] = Field(default_factory=list)
    confirmed_cloud_relationship: str | None = None
    speculative: bool = False
    basis: str | None = None
    entity_key: str | None = None  # resolves into the entities feed when matched


class ScanParcel(BaseModel):
    """A parcel row from the defense-land GIS scan (extra GIS columns allowed).

    Two registers travel with one row, and conflating them is the failure this model exists to
    prevent (#1663, ME-D). The GIS columns — owner, situs, acres, value — are verbatim from the
    county's public parcel service, so ``record_tag`` is ``verified``. What the scan *claims the
    parcel is* — a named prime's holding, the Joint Systems Manufacturing Center — is an analyst
    reading over those columns, carried in ``attribution`` and tagged separately by
    ``attribution_tag``. Before this, the ``[inference]`` marker on the JSMC identification lived
    only as a free-text prefix inside the scan's ``meta.army_controlled_note`` prose, so a consumer
    could not tell a verified ownership row from an inferred attribution without parsing English.
    """

    model_config = ConfigDict(extra="allow")

    # The register of the row's OWN columns (owner/situs/acres/value). `verified` for a live
    # ArcGIS pull; a site that vendors a downloaded parcel extract instead sets `reference`.
    record_tag: FactStatus = "verified"
    # What the scan claims this parcel IS, and the register of that claim — never derived by
    # regexing `attribution_basis` for a `[tag]` prefix. `attribution` is null on a row the scan
    # merely lists (it asserts nothing beyond the ownership already in `record_tag`).
    attribution: str | None = None
    attribution_tag: FactStatus = "inference"
    attribution_basis: str | None = None  # why that register — the reasoning, per row


class FederalAnnualFlow(BaseModel):
    """One federal fiscal year's prime-award obligations (the annual flow, #1662)."""

    model_config = ConfigDict(extra="forbid")

    fiscal_year: int
    obligations: float


class FederalCategory(BaseModel):
    """One PSC/NAICS category's share of a recipient's federal obligations (#1662)."""

    model_config = ConfigDict(extra="forbid")

    code: str
    name: str
    obligations: float


class ContractorAward(BaseModel):
    """A USASpending federal-award record joined to a matched corpus entity (#1662, ME-C).

    The dollars are verbatim from ``data/reference/usaspending/[<slug>/]awards.yaml``; the join
    key is the entity node's ``uei`` (stamped by the same watchlist), so the feed's federal totals
    reconcile with the entity graph rather than re-deriving them.
    """

    model_config = ConfigDict(extra="forbid")

    entity_key: str  # the matched graph node this award resolves through
    recipient_name: str
    uei: str
    total_obligations: float  # all-time prime-award obligations (USD)
    nexus: str  # verified | context | open — how the recipient ties to the corridor
    defense_share: float | None = None  # DoD-family / all-agency obligations, 0..1
    annual_obligations: list[FederalAnnualFlow] = Field(default_factory=list)
    by_psc: list[FederalCategory] = Field(default_factory=list)
    by_naics: list[FederalCategory] = Field(default_factory=list)


class DefenseContractorItem(BaseModel):
    """A seed prime defense contractor + the corpus entities its patterns matched.

    When a matched entity resolves to a USASpending recipient, its awards are stamped here (#1662):
    ``awards`` carries the per-entity federal records, and ``total_obligations`` / ``nexus`` roll
    them up (the summed dollars + the strongest nexus). A contractor with no matched award keeps
    an empty ``awards`` and null totals.

    ``tag`` types the discipline the page previously carried only as a prose callout (#1663, ME-D):
    it is the register of the item's **corridor-presence claim**, not of the seed row (the seed list
    is curated, and a prime that matched nothing still ships so the search is visible). A bare
    ``matched_entities`` hit is a case-insensitive substring match on a party name — a lead, so
    ``inference``; a match corroborated by a UEI-pinned award whose curated ``nexus`` is
    ``verified`` earns ``verified``; nothing matched leaves the question standing, so ``open``.
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    note: str | None = None
    patterns: list[str] = Field(default_factory=list)
    matched_entities: list[str] = Field(default_factory=list)  # entity keys
    awards: list[ContractorAward] = Field(default_factory=list)
    total_obligations: float | None = None  # Σ distinct matched awards (USD); null if none
    nexus: str | None = None  # strongest matched nexus (verified > context > open); null if none
    tag: FactStatus = "open"  # register of the corridor-presence claim (#1663)
    tag_basis: str | None = None  # why that register — what carried (or failed to carry) it


class DefenseFeed(BaseModel):
    """The defense-contractors feed: the seed list + the parcel-scan findings."""

    model_config = ConfigDict(extra="forbid")

    contractors: list[DefenseContractorItem] = Field(default_factory=list)
    prime_owned: list[ScanParcel] = Field(default_factory=list)
    army_controlled: list[ScanParcel] = Field(default_factory=list)
    notes: dict[str, Any] = Field(default_factory=dict)


# --- meetings feed -------------------------------------------------------------
class MeetingItem(BaseModel):
    """One corridor-relevant subdivision meeting summary (grounded, no inference)."""

    model_config = ConfigDict(extra="forbid")

    slug: str  # the subdivision body (e.g. "lacrpc", "lima")
    date: str | None = None
    kind: str | None = None
    summary: str = ""
    corridor_relevance: str = ""
    decisions: list[str] = Field(default_factory=list)
    parties: list[str] = Field(default_factory=list)
    parcels: list[str] = Field(default_factory=list)
    dollar_figures: list[str] = Field(default_factory=list)
    hits: list[str] = Field(default_factory=list)
    citation: Citation


# --- documents + exhibits feeds -----------------------------------------------
class DocumentRedaction(BaseModel):
    """One half of a source document and its redacted public copy."""

    model_config = ConfigDict(extra="forbid")

    role: Literal["original", "copy"]  # which half THIS document is; an original is never published
    counterpart: str  # the other half's rel
    removed: str  # what was blacked out, by kind
    reason: str


class DocumentItem(BaseModel):
    """One source document in the catalog, addressed by its corpus path."""

    model_config = ConfigDict(extra="forbid")

    rel: str  # path relative to data/documents — the as-received chain-of-custody name
    name: str
    size_bytes: int
    suffix: str  # the file extension, lower-cased and de-dotted (the as-received signal)
    # The renderable type, derived from the *real* file (extension + a content sniff of
    # the leading bytes), not from hand-authored metadata (epic #274 / #275).
    media_type: str  # MIME, e.g. application/pdf, image/jpeg, text/html
    render_class: RenderClass  # what the viewer dispatches on
    # Cleared for *public* serving by the default-deny allowlist (#280); dev/preview
    # serve everything regardless. The /api/doc Function enforces the same flag.
    published: bool
    available: bool  # locally present (not an unresolved Git-LFS pointer)
    download_url: str | None = None
    # Version / duplicate-cluster metadata (#1590, epic #1579 Phase 3), projected from the
    # curated custody manifest (`data/site/document-versions.yaml`, watermark.site.docversions)
    # so retrieval can collapse a filing's versions to the authoritative one without losing the
    # evidence a superseded version carries (e.g. a draft's CBI-unredacted figure). All optional
    # and absent for a document with no declared cluster.
    duplicate_cluster: str | None = None  # stable cluster id, e.g. "oepa:2PH00006"
    canonical_document_id: str | None = None  # canonical member's rel (self if this is canonical)
    version: str | None = None  # "final" | "draft" | "fact_sheet" | "duplicate" | "v2" | …
    supersedes: list[str] = Field(default_factory=list)  # rels superseded (canonical member only)
    # Set on both halves of a redacted pair (`data/site/redactions.yaml`), null otherwise.
    redaction: DocumentRedaction | None = None


class DocumentCollectionItem(BaseModel):
    """A first-level collection under data/documents and its catalogued entries."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: str
    description: str = ""
    entries: list[DocumentItem] = Field(default_factory=list)


class ExhibitItem(BaseModel):
    """A curated, published exhibit — a source PDF or a page-range slice of a bundle."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: str
    caption: str = ""
    source: str  # path relative to data/documents
    pages: str | None = None  # "317-327" (0-based inclusive) or None for the whole file
    available: bool


# --- leads feed (issue #796) --------------------------------------------------
# The four lead kinds, the lead lifecycle status, and the evidence tag — the data vocabulary the
# frontend's leads board renders (presentation labels stay frontend-side). A lead is *unverified
# inference until a source corroborates it*, so the tag is only ever `open` (a documented gap) or
# `inference` (a labeled reading), never `verified`.
LeadKind = Literal["signal", "question", "redaction", "claim"]
LeadStatus = Literal["low", "unanswered", "withheld", "review"]
LeadTag = Literal["open", "inference"]


class LeadItem(BaseModel):
    """One open lead — a gap we're chasing on a site, each tracing to a real committed source.

    The per-site peer of Lima's curated leads board: read from `data/site/leads.yaml` (slug-scoped),
    so a sibling site carries its own leads, not Lima's (#796). No fabricated contributors or
    timestamps — every lead names where the gap is recorded.
    """

    model_config = ConfigDict(extra="forbid")

    id: str  # stable local id; mirrors the PRR item / source where apt
    kind: LeadKind
    status: LeadStatus
    tag: LeadTag
    title: str
    detail: str
    source: str  # the real citation — where this gap is recorded
    issue: int | None = (
        None  # a linked watermark-directory/the-watermark-directory tracking issue, when one exists
    )
    note: str | None = None  # a short standing note, used sparingly + truthfully


# --- open-questions feed (issue #1568, epic #1560 workstream B) ----------------
# Where a still-open question was aggregated from: the per-site `leads` board, or an `[open]`-tagged
# cell of the boom-origin hypothesis matrix. Ports yidam's `open-questions` model (a node is open
# when it carries the `[open]` tag) — see `watermark.site.corpus_mirror.render_open_questions`.
OpenQuestionOrigin = Literal["lead", "hypothesis"]


class OpenQuestionItem(BaseModel):
    """One unanswered question in the corpus — an `[open]`-tagged lead or hypothesis cell.

    The `open-questions` feed is a **projection** (`watermark.site.open_questions`), not a new
    extraction: it aggregates every still-open thread the bundle already ships — the `[open]`-tagged
    rows of the `leads` feed (the per-site board, wired to the `lead:kind:question` /
    `lead:status:unanswered` label vocabulary) and the `[open]`-tagged cells of the
    `hypothesis-assessments` matrix (a documented gap under a boom-origin hypothesis) — into one flat,
    provenanced list. It ports yidam's `open-questions` model: a node is open when it carries the
    `[open]` tag (`claim_tag == "open"`), so an `[inference]`-tagged lead (a labeled reading, not a
    gap) is deliberately excluded, exactly as `render_open_questions` excludes it.

    Every row names a real ``source`` — the citation where the gap is recorded (a lead's source, or
    the hypothesis cell's committed matrix file). The lead-derived fields (``kind``/``status``/
    ``issue``) are present only for ``origin == "lead"``; the hypothesis-derived fields
    (``hypothesis``/``hypothesis_label``/``signal``) only for ``origin == "hypothesis"``.
    """

    model_config = ConfigDict(extra="forbid")

    id: str  # stable id: the lead id, or `hyp:<hypothesis>:<site>` for a matrix cell
    origin: OpenQuestionOrigin
    question: str  # the open question — the lead title, or a synthesized cell prompt
    detail: str  # one honest paragraph of context (never fabricated)
    source: str  # the real provenance citation — where this gap is recorded
    # lead-derived context (present when origin == "lead") — the lead:kind:* / lead:status:* vocab.
    kind: LeadKind | None = None
    status: LeadStatus | None = None
    issue: int | None = None  # a linked tracking issue, when the lead names one
    # hypothesis-derived context (present when origin == "hypothesis").
    hypothesis: str | None = None  # the hypothesis id ("water" | "defense" | "surveillance")
    hypothesis_label: str | None = None  # the human hypothesis label, e.g. "H1 Water & Coercion"
    signal: str | None = None  # the cell's signal strength ("anchor"|"strong"|"moderate"|"watch")


# --- impact-study feed (issue #1804, epic #1803) --------------------------------
# The study's verdict vocabulary and the FigureStat evidence subset. These mirror
# `web/packages/core/src/study.ts` (`ChapterStatus`, `FigureStatData.evidence`) — the frontend
# prefers a shipped `impact-study` row WHOLESALE over its TS composers, so the serialized shapes
# below are pinned by the frontend's own guardrail + parity suites and must not drift.
StudyChapterStatus = Literal["data", "partial", "gap", "na"]
StudyEvidence = Literal["verified", "inference", "open"]
StudyBasis = Literal["grounded", "modeled"]


class StudyStat(BaseModel):
    """One headline figure of a study chapter — the `FigureStatData` shape, exported.

    Every figure wears a real evidence tag (`verified | inference | open` — the FigureStat
    contract admits no `reference`; reference-register context rides in `sub`/caveats). The
    field names are already the frontend's — no aliasing needed.
    """

    model_config = ConfigDict(extra="forbid")

    label: str
    value: str  # pre-formatted display string (ranges, brackets) — the JS formatting, mirrored
    unit: str | None = None
    evidence: StudyEvidence
    basis: StudyBasis | None = None
    sub: str | None = None
    source: str | None = None
    warn: bool | None = None  # tri-state: absent (not a screened figure) vs. explicit pass/fail


class StudyGap(BaseModel):
    """A gap rendered as a FINDING — the panel's fixed three-line grammar.

    ``missing_record`` is a noun phrase completing "Computing it requires ___" (the frontend
    guardrails reject sentence-form copy). ``lead_ids`` are the strictly-curated joins onto the
    site's own leads board — never a fuzzy keyword match. Serializes camelCase to match the
    `StudyGapFinding` interface the frontend renders verbatim.
    """

    model_config = ConfigDict(extra="forbid")

    would_screen: str = Field(serialization_alias="wouldScreen")
    missing_record: str = Field(serialization_alias="missingRecord")
    producer: str | None = None
    lead_ids: list[str] | None = Field(default=None, serialization_alias="leadIds")


class StudyChapterModel(BaseModel):
    """One chapter's plain-JSON model — the exact shape every study surface renders.

    The Python realization of the frontend's `StudyChapterModel` (the seam #1795 reserved):
    `studyChapterModel` returns a shipped row's ``model`` untransformed, so this serializes
    with the interface's own camelCase keys.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    facility_key: str | None = Field(default=None, serialization_alias="facilityKey")
    status: StudyChapterStatus
    status_reasons: list[str] = Field(default_factory=list, serialization_alias="statusReasons")
    stats: list[StudyStat] = Field(default_factory=list)
    gaps: list[StudyGap] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


StudyModuleStatus = Literal["data", "partial", "gap"]


class StudyModuleTrigger(BaseModel):
    """The committed record that puts a local assessment's subject at this site.

    A module is evidence-triggered, never scaffolded: ``basis`` says in one sentence what is
    on the record here (the reservoir system, the protected receptor), and ``sources`` cites
    it. A trigger with no source is not a trigger — the model refuses it.
    """

    model_config = ConfigDict(extra="forbid")

    basis: str
    sources: list[str] = Field(min_length=1)


class StudyModule(BaseModel):
    """One local assessment attached to a study chapter (`watermark.site.study_modules`).

    The chapter grammar, scoped to a question only some sites can ask. There is deliberately
    no ``na``: a site the question does not arise at carries no module at all, so the three
    states are *absent* (no row), ``gap`` (the subject is on the record and the screen is
    not), and ``data`` / ``partial`` (screened). ``title`` and ``dek`` ride the feed because
    the frontend keeps no registry of modules — it is a thin reader of this row.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    dek: str
    trigger: StudyModuleTrigger
    status: StudyModuleStatus
    status_reasons: list[str] = Field(default_factory=list, serialization_alias="statusReasons")
    stats: list[StudyStat] = Field(default_factory=list)
    gaps: list[StudyGap] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


StudyBaselineStatus = Literal["data", "partial", "gap"]


class StudyBaselineColumn(BaseModel):
    """One column of a baseline's supporting table."""

    model_config = ConfigDict(extra="forbid")

    label: str
    numeric: bool = False  # right-aligned, tabular figures


class StudyBaselineTable(BaseModel):
    """The rows behind a baseline's headline figures (the top reporters, the largest users).

    Pre-formatted strings, like :class:`StudyStat.value`: the frontend renders the cells as
    written and computes nothing from them. ``caption`` says what the rows are and how many of
    how many are shown, so a top-five list never reads as the whole inventory.
    """

    model_config = ConfigDict(extra="forbid")

    caption: str
    columns: list[StudyBaselineColumn] = Field(min_length=1)
    rows: list[list[str]] = Field(min_length=1)

    @model_validator(mode="after")
    def _rows_match_columns(self) -> StudyBaselineTable:
        width = len(self.columns)
        if any(len(r) != width for r in self.rows):
            raise ValueError(f"every baseline table row must have {width} cells")
        return self


class StudyBaseline(BaseModel):
    """A chapter's PLACE BASELINE (#2419): what the record says about this place, project or not.

    A study chapter asks two questions that used to be one. The **project screen** (the
    chapter's ``model``) asks what a disclosed load would do; it cannot answer without a
    project, and reads ``na``. The **place baseline** asks what the state of the place is now,
    from records that exist whatever is or is not proposed there. This block is the second
    answer. It rides beside ``model`` and never inside it, so a chapter's verdict is exactly
    what it was: a baseline cannot raise a ``na`` chapter, and the ``inquiry`` readiness
    domain, which counts verdicts, does not move on baseline content.

    Composed once, in Python (:mod:`watermark.site.study_baseline`), from the bundle's own
    feeds; the frontend is a thin reader with no second derivation, as for
    :class:`StudyModule`. There is no ``na``: a chapter with no baseline DEFINED carries no
    block at all, and that absence means "not built yet", never "nothing here". A defined
    baseline whose record is thin at this site is a ``gap``, in the three-line gap grammar.
    """

    model_config = ConfigDict(extra="forbid")

    title: str
    dek: str
    status: StudyBaselineStatus
    status_reasons: list[str] = Field(default_factory=list, serialization_alias="statusReasons")
    stats: list[StudyStat] = Field(default_factory=list)
    table: StudyBaselineTable | None = None
    gaps: list[StudyGap] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
    # The records the figures are read from. Empty only on a `gap`, where there is none.
    sources: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _shape_follows_status(self) -> StudyBaseline:
        if self.status == "gap":
            if self.stats or self.table is not None:
                raise ValueError("a gap baseline carries no figures — it is the absence of them")
            if not self.gaps:
                raise ValueError("a gap baseline must name the missing record (a StudyGap)")
        else:
            if not self.stats:
                raise ValueError(f"a {self.status} baseline must carry at least one figure")
            if not self.sources:
                raise ValueError(f"a {self.status} baseline must cite the record it reads")
        return self


class ImpactStudyItem(BaseModel):
    """One `impact-study` feed row — a chapter's model, keyed ``(chapter, facility_key)``.

    A projection (`watermark.site.impact_study`) over the bundle's own assembled feeds — the
    missing-impact-study epic's data spine, computed at export instead of at the frontend
    build. ``facility_key`` is the resolved primary campus (null for a facility-less site's
    site-level study — the frontend matches the pair exactly, so null never wildcards onto a
    campus's rows), or on the rows after those a further live campus (2.30.0, #1837). ``lead_ids`` are the chapter-level curated joins (the annex "residual
    asks" register — distinct from the per-gap joins inside the model).
    """

    model_config = ConfigDict(extra="forbid")

    chapter: str
    facility_key: str | None = None
    lead_ids: list[str] = Field(default_factory=list)
    model: StudyChapterModel
    # The local assessments hosted by this chapter. Omitted when empty: a site with none
    # ships byte-identical rows, and absence is the statement that none applies.
    modules: list[StudyModule] = Field(default_factory=list, exclude_if=lambda v: not v)
    # The chapter's place baseline (2.25.0, #2419). Omitted where no baseline is defined for
    # the chapter, so those rows ship byte-identical. Unlike `modules` it rides a `na` row too:
    # the place has a state whether or not a project is disclosed, which is the point.
    baseline: StudyBaseline | None = Field(default=None, exclude_if=lambda v: v is None)


# --- local-incentives feed (contract 2.20.0; `search_*` 2.21.0) ----------------
IncentiveRegister = Literal["cra", "ez", "tif"]
IncentiveMatchStatus = Literal["matched", "not_found", "not_expected", "outside_register"]


class FiledTaxFigure(BaseModel):
    """One tax figure on an annual report, as the local government filed it.

    ``column`` is the source's own name for the field. It does not define ``cy`` or ``ytd``, so
    neither is spelled out here. ``amount_usd`` is null where the source is blank: a blank is not
    a zero, and no reader may treat it as one.
    """

    model_config = ConfigDict(extra="forbid")

    property: Literal["real", "personal"]
    measure: Literal["paid", "forgone"]
    column: Literal["cy", "ytd", "previous year", "total"]
    amount_usd: int | float | None


class IncentiveAnnualReport(BaseModel):
    """One year's report on an agreement. ``report_year`` is null where the source names none."""

    model_config = ConfigDict(extra="forbid")

    report_year: int | None
    figures: list[FiledTaxFigure]


class LocalIncentiveItem(BaseModel):
    """What the State's register says about one of a site's incentive instruments.

    ``instrument`` is the id (or title) the site's own register uses. ``status`` is a reviewed
    judgement: ``not_found`` is a fact about the register on ``register_data_date`` and never
    evidence that the instrument does not exist or was not filed. The ``search_*`` fields say what
    a miss rests on, and are null on every other status: ``search_area`` was looked up statewide,
    and ``search_text`` in the register's one name column (the company on ``cra`` / ``ez``, the
    project on ``tif``), statewide or, on a ``county`` scope, in ``search_county`` alone.
    ``county_newest_date`` is the latest date on any row placed in that county and
    ``instrument_adopted`` the date the site's own register gives. ``rate_pct`` and ``term_years``
    are the listed real-property terms; the CRA register publishes no rate and the TIF register
    no dollar figure. ``reports`` holds filings, not audits.
    """

    model_config = ConfigDict(extra="forbid")

    instrument: str
    register_kind: IncentiveRegister | None = Field(default=None, serialization_alias="register")
    status: IncentiveMatchStatus
    matched_on: str | None = None
    search_area: str | None = None
    search_text: list[str] | None = None
    search_scope: Literal["statewide", "county"] | None = None
    search_county: str | None = None  # the instrument's county, whatever the scope
    county_newest_date: str | None = None
    instrument_adopted: str | None = None
    register_data_date: str | None = None
    listed_name: str | None = None  # the company or project, as the register prints it
    agreement_number: str | None = None
    listed_date: str | None = None
    rate_pct: int | float | None = None
    term_years: int | float | None = None
    # The first tax year the site's own instrument states for its exemption, with its cite.
    # Null means no instrument on the record states one, which is not a finding that none began.
    exemption_first_tax_year: int | None = None
    exemption_first_tax_year_cite: str | None = None
    reports: list[IncentiveAnnualReport] = Field(default_factory=list)
    source_url: str | None = None
    citation: Citation

    @model_validator(mode="after")
    def _dated(self) -> LocalIncentiveItem:
        if self.status in ("matched", "not_found") and not (
            self.register_kind and self.register_data_date
        ):
            raise ValueError(f"{self.instrument}: {self.status} names its register and data date")
        if self.status == "matched" and not self.matched_on:
            raise ValueError(f"{self.instrument}: a match names what it was matched on")
        if self.status == "not_found" and not (self.search_area or self.search_text):
            raise ValueError(f"{self.instrument}: a miss names what was searched")
        if any(
            (self.status == "not_found") != (where is not None)
            for where in (self.search_scope, self.search_county)
        ):
            raise ValueError(f"{self.instrument}: a miss, and only a miss, names where it searched")
        return self


# --- commitments feed (contract 2.26.0, #2421) ---------------------------------
# A site's commitments ledger as the frontend reads it. The ledger's own models and rules are in
# `watermark.commitments`; these are the published row, with each joined record and what the
# register holds of the instrument written out, so a reader needs no second feed to render one.
CommitmentEvidence = Literal["verified", "reference", "inference", "open"]
CommitmentStanding = Literal["matched", "inference", "open"]


class CommitmentPeriod(BaseModel):
    """The period a promise covers. ``text`` is the instrument's wording; a date is set only
    where the instrument prints one."""

    model_config = ConfigDict(extra="forbid")

    text: str
    due: str | None = None
    start: str | None = None
    end: str | None = None
    recurs: Literal["once", "annual"] = "once"


class CommitmentRecord(BaseModel):
    """One later record joined to a promise. ``quantity`` is a number the source prints and
    ``value`` a reading that is not a number; a list of names carries neither a count nor a
    figure, and no reader may supply one."""

    model_config = ConfigDict(extra="forbid")

    id: str
    what: str
    quantity: int | float | None = None
    value: str | None = None
    unit: str | None = None
    period: str
    evidence: CommitmentEvidence
    source: str  # repo-relative path of the source document
    page: str | None = None
    vintage: str
    note: str | None = None


class CommitmentItem(BaseModel):
    """One promise from a site's commitments ledger, and how it stands against later records.

    ``kind`` separates a ``commitment`` (a term read on an instrument's page, always
    ``verified``) from a ``claim`` (a party's own account, never ``verified``).
    ``instrument_held`` says what the record holds of that instrument (an executed copy, an
    unexecuted form, a bill as introduced): a commitment read off an unsigned form is a term of
    the form. ``standing`` is the comparison's, not the promise's. The three ``*_matches`` flags
    are null on an ``open`` row and stated on every other. Nothing here says a covenant was kept
    or broken.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    kind: Literal["commitment", "claim"]
    party: str
    owed_to: str | None = None
    promise: str
    quantity: int | float | None = None
    unit: str
    place: str
    period: CommitmentPeriod
    evidence: CommitmentEvidence
    instrument: str  # the id the site's own register uses
    instrument_kind: str | None = None  # the register's own word for it, e.g. taxpayer_agreement
    instrument_held: str | None = None
    instrument_held_note: str | None = None
    source: str  # repo-relative path of the source document
    page: str | None = None
    standing: CommitmentStanding
    unit_matches: bool | None = None
    geography_matches: bool | None = None
    period_matches: bool | None = None
    basis: str
    holder: str | None = None
    records: list[CommitmentRecord] = Field(default_factory=list)
    note: str | None = None
    as_of: str
    ledger: str  # repo-relative path of the reviewed ledger file the row is from

    @model_validator(mode="after")
    def _standing_is_carried_by_the_row(self) -> CommitmentItem:
        flags = (self.unit_matches, self.geography_matches, self.period_matches)
        if self.standing == "open":
            if self.records or not self.holder or any(f is not None for f in flags):
                raise ValueError(f"{self.id}: an open row joins no record and names its holder")
        elif not self.records or any(f is None for f in flags):
            raise ValueError(
                f"{self.id}: a {self.standing} row joins a record and states its flags"
            )
        elif (self.standing == "matched") != all(flags):
            raise ValueError(f"{self.id}: matched means unit, geography and period all match")
        if (self.kind == "commitment") != (self.evidence == "verified"):
            raise ValueError(f"{self.id}: a commitment is verified and a claim never is")
        return self


# --- corpus-index feed (issue #1573, epic #1560 workstream C) ------------------
# One row per node of the yidam corpus mirror (`watermark.site.corpus_mirror`): the at-a-glance map
# of the whole corpus. `kind` is the BOSC display kind (site/entity/person/concept/hypothesis/lead/
# open-question/relation) refined from the node's `class` + meta — the yidam `class` alone folds
# entities, people, and the site anchor all into `artifact`, so the finer `kind` is what a reader
# scans by. Ports the columns of `yidam corpus-index` (class, label, links-out, lines) and adds the
# in-degree and freshness the issue calls for.
CorpusNodeKind = Literal[
    "site",
    "entity",
    "person",
    "concept",
    "hypothesis",
    "lead",
    "open-question",
    "relation",
    # One committed extraction (#2134) — the corpus the other kinds are derived FROM.
    "record",
    "node",
]


class CorpusNodeItem(BaseModel):
    """One node of the corpus mirror — a browsable row for the wiki node-index page.

    The `corpus-index` feed is a **post-pass projection** (`watermark.site.corpus_index`), not a new
    extraction: it re-reads the just-built :class:`~watermark.site.corpus_mirror.Mirror` (which is
    itself a projection of the committed corpus) into a flat, sortable table. `node_class` is the
    yidam class (`artifact`/`concept`/`hypothesis`/`question`/`relation`); `kind` is the finer BOSC
    display kind derived from the node's meta. `links_out` is the node's own outgoing-edge count and
    `links_in` the number of other nodes that point at it (both resolved within the mirror). `lines`
    replicates the serialized node's line count exactly as `yidam corpus-index` reports it. `updated`
    is the newest commit date (ISO-8601 date) over the committed source file(s) the node derives from
    — null for an aggregated or code-derived node with no single backing file (never fabricated).
    """

    model_config = ConfigDict(extra="forbid")

    id: str  # the yidam node id — `<class>/<name>`
    node_class: (
        str  # the yidam class — artifact | concept | hypothesis | question | record | relation
    )
    kind: CorpusNodeKind  # the BOSC display kind refined from meta
    label: str
    scope: str | None = None  # "site" | "network" (from the node's meta.scope), when known
    links_out: int  # outgoing edges (this node → others)
    links_in: int  # incoming edges (others → this node), resolved within the mirror
    lines: int  # serialized-node line count (parity with `yidam corpus-index`)
    updated: str | None = None  # ISO date of the newest commit touching the node's source(s)


# --- corpus-nodes retrieval feed (issue #1575, epic #1560 workstream D2) -------
# The searchable substrate behind the wiki "ask this concept" affordance: the same yidam mirror the
# `corpus-index` map projects, but carrying each node's *searchable text* + evidence tag + 1-hop
# adjacency, so a concept page can run client-side lexical retrieval scoped to its own corpus
# neighborhood (offline, no server — the D3 spike's verdict, #1576). A retrieval index, not a
# browsable table: a post-pass over the `Mirror` (`watermark.site.corpus_nodes`), never re-extracted.
class CorpusRetrievalNodeItem(BaseModel):
    """One corpus-mirror node as a client-side retrieval unit.

    `text` is the one canonical `node_text` derivation the semantic index also embeds
    (`watermark.site.corpus_mirror.node_text`) — label · description · class · salient meta — so the
    lexical (`corpus-nodes`) and vector (`yidam_index`) surfaces tokenize the *same* content and never
    drift. `kind` is the same BOSC display kind as `corpus-index`. `evidence` is the node's claim tag
    when it carries one (`[open]` leads/questions, `[inference]` readings) and null otherwise — a
    structural node (a concept, a resolved entity) asserts no evidence tag, so the evidence palette is
    never spent on it. `ref` is the node's wiki page key — the concept slug for a `concept` node
    (its slug↔node join key + route param), null for kinds without a dedicated page today.
    `neighbors` is the node's undirected 1-hop adjacency (out-links plus in-links, resolved within
    the mirror), the graph the frontend walks to build a concept's neighborhood.
    """

    model_config = ConfigDict(extra="forbid")

    id: str  # the yidam node id — `<class>/<name>`
    kind: CorpusNodeKind  # the BOSC display kind (same mapping as `corpus-index`)
    label: str
    text: str  # searchable blob — the canonical `node_text` (reconciled with the vector index)
    evidence: FactStatus | None = None  # the node's claim tag when it bears one, else null
    ref: str | None = None  # wiki page key — concept slug today (slug↔node join), else null
    neighbors: list[str] = []  # undirected 1-hop neighbor ids, for neighborhood scoping


# --- contacts feed ------------------------------------------------------------
# The kinds of human contact point a site carries. `petitioner` and `organizer` are the ones the
# petition-connect + bulletin surfaces route to; `official`/`group`/`outlet` round out the directory.
ContactKind = Literal["petitioner", "organizer", "official", "group", "outlet"]


class ContactLink(BaseModel):
    """One *public* way to reach or read about a contact — a petition page, website, or social.

    Public routing only: private hand-off addresses (where a petition-connect is delivered) never
    enter the bundle; they live server-side (Phase 2). A bare label + URL, no provenance of its own
    (the parent :class:`ContactItem` carries the ``source``).
    """

    model_config = ConfigDict(extra="forbid")

    label: str  # short human label ("petition", "website", "Facebook")
    # Validated http(s) URL: malformed or non-http(s) values (e.g. `javascript:`) are rejected at
    # load time, so a curated link can never reach the frontend as an unsafe `href`. Serializes to a
    # plain string in the bundle (`model_dump(mode="json")`), so the feed's wire shape is unchanged.
    url: HttpUrl


class ContactItem(BaseModel):
    """One curated site-level contact point — a petitioner, organizer, official, group, or outlet.

    The per-site directory a reader can act on: read from `data/site/contacts.yaml` (slug-scoped),
    so a sibling site carries its own contacts, not Lima's (mirrors `leads`, #796). Every contact
    names a real committed ``source`` — no fabricated people, per the data-discipline rules — and
    exposes only *public* routing via ``links``; private hand-off addresses stay server-side.
    """

    model_config = ConfigDict(extra="forbid")

    id: str  # stable local id (kebab slug), the catalog handle's local_id
    kind: ContactKind
    name: str
    org: str | None = None  # affiliated organization, when distinct from the name
    role: str | None = None  # title / relationship ("lead organizer", "county commissioner")
    summary: str  # what they work on / the cause — one honest sentence
    links: list[ContactLink] = Field(default_factory=list)
    place: str | None = None  # where they're based, when documented
    source: str  # the real citation — where this contact is documented
    tags: list[str] = Field(default_factory=list)
    issue: int | None = None  # a linked tracking issue, when one exists


# --- concepts feed (issue #68) ------------------------------------------------
class ConceptItem(BaseModel):
    """One glossary concept from the wiki concept store (``data/concepts/*.md``).

    The lightweight peer of a person profile: a frontmatter header (identity +
    cross-links) plus a hand-written markdown body. ``related`` holds the slugs of
    sibling concepts; the frontend additionally resolves inline ``[[wiki links]]``
    in the body against the concepts, entities, and people feeds.
    """

    model_config = ConfigDict(extra="forbid")

    slug: str  # the stable concept id (file stem)
    title: str
    kind: str = "concept"  # concept | term | method
    aliases: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    summary: str = ""
    related: list[str] = Field(default_factory=list)  # sibling concept slugs
    body: str = ""


# --- data catalog feed (epic #631, Phase 3 / #659) ----------------------------
class CatalogStorageFile(BaseModel):
    """One committed file belonging to a catalogued dataset (a published storage row)."""

    model_config = ConfigDict(extra="forbid")

    relpath: str  # relative to data/, ``{site}`` template kept verbatim for slug-scoped sets
    media_type: str
    lfs: bool = False


class CatalogObserved(BaseModel):
    """The reconcile snapshot's observed half for a dataset (``data/catalog/_observed.yaml``).

    Scoped to the bundle's own site: for a ``slug-scoped`` dataset this is
    ``entries.<id>.sites.<slug>``, and a site holding no copy gets a zeroed ``exists: false``
    record rather than a sibling's bytes (#2066). See :class:`CatalogNetworkObserved` for the
    network figure the reference build additionally carries.
    """

    model_config = ConfigDict(extra="forbid")

    exists: bool
    sha256: str | None = None
    size_bytes: int = 0
    lfs_materialized: bool = True
    file_count: int = 0
    stale: bool = False
    asof: str | None = None
    # Where this copy stands against its own clock (2.19.0, #2420). `stale: false` could not
    # tell "checked and current" from "on a clock, undated" or "on no clock at all", and a reader
    # showed all three as fresh. `None` = no verdict (an absent copy, or a snapshot written before
    # the field); render that as unknown, never as current.
    standing: Literal["current", "overdue", "undated", "uncheckable"] | None = None


class CatalogNetworkObserved(BaseModel):
    """How widely a ``slug-scoped`` dataset is held **across the network** (#2066).

    Only the reference build carries this, and only for a slug-scoped dataset: it is the one
    figure the network-global ``/about/catalog`` page needs that a single site's record cannot
    give it. Deliberately *membership* rather than the old sha/size/file-count aggregate — a
    checksum over eleven sites' concatenated files answers no question anyone has, and moved on
    every re-pull of any site, which is what kept every committed bundle permanently drifted.
    """

    model_config = ConfigDict(extra="forbid")

    sites_present: int  # registered sites holding their own copy of this dataset
    sites_total: int  # registered sites in `watermark.sites.SITES`


class CatalogItem(BaseModel):
    """One dataset in the published data catalog — the bundle projection of a ``CatalogEntry``.

    The presentation peer of :class:`watermark.catalog.CatalogEntry`: the declared facts (producer,
    license, access tier, refresh, the per-site ``site_scope`` axis, storage) joined to the
    observed snapshot (:class:`CatalogObserved`). ``citation`` carries the producer as the
    bundle's shared provenance shape so the catalog speaks the same language as every other feed.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    scope: str  # documents | extracted | reference | derived | bundle | people | hypotheses | poi
    collection: str  # the first dir under the scope (e.g. "echo"), or the scope when flat
    status: str  # needs-review | reviewed | deprecated
    producer_kind: str  # connector | derived | vendored | manual | extracted
    command: str | None = None  # the `watermark <cmd>` regenerator
    connector_ref: str | None = None
    source: str  # human upstream label
    external_url: str | None = None
    license: str | None = None
    access_tier: str  # public | keyed | throttled
    site_scope: str  # lima-legacy | slug-scoped | basin-shared
    # Whether the dataset is this site's own (2.23.0). False only on the reference build, which
    # carries the whole catalog as the network host: a row there for another site's parcel layer
    # or another basin's dischargers is in the feed and is not one of Lima's sources. Decided by
    # `watermark.catalog.sites.owner_matches`, so the frontend does not re-derive ownership.
    own: bool = True
    cadence: str  # daily | weekly | monthly | quarterly | annual | on-demand | static
    ttl_days: int | None = None
    # The DECLARED pull date: typed into the catalog entry, one value for every site that holds
    # the dataset. It is what the standing is measured against, and it is not this site's own.
    last_refreshed: str | None = None
    # THIS SITE's copy: the date (YYYY-MM-DD) of the newest commit that changed any of its files
    # (2.23.0, #2420). Read from git, so nobody typed it. A floor, not a check date: a pull that
    # returned identical bytes leaves no commit. `None` when git has no answer (an uncommitted
    # file, a site holding no copy, a shallow clone); render that as no date, never as today.
    last_changed: str | None = None
    last_checked: str | None = None
    tags: list[str] = Field(default_factory=list)
    storage: list[CatalogStorageFile] = Field(default_factory=list)
    # THIS SITE's observation (#2066). For a `slug-scoped` dataset that is the site's own file,
    # not the network-wide aggregate it used to be; None until `watermark catalog reconcile` runs.
    observed: CatalogObserved | None = None
    # Reference build only, slug-scoped only: how many sites hold this dataset (see the class).
    observed_network: CatalogNetworkObserved | None = None
    citation: Citation


# --- typed GeoJSON feeds (issue #61) ------------------------------------------
class GeoProperties(BaseModel):
    """Layer metadata carried on every feature (extra popup fields allowed)."""

    model_config = ConfigDict(extra="allow")

    layer: str
    label: str | None = None
    color: str | None = None  # the legend swatch the renderer uses
    role: str | None = None  # geometry role: area | line | point


class GeoFeature(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any]  # WGS84 verbatim, display-only (no reprojection)
    properties: GeoProperties


class GeoFeatureCollection(BaseModel):
    """One typed GeoJSON layer feed for DeckGL (a valid FeatureCollection + ``feed``)."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["FeatureCollection"] = "FeatureCollection"
    feed: str  # the feed/layer name (campus, jsmc, corridor, femaflood, rsei, ...)
    meta: dict[str, Any] = Field(default_factory=dict)
    features: list[GeoFeature] = Field(default_factory=list)


# --- ask-embeddings feed (issue #329) -----------------------------------------
class AskEmbeddingEntry(BaseModel):
    """One precomputed all-MiniLM-L6-v2 embedding for an ask-index unit (#329).

    Stored in the bundle as ``ask-embeddings.json`` and served as a static asset
    so the /api/ask Worker can embed the query at runtime and compute cosine
    similarity without an additional Python/Node dependency.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    """Stable id matching the corresponding AskUnit, ``{feed}:{local_id}``."""
    embedding: list[float]
    """384-dimensional L2-normalised float vector (all-MiniLM-L6-v2)."""


# --- passages feed (issue #1589, epic #1579 Phase 3) --------------------------
PassageMethod = Literal["pdf_text", "ocr", "pdf_text_damaged"]
"""Which read produced a :class:`PassageItem`'s text (#1966).

``pdf_text`` — the embedded text layer. ``ocr`` — this platform's read of the rendered page, used
where that text layer was broken. ``pdf_text_damaged`` — the text layer was broken *and* OCR could
not replace it (a page pdfium renders blank), so what survives is the readable remainder with the
undecodable bytes dropped: searchable as a locator, never quotable, and a standing lead for a
better copy of that source."""


class PassageItem(BaseModel):
    """One page-level passage from a *published* source PDF — a page-cited excerpt (#1589).

    The unit the ``search_passages`` MCP tool returns instead of a whole extracted record: one
    relevant permit page shouldn't require pulling the full extraction. Scoped to the default-deny
    public-publish allowlist (#280) so no non-published source text ever ships in the bundle.

    ``document_id`` is the source document's ``DocumentItem.rel`` (path relative to
    ``data/documents``) — the join key to the ``documents`` feed and ``get_document``. ``text`` is
    normally the pypdf text-layer extraction verbatim; for a scanned document it is garbled OCR (per
    the root CLAUDE.md, never trust its digits), so treat it as a **locator** for the cited page, not
    a transcription. Image-only pages (no text layer) carry no excerpt and are omitted from the feed.

    ``method`` says which read produced ``text`` (#1966). It is ``ocr`` for a page whose *text layer*
    was unusable — a source PDF with a broken ``ToUnicode`` CMap decodes to raw glyph indices, so the
    whole page is re-read from the rendered image instead — and ``pdf_text_damaged`` where that
    re-read was impossible too. A consumer that cares about the distinction (an exact-string cite,
    say) can tell the reads apart without guessing. ``text`` never carries a C0 control byte
    whatever the method: an undecodable byte is dropped rather than shipped.
    """

    model_config = ConfigDict(extra="forbid")

    id: str  # stable passage id — ``{document_id}#p{page}``
    document_id: str  # DocumentItem.rel — path relative to data/documents (the join key)
    collection: str  # first path segment of document_id (e.g. "oepa") — the collection axis
    title: str  # the source document's catalog name, for display
    page: int  # 1-indexed printed page number (matches DocumentEntry provenance)
    # Sub-page heading when known; page chunks carry none today. Required-but-nullable (the builder
    # always emits it, `null` for unknown) so the feed contract matches the web `PassageRow` shape.
    section: str | None
    text: str  # the page's extracted text (capped), verbatim
    # How `text` was read. Defaulted (not required) so a pre-1.54 committed passages.ndjson still
    # loads; the builder always sets it explicitly, so the emitted feed always carries the key.
    method: PassageMethod = "pdf_text"


class PassageEmbeddingEntry(BaseModel):
    """One precomputed all-MiniLM-L6-v2 embedding for a :class:`PassageItem` (#1589).

    The passage-level peer of :class:`AskEmbeddingEntry`: stored as ``passage-embeddings.json`` and
    served as a static asset so the ``search_passages`` Worker can embed the query at runtime (the
    same 384-dim space) and compute cosine similarity for the hybrid BM25+vector rank. Absent
    entries degrade the tool to BM25-only, so a partial index is fine.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    """Stable id matching the corresponding :class:`PassageItem`, ``{document_id}#p{page}``."""
    embedding: list[float]
    """384-dimensional L2-normalised float vector (all-MiniLM-L6-v2)."""


# --- hydrated catalog index feed (epic #1090 / #1093) -------------------------
# The closed catalog kind set — the shared vocabulary of both tiers. The Python builder emits only
# the feed-backed kinds; the Astro overlay (`web/packages/core/src/catalog.ts`) adds the web-only ones
# (teardown/doc/chapter/figure). Typing `kind` as this Literal makes the generated
# `catalog-index.schema.json` carry a `kind` enum, which the frontend parity-tests against so the
# two tiers' kind sets can't silently drift (`watermark.site.catalog_index.CATALOG_KINDS`).
CatalogKind = Literal[
    "record",
    "timeline",
    "entity",
    "person",
    "place",
    "meeting",
    "exhibit",
    "concept",
    "lead",
    "contact",
    "dataset",
    "teardown",
    "doc",
    "chapter",
    "figure",
]


class CatalogAtom(BaseModel):
    """One addressable, "grabbable" atom in the hydrated catalog (#1093).

    A *pointer*, not a copy: ``feed`` + ``local_id`` name the live bundle row this handle
    resolves against at render time, so a user Story can cite a record without ever forking it
    (chain of custody). ``handle`` is the canonical address ``<kind>:<site>:<local_id>``, where
    ``local_id`` reuses the source feed's **existing** stable key (``rel``/``key``/``slug``/
    ``id``/``ref``) — no new ids are minted.
    """

    model_config = ConfigDict(extra="forbid")

    handle: str  # canonical address: <kind>:<site>:<local_id>
    kind: CatalogKind  # one of the closed catalog kinds (record, entity, timeline, meeting, ...)
    site: str  # the network-site slug this atom belongs to
    local_id: str  # the source feed's existing stable key
    title: str  # human-readable label for the grab UI
    feed: str  # the source feed name this atom resolves into (pointer, not copy)


class CatalogIndex(BaseModel):
    """The hydrated catalog — the addressable atom index the Story write/read paths consume (#1093).

    Emitted as an object feed carrying two version stamps: ``catalog_version`` (a content hash over
    the atom set, so #1099 can detect when a user Story's handles may have drifted) and the source
    ``contract_version``. The Python tier emits the feed-backed kinds here; the Astro build overlays
    the web-only kinds (``teardown``/``doc``/``chapter``/``figure``) at render time, so the resolver
    sees one merged catalog.
    """

    model_config = ConfigDict(extra="forbid")

    site: str
    catalog_version: str  # sha256 over the sorted atom handles — stable across identical corpora
    contract_version: str  # the bundle contract these atoms were indexed under
    atoms: list[CatalogAtom] = Field(default_factory=list)


# --- air dispersion field (GPU field/flow viz, epic #1237 / #1232) ------------------------
# A gridded AERMOD concentration surface for one pollutant — the deck.gl FieldLayer reads it
# (epic #1237). Distinct from the `air-dispersion` NAAQS *screen* feed (peak-vs-standard, per
# period): this is the full receptor grid reshaped into per-period `values[]` arrays plus the
# model-grid→lon/lat `geo_ref` the frontend georeferences the field with.


class DispersionGrid(BaseModel):
    """The receptor-grid geometry in AERMOD model metres (source at the origin, X=east, Y=north).

    ``x0_m``/``y0_m`` are the SW corner; ``nx``/``ny`` the counts; ``dx_m``/``dy_m`` the spacing.
    A period's ``values[]`` is row-major over this grid — ``values[iy * nx + ix]`` — so the
    frontend can index it without carrying per-cell coordinates.
    """

    model_config = ConfigDict(extra="forbid")

    nx: int = Field(ge=1)
    ny: int = Field(ge=1)
    dx_m: float = Field(gt=0)
    dy_m: float = Field(gt=0)
    x0_m: float  # SW-corner easting, relative to the source at (0, 0)
    y0_m: float  # SW-corner northing


class DispersionGeoRef(BaseModel):
    """The model grid's WGS84 corner box — how the frontend places the field on the map.

    The source sits at ``(source_lon, source_lat)``; ``sw``/``ne`` bound the axis-aligned grid
    (a deck.gl ``[west, south, east, north]`` box). Derived by a local flat-earth projection of
    the metre grid about the source, so it inherits the field's ``assumption`` provenance.
    """

    model_config = ConfigDict(extra="forbid")

    crs: str = "WGS84 (EPSG:4326)"
    source_lon: float
    source_lat: float
    sw_lon: float
    sw_lat: float
    ne_lon: float
    ne_lat: float


class DispersionPeriodField(BaseModel):
    """One averaging period's gridded concentration surface + its NAAQS reference line."""

    model_config = ConfigDict(extra="forbid")

    averaging_period: str  # the AERMOD AVE token: "1", "8", "24", "ANNUAL", ...
    residential_values: list[float] = Field(
        default_factory=list
    )  # discrete run, in residential.points order
    # Exact on-property grid samples for display only, never used in ambient statistics.
    onsite: list[tuple[int, float]] = Field(default_factory=list)
    boundary_values: list[float | None] = Field(default_factory=list)  # in boundary_m order
    values: list[float | None] = Field(default_factory=list)  # µg/m³, row-major; null = no receptor
    max_conc_ug_m3: float | None = None  # peak over the grid, when receptors are present
    naaqs_ug_m3: float | None = None  # the standard for this (pollutant, period), when one exists
    # peak > standard (screening only — a flag, not a violation). Tri-state, like the screen's
    # ``any_naaqs_exceeded``: ``None`` when there is no peak or no standard to compare, so a
    # field nothing was modeled for never reads "not over".
    exceeds_naaqs: bool | None = None


class HallField(BaseModel):
    """An independent AERMOD sensitivity run on the parent field's grid and met pair."""

    model_config = ConfigDict(extra="forbid")
    halls: tuple[str, ...]
    hub_id: str
    sources_m: list[tuple[float, float]]  # hub proxy last
    source_ids: list[str]
    assumptions: list[str]
    fleet_emission_g_s: float
    residential_run: DispersionRun | None = None
    run: DispersionRun | None
    periods: list[DispersionPeriodField]
    screens: list[ConcentrationScreen]
    provenance: Literal["assumption"] = "assumption"


class ScheduledField(BaseModel):
    """An independent hourly scenario sharing only geography with the continuous field."""

    model_config = ConfigDict(extra="forbid")
    schedule: str
    weather: OutageWeather | None = None
    basis: str
    year: int
    run: DispersionRun | None
    residential_run: DispersionRun | None
    periods: list[DispersionPeriodField]
    screens: list[ConcentrationScreen]
    layouts: list[HallField]


class DispersionField(BaseModel):
    """A gridded AERMOD dispersion surface for one pollutant — the #1232 deliverable.

    ``provenance`` is fixed to ``assumption``: the Lima permit redacts the genset stack geometry
    as CBI, so every modeled concentration inherits that assumed input and the frontend must
    render it ``[inference]``, never ``[verified]``. ``available`` is False (with empty ``values``)
    when the AERMOD binary/met is absent — the grid geometry, ``geo_ref`` and NAAQS lines still
    resolve, but no concentration is fabricated (the same honest degrade as ``air-dispersion``).
    """

    model_config = ConfigDict(extra="forbid")

    site: str
    pollutant: str
    unit: str = "ug/m3"
    provenance: Literal["assumption"] = (
        "assumption"  # CBI-redacted stack ⇒ [inference], not [verified]
    )
    available: bool = False
    grid: DispersionGrid
    geo_ref: DispersionGeoRef
    periods: list[DispersionPeriodField] = Field(default_factory=list)
    sources_m: list[tuple[float, float]] = Field(default_factory=list)
    screens: list[ConcentrationScreen] = Field(default_factory=list)
    boundary_m: list[tuple[float, float]] = Field(default_factory=list)
    residential: ResidentialInventory | None = None
    residential_run: DispersionRun | None = None
    layouts: list[HallField] = Field(default_factory=list)
    schedules: list[ScheduledField] = Field(default_factory=list)
    wind: list[tuple[float, float] | None] = Field(default_factory=list)
    placement: PlacementExperiment | None = None
    windows: list[WindowRun] = Field(default_factory=list)
    stack_is_assumption: bool = True
    engine_version: str = ""
    caveats: list[str] = Field(default_factory=list)
    note: str = ""

    @classmethod
    def from_receptors(
        cls,
        *,
        site: str,
        pollutant: str,
        grid: DispersionGrid,
        geo_ref: DispersionGeoRef,
        period_receptors: dict[str, list[tuple[float, float, float]]],
        naaqs: dict[str, float | None],
        available: bool,
        unit: str = "ug/m3",
        stack_is_assumption: bool = True,
        engine_version: str = "",
        caveats: list[str] | None = None,
        note: str = "",
    ) -> DispersionField:
        """Reshape per-period ``(x_m, y_m, conc)`` receptors onto ``grid`` → a ``DispersionField``.

        Each period in ``period_receptors`` becomes a :class:`DispersionPeriodField` whose
        ``values[]`` is the row-major grid (null where no receptor landed — e.g. the source cell).
        ``naaqs`` supplies the per-period standard (µg/m³, or ``None`` where none is defined). An
        empty ``period_receptors`` (the binary/met-absent degrade) yields periods with empty
        ``values`` — the geometry is real, nothing is invented.
        """
        cells = grid.nx * grid.ny
        periods: list[DispersionPeriodField] = []
        for ave in period_receptors:
            recs = period_receptors[ave]
            values: list[float | None] = [None] * cells if recs else []
            peak: float | None = None
            for x_m, y_m, conc in recs:
                ix = round((x_m - grid.x0_m) / grid.dx_m)
                iy = round((y_m - grid.y0_m) / grid.dy_m)
                if 0 <= ix < grid.nx and 0 <= iy < grid.ny:
                    values[iy * grid.nx + ix] = conc
                    peak = conc if peak is None else max(peak, conc)
            std = naaqs.get(ave)
            periods.append(
                DispersionPeriodField(
                    averaging_period=ave,
                    values=values,
                    max_conc_ug_m3=peak,
                    naaqs_ug_m3=std,
                    exceeds_naaqs=(peak > std if std is not None and peak is not None else None),
                )
            )
        return cls(
            site=site,
            pollutant=pollutant,
            unit=unit,
            available=available,
            grid=grid,
            geo_ref=geo_ref,
            periods=periods,
            stack_is_assumption=stack_is_assumption,
            engine_version=engine_version,
            caveats=caveats or [],
            note=note,
        )


# --- reach-network centerlines (GPU flow viz, epic #1237 / #1235) --------------------------
# The real river-centerline geometry the deck.gl FlowLayer advects particles over. The model
# reaches (network.yaml / reaches.yaml) carry no coordinates, so this is verbatim NHDPlus via
# USGS NLDI (watermark.hydrology.reach_geometry), committed under data/reference/hydrology/reaches/.
# Keyed by `node_id`, so the frontend joins each reach's flow magnitude (from routed-hydrograph)
# and deficit state (from hydrology-scenarios) without re-carrying those numbers here.


class ReachLine(BaseModel):
    """One reach node's river centerline — a downstream-oriented (lon, lat) polyline."""

    model_config = ConfigDict(extra="forbid")

    node_id: str  # the network.yaml node id (join key)
    name: str
    receiving_water: str | None = None
    downstream: str | None = None  # the node this reach drains into (None at the outlet)
    length_km: float
    coordinates: list[tuple[float, float]]  # (lon, lat), ordered head → downstream


class ReachNetwork(BaseModel):
    """The reach network's river-centerline geometry for the FlowLayer viz (#1235)."""

    model_config = ConfigDict(extra="forbid")

    site: str
    crs: str = "WGS84 (EPSG:4326)"
    reaches: list[ReachLine] = Field(default_factory=list)
    note: str = ""
    caveats: list[str] = Field(default_factory=list)


# --- water seasonal evaporation / net-atmospheric-withdrawal field (epic #1237 / #1236) ----
# The seasonal climograph the deck.gl FieldLayer renders as a cartesian month-axis strip (Phase-2
# water). The field scalar is net atmospheric withdrawal (reference ET0 - precip, mm/day) from the
# cited NASA POWER normals + FAO-56 ET0; the deficit boundary (net=0) is the load-bearing threshold
# isopleth. Distinct from `hydrology-scenarios` (the annual water balance): this is the month-by-
# month seasonal read `watermark.hydrology.scenario.evaluate_seasonal` produces.


class SeasonalMonthCell(BaseModel):
    """One month of the seasonal climograph: the climate drivers + the low-flow screen.

    ``net_atmospheric_mm_day`` (ET0 - precip) is the field scalar the FieldLayer ramps; a positive
    value is a growing-season deficit (ET exceeds precipitation, so no rainfall buffer).
    ``multiple`` is the draw read against ``low_flow_cfs`` (the cited seasonal floor — 30Q10 summer
    in the growing season, else the annual 7Q10); it rests on the *modeled* buildout draw, so the
    frontend renders it ``[inference]``, never a measured withdrawal.
    """

    model_config = ConfigDict(extra="forbid")

    month: str  # JAN..DEC
    growing_season: bool  # ET0 > precip this month
    et0_mm_day: float
    precip_mm_day: float
    net_atmospheric_mm_day: float  # ET0 - precip — the field scalar
    low_flow_cfs: float  # the cited design low flow applied this month
    low_flow_basis: str  # "30Q10 summer" | "7Q10 annual"
    consumptive_cfs: float  # this month's net consumptive draw (month-varying for hybrid)
    multiple: float | None  # draw / low_flow (None when the floor is 0)


class SeasonalField(BaseModel):
    """The seasonal evaporation / net-atmospheric-withdrawal climograph — the #1236 deliverable.

    A month-axis climograph the deck.gl FieldLayer renders as a cartesian strip (epic #1237, Phase
    2). The field scalar is net atmospheric withdrawal (reference ET0 - precip, mm/day): a one-hue
    bone->forest->ink ramp, with the deficit boundary (net=0) as the threshold isopleth — the
    growing-season edge, where ET starts to exceed precipitation. ``provenance`` is fixed to
    ``reference``: the climograph is the cited NASA POWER normals + FAO-56 ET0. The per-month
    ``multiple`` overlays the *modeled* buildout consumptive draw against the cited seasonal low
    flow, so that read is ``[inference]`` — surfaced in the SSR table/probe, never baked into the
    mm/day raster scalar. ``available`` is False (empty ``months``) when the climate/ET inputs or
    the buildout scenario are absent — the thresholds still resolve, nothing is fabricated.
    """

    model_config = ConfigDict(extra="forbid")

    site: str
    scenario: str
    cooling_model: str | None = None
    unit: str = "mm/day"  # the field scalar's unit (net atmospheric withdrawal)
    # The climograph is cited climate normals; the per-month `multiple` alone is [inference].
    provenance: Literal["reference"] = "reference"
    available: bool = False
    consumptive_cfs: float | None = None  # the headline draw screened (cfs)
    annual_7q10_cfs: float | None = None
    summer_30q10_cfs: float | None = None
    one_q10_cfs: float | None = None  # absolute design low flow (often 0)
    annual_multiple: float | None = None  # draw / annual 7Q10
    summer_multiple: float | None = None  # draw / summer 30Q10 — the seasonal headline
    growing_season_months: list[str] = Field(default_factory=list)
    months: list[SeasonalMonthCell] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
    note: str = ""


# --- manifest ------------------------------------------------------------------
FeedKind = Literal["collection", "object", "geojson"]


class FeedRef(BaseModel):
    """One entry in the manifest's feed index — what it is and how to read it."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    name: str
    path: str  # relative to the bundle root, e.g. "feeds/records.json"
    media_type: str  # application/json | application/geo+json | application/x-ndjson
    schema_ref: str = Field(serialization_alias="schema", validation_alias="schema")
    kind: FeedKind
    count: int  # rows (collection), features (geojson), or 1 (object)


ExportFormat = Literal["turtle", "jsonld", "graphml"]


class ExportRef(BaseModel):
    """One entry in the manifest's graph-**exports** index (#1574) — a downloadable serialization
    of the corpus mirror (:mod:`watermark.site.graph_exports`), not a typed feed.

    Distinct from :class:`FeedRef`: an export is an interchange artifact (RDF / GraphML) for
    external graph tools, keyed by ``format`` rather than storage ``kind``, carrying the graph's
    node/edge counts. The wiki graph page reads this list to render the download links.
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    path: str  # relative to the bundle root, e.g. "exports/corpus.ttl"
    media_type: str  # text/turtle | application/ld+json | application/graphml+xml
    format: ExportFormat
    node_count: int  # mirror nodes serialized
    edge_count: int  # resolved (non-dangling) links serialized


class DomainReadiness(BaseModel):
    """Per-domain activation state (#1220): each of the five domains is ``absent|seeded|live``.

    Computed at export from feed counts + the ``SiteProfile`` by :mod:`watermark.site.readiness`
    (the SSOT for the predicates); this is only the wire shape. The ``State``/``Domain``
    vocabulary lives there so the schema and the computation can never drift.
    """

    model_config = ConfigDict(extra="forbid")

    backdrop: State
    facility: State
    places: State
    record: State
    # `story` until #1971 (epic #1968). The rename is the point: the old domain's signal was
    # "did a human author a walk over this record," which is why it read `absent` for a site with
    # three merged investigations and `live` for a walk nobody could open. `inquiry` reads the
    # site's own `impact-study` verdicts instead — whether the study ANSWERS.
    inquiry: State


class SiteReadiness(BaseModel):
    """The manifest's standing **readiness** block (#1220 / #1222): the per-domain states plus
    the tier :func:`watermark.site.readiness.site_tier` derives from them.

    Recomputed at every ``watermark export``, so it rises when a source lands and falls when one
    dries up — a standing property, not an onboard-time snapshot. The frontend
    (``web/packages/core/src/readiness.ts``) reads this instead of re-deriving section gating from raw
    feed counts (#1223).
    """

    model_config = ConfigDict(extra="forbid")

    tier: Tier
    domains: DomainReadiness


class Manifest(BaseModel):
    """The bundle index: version, provenance of the generation, and the feed list."""

    model_config = ConfigDict(extra="forbid")

    site: str  # the network-site slug this bundle is for (#762) — so a bundle self-identifies
    bundle_version: str  # the data generation's version (bumped on every export)
    contract_version: str  # the schema/contract version these feeds conform to
    generated_at: str  # ISO-8601 UTC
    feed_count: int
    row_total: int  # sum of feed counts — a quick internal-consistency check
    readiness: SiteReadiness  # standing domain-activation readiness (#1220) — tier + per-domain
    # The primary facility's lifecycle status + facility count (#1628) — the per-slug source the
    # frontend badge reads. Optional so a pre-1.31 bundle (or a facility-less site) degrades to
    # `investigation` rather than crashing.
    facility: FacilitySummary | None = None
    feeds: list[FeedRef] = Field(default_factory=list)
    # Downloadable graph exports of the corpus mirror (#1574) — RDF/GraphML interchange artifacts,
    # present on a canonical `watermark export` (absent for a redirected/test bundle). Optional so a
    # pre-1.28 bundle without the block still validates.
    exports: list[ExportRef] = Field(default_factory=list)
