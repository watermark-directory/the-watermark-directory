/**
 * TypeScript shapes for the bundle feed rows this app consumes. These mirror the
 * Pydantic models in `bosc.site.feeds`; they're intentionally partial — only the
 * fields the frontend reads are typed. The committed `schemas/*.schema.json` are
 * the authoritative contract (schema validation is issue #62).
 */
import type { FeatureCollection, Geometry } from "geojson";

export type Confidence = "high" | "medium" | "low";

/** Where a value came from (`bosc.provenance.SourceKind`) — the closed vocabulary the evidence
 *  discipline keys on: `document`/`connector` are `[verified]`, the rest are asserted. */
export type SourceKind = "document" | "connector" | "reference" | "assumption" | "derived";

/** Shared provenance (`bosc.site.feeds.Citation`). `page` is the 1-based FIRST page the claim
 *  was read from and `pages` the whole span (ascending, set only when a read covered more than
 *  one page, and kept as a list because a read is often non-contiguous). Both are populated only
 *  where the source genuinely carries them — never invented. */
export interface Citation {
  source?: string | null;
  source_kind: string;
  page?: number | null;
  pages?: number[] | null;
  confidence?: Confidence | null;
  note?: string | null;
  verified: boolean;
}

/** Map a citation/confidence onto an evidence badge kind (see EvidenceTag). */
export function evidenceKind(c: Pick<Citation, "verified"> | null | undefined): "verified" | "inference" {
  return c?.verified ? "verified" : "inference";
}

/**
 * Render a citation's page locator the way a citation reads: `p. 17`, `pp. 17-18`, and — because
 * an extraction read is often non-contiguous — `pp. 1-4, 37, 40, 84-85, 93` rather than a false
 * "1-93" range or nine bare numbers (#1584). Returns null when the source carries no page.
 *
 * The ONE renderer for a page span: the site's `Provenance.astro` and the MCP server's citation
 * label both call it, so a page cite reads identically wherever it surfaces. Only positive
 * integers count; `pages` is deduped and sorted, so a caller may pass the raw feed value.
 */
export function formatCitedPages(
  page: number | null | undefined,
  pages: number[] | null | undefined,
): string | null {
  const ok = (p: unknown): p is number => typeof p === "number" && Number.isInteger(p) && p > 0;
  const span = Array.isArray(pages) ? [...new Set(pages.filter(ok))].sort((a, b) => a - b) : [];
  const all = span.length > 1 ? span : ok(page) ? [page] : [];
  if (all.length === 0) return null;

  const runs: string[] = [];
  let start = all[0];
  let prev = all[0];
  for (const p of all.slice(1)) {
    if (p !== prev + 1) {
      runs.push(start === prev ? `${start}` : `${start}-${prev}`);
      start = p;
    }
    prev = p;
  }
  runs.push(start === prev ? `${start}` : `${start}-${prev}`);
  // "pp." whenever more than one page is cited, even where they render as a single run.
  return `${all.length > 1 ? "pp." : "p."} ${runs.join(", ")}`;
}

/** What the document viewer dispatches on — derived from the real file (epic #274). */
export type RenderClass = "image" | "text" | "html" | "pdf" | "office" | "other";

export interface RecordItem {
  rel: string;
  group: string;
  title: string;
  confidence?: Confidence | null;
  warnings: string[];
  fields: Record<string, unknown>;
  approximate_paths: string[];
  citation: Citation;
  /** The real source document this record was read from (#276); null if unjoined. */
  source_doc_rel?: string | null;
  source_doc_render_class?: RenderClass | null;
  source_doc_published?: boolean;
}

export interface TimelineEntry {
  date: string;
  category: string;
  title: string;
  ref: string;
  parties: string[];
  detail?: string | null;
  source: string;
  also_sources: string[];
  /** The catalogued source document the primary extraction was read from (a `data/documents`
   * rel) — the same join as `RecordItem.source_doc_rel`. `citation.page`/`pages` locate the
   * read within it. Null where the event's genre carries no envelope or the file is uncatalogued. */
  source_doc_rel?: string | null;
  citation?: Citation | null;
}

/** The evidence-discipline tag a normalized fact renders as (`bosc.site.feeds.FactStatus`). */
export type FactStatus = "verified" | "inference" | "reference" | "open";

/** Where a normalized fact came from — the `Citation` shape projected from a value's provenance
 * (`bosc.site.feeds.FactEvidence`). `page` is populated only where the source carries one. */
export interface FactEvidence {
  source?: string | null;
  source_kind: string;
  page?: number | null;
  citation?: string | null;
  confidence?: Confidence | null;
  asof?: string | null;
  verified: boolean;
}

/** One normalized `(subject, predicate, value, unit, status, evidence)` fact
 * (`bosc.site.feeds.FactItem`) — a projection over the bundle's provenanced values (#1587),
 * the tuple `get_facts` retrieves. */
export interface FactItem {
  subject: string;
  subject_label: string;
  subject_kind: string;
  predicate: string;
  value?: number | null;
  unit?: string | null;
  status: FactStatus;
  approximate?: boolean;
  low?: number | null;
  high?: number | null;
  evidence: FactEvidence;
  feed: string;
}

export interface EntityNode {
  key: string;
  display: string;
  kind: string;
  classification?: string | null;
  relation_class?: string | null;
  relation_basis?: string | null;
  variants: string[];
  signals: string[];
  roles: Record<string, number>;
  parcels: string[];
  addresses: string[];
  sources: string[];
  lei?: string | null;
  uei?: string | null;
  federal_obligations?: number | null;
}

export interface RelationshipEdge {
  src: string;
  rel: string;
  dst: string;
  date: string;
  ref: string;
  source: string;
  relation_class?: string | null;
  relation_basis?: string | null;
}

export interface PersonItem {
  slug: string;
  name: string;
  entity_key?: string | null;
  aliases: string[];
  roles: string[];
  affiliations: string[];
  summary?: string | null;
  expanded: boolean;
  tags: string[];
  sources: Citation[];
  body: string;
}

export interface PlaceRelationship {
  role: string;
  entity: string;
}

export interface PlaceItem {
  slug: string;
  name: string;
  kind: string;
  depth: string;
  parcels: string[];
  members: string[];
  aliases: string[];
  tags: string[];
  location?: { method?: string | null; confidence?: string | null; bbox?: number[] | null } | null;
  relationships: PlaceRelationship[];
  citations: Citation[];
  body: string;
}

export interface MeetingItem {
  slug: string;
  date?: string | null;
  kind?: string | null;
  summary: string;
  corridor_relevance: string;
  decisions: string[];
  parties: string[];
  parcels: string[];
  dollar_figures: string[];
  hits: string[];
  citation: Citation;
}

/** One half of a source document and its redacted public copy (`data/site/redactions.yaml`). */
export interface DocumentRedaction {
  /** Which half this document is. An `original` is never published. */
  role: "original" | "copy";
  /** The other half's rel. */
  counterpart: string;
  /** What was blacked out, by kind. */
  removed: string;
  reason: string;
}

export interface DocumentEntry {
  rel: string;
  name: string;
  size_bytes: number;
  suffix: string;
  /** MIME + render class derived from the real file (extension + content sniff, #275). */
  media_type: string;
  render_class: RenderClass;
  /** Cleared for public serving by the default-deny allowlist (#280); dev serves all. */
  published: boolean;
  available: boolean;
  download_url?: string | null;
  /** Set on both halves of a redacted pair (2.28.0). */
  redaction?: DocumentRedaction | null;
}

export interface DocumentCollectionItem {
  slug: string;
  title: string;
  description?: string | null;
  entries: DocumentEntry[];
}

export interface ExhibitItem {
  slug: string;
  title: string;
  caption: string;
  source: string;
  pages?: string | null;
  available: boolean;
}

/** A provenanced number (`bosc.hydrology.model.ProvenancedValue`). */
export interface ProvenancedValue {
  value: number | null;
  unit?: string | null;
  source?: string | null;
  citation?: string | null;
  confidence?: Confidence | null;
  asof?: string | null;
  // Optional quantitative uncertainty band (#760), distinct from the qualitative
  // `confidence`. Absolute bounds around `value`, either/both present.
  low?: number | null;
  high?: number | null;
}

/** A screening dilution band (`bosc.hydrology.model.Flag`): violation < tight < ok. */
export type DilutionFlag = "ok" | "tight" | "violation";

/** A point in the municipal water loop (`bosc.hydrology.model.Node`). */
export interface WaterNode {
  id: string;
  name: string;
  role: string;
  receiving_water?: string | null;
  lat?: number | null;
  lon?: number | null;
}

/** One node's flow terms in the Tier-0 balance (`bosc.hydrology.model.WaterBalanceNode`). */
export interface WaterBalanceNode {
  node: WaterNode;
  inflow?: ProvenancedValue | null;
  consumptive_use?: ProvenancedValue | null;
  return_flow?: ProvenancedValue | null;
  stormwater?: ProvenancedValue | null;
}

/** The assembled source→use→WWTP→receiving loop (`bosc.hydrology.model.WaterBalance`). */
export interface WaterBalance {
  nodes: WaterBalanceNode[];
  tier: "tier0";
  warnings: string[];
}

/** One low-flow dilution check (`bosc.hydrology.model.AssimilativeCheck`). */
export interface AssimilativeCheck {
  receiving_water: string;
  discharger: string;
  design_low_flow: ProvenancedValue; // the CHRONIC design flow: cited 7Q10
  discharge: ProvenancedValue;
  // Permitted effluent already in the reach (Σ other WWTPs on this receiving water),
  // credited into `effluent_credited_ratio`; null when the plant is alone on its stream (WS-15).
  upstream_returns?: ProvenancedValue | null;
  dilution_ratio: number; // conservative CHRONIC: cited 7Q10 / discharge (no effluent credit)
  flag: DilutionFlag; // band on `dilution_ratio`
  // Effluent-credited: (7Q10 + upstream_returns) / discharge; null when nothing to credit.
  effluent_credited_ratio?: number | null;
  effluent_credited_flag?: DilutionFlag | null;
  // Acute pair (WS-08): the cited 1Q10 and the discharge's dilution against it — the design flow
  // matched to an acute aquatic-life criterion. null when the fact sheet omits the 1Q10; a cited
  // 1Q10 = 0 cfs (a stream that runs dry at design low flow) gives a 0:1 ratio (no acute capacity).
  acute_low_flow?: ProvenancedValue | null; // the ACUTE design flow: cited 1Q10
  acute_dilution_ratio?: number | null; // cited 1Q10 / discharge
  acute_flag?: DilutionFlag | null; // band on `acute_dilution_ratio`
  detail: string;
}

/**
 * The cooling archetype a scenario's water math assumes (`bosc.sites.CoolingModelType`,
 * epic #1060). Keyed on physical mechanism — "open loop / closed loop" are display-only
 * aliases. `unknown` = the facility is disclosed but its cooling method is not on record:
 * the basis is a bracketed range and no single consumptive headline may be rendered (#1057).
 */
export type CoolingModel =
  | "off"
  | "evaporative_tower"
  | "once_through"
  | "dry_air"
  | "closed_loop_dry"
  | "hybrid_adiabatic"
  | "unknown";

/** The sourced cooling design basis (`bosc.hydrology.model.CoolingBasis`, contract 1.9.0). */
export interface CoolingBasis {
  cooling_model?: CoolingModel | null;
  it_load: ProvenancedValue;
  wue?: ProvenancedValue | null; // null for archetypes where WUE does not apply
  cycles_of_concentration?: ProvenancedValue | null;
  consumptive_fraction: ProvenancedValue;
  makeup_demand: ProvenancedValue;
  consumptive_low: ProvenancedValue;
  consumptive_high: ProvenancedValue;
  method?: string | null;
  method_disclosed?: boolean; // false = `unknown` archetype (undisclosed method)
  is_bracketed?: boolean; // true = low/high span candidate archetypes, not an estimate
  seasonal_months?: string[] | null; // hybrid_adiabatic: the evaporative-assist months
}

export interface ScenarioResult {
  scenario: {
    name: string;
    description?: string | null;
    cooling_model?: CoolingModel | null;
    cooling_demand: ProvenancedValue;
    consumptive_fraction: ProvenancedValue;
    basis?: CoolingBasis | null;
  };
  cooling_model?: CoolingModel | null;
  consumptive_loss: ProvenancedValue;
  // Renamed from ottawa_* in the backend's per-site generalization (#900); nullable —
  // a site without a cited receiving-water low flow carries null, never a faked figure.
  receiving_7q10?: ProvenancedValue | null;
  // Per-site cited seasonal design low flows (#1633) — the growing-season 30Q10 and the absolute
  // driest-week 1Q10 (often 0). The dilution model reads these instead of hardcoding Lima's floors;
  // null when the cited low-flow table omits them.
  receiving_summer_30q10?: ProvenancedValue | null;
  receiving_1q10?: ProvenancedValue | null;
  receiving_live?: ProvenancedValue | null;
  receiving_water_name?: string | null;
  // The campus's own routed industrial discharge (cfs) — the demand node's return flow (Lima's
  // FM-2), surfaced top-level (#1633) so the effluent-share model is feed-sourced, not a constant.
  campus_routed_discharge?: ProvenancedValue | null;
  // `balance` is the composite Tier-0 loop and `assimilative` is a per-discharger
  // array — NOT scalar provenanced values. (Previously both mistyped as
  // ProvenancedValue, which rendered blank, falsely-tagged headline tiles — #635.)
  balance: WaterBalance;
  assimilative: AssimilativeCheck[];
}

// --- cooling-reconciliation: the claim-vs-record cooling account (#1805, epic #1803 P2) ---

/** The harness's five-outcome vocabulary (`bosc.hydrology.cooling_reconcile.ReconcileOutcome`). */
export type ReconcileOutcome =
  | "discrepancy"
  | "corroborated"
  | "reservation_conflict"
  | "gap"
  | "route_blind";

/** Where a facility's makeup comes from — i.e. whether the withdrawal registry can see it. */
export type SupplyRoute = "self_supplied" | "municipal" | "unknown";

/** Where its blowdown goes — i.e. whether the NPDES discharge record can see it. */
export type DischargeRoute = "surface_npdes" | "sanitary_sewer" | "unknown";

/** Whether the harness's instruments can reach this facility's water at all (#1686).
 *  A `municipal` supply and/or a `sanitary_sewer` discharge puts a side of the account outside
 *  them, and the ~0 they return there is an absence of jurisdiction, not a measurement — the
 *  `route_blind` outcome. A renderer must carry this next to the account, never drop it. */
export interface CoolingWaterRoute {
  supply: SupplyRoute;
  discharge: DischargeRoute;
  citation: string;
  tag: string;
  confidence: Confidence;
}

/** A corroborator's read against the claim — never the primary outcome. */
export type CorroboratorStance = "corroborates" | "contradicts" | "silent";

/** One facility's water account (`bosc.hydrology.cooling_reconcile.WaterAccount`): the
 *  archetype-predicted side plus the SIX structurally-distinct provenance slots — documented
 *  (a metered/record instrument), reserved (a will-serve CEILING, not an instrument),
 *  disclosed (an operator self-report, never an upgrade), the self-disclosed permit ceiling,
 *  nonprocess (metered, on record, but not the cooling account), and supplier (the municipal
 *  system's own withdrawal — the denominator, not this facility's water). A renderer must keep
 *  those registers apart — collapsing them is the exact failure the harness exists to
 *  prevent. Both the predicted side and the instruments' reach can be absent; see below. */
export interface CoolingWaterAccount {
  archetype: CoolingModel;
  /** Null together with the three `predicted_*` when the prediction was refused (#1686). */
  it_load?: ProvenancedValue | null;
  /** The predicted side is REFUSABLE (#1686): every archetype is IT-load-parameterized, so a
   *  facility with no IT load (a semiconductor fab, cooled by process heat rather than servers)
   *  has no derivable account. The three move together and `prediction_refused` carries the
   *  reason — render the refusal, NEVER substitute a zero. */
  predicted_makeup?: ProvenancedValue | null;
  predicted_consumptive?: ProvenancedValue | null;
  predicted_blowdown?: ProvenancedValue | null;
  prediction_refused?: string | null;
  documented_makeup?: ProvenancedValue | null;
  documented_blowdown?: ProvenancedValue | null;
  reserved_makeup?: ProvenancedValue | null;
  reserved_blowdown?: ProvenancedValue | null;
  disclosed_makeup?: ProvenancedValue | null;
  disclosed_ceiling?: ProvenancedValue | null;
  /** A documented, metered withdrawal that is on record but is NOT the cooling account under
   *  test (#1686 — Intel's construction-phase groundwater). A fifth register: never render it
   *  as makeup, and never fold it into the documented slots. */
  nonprocess_makeup?: ProvenancedValue | null;
  /** The reported withdrawal of the MUNICIPAL SYSTEM that supplies a route-blind facility
   *  (#1684 — Urbana). A sixth register: the registry meters the city, not its customers, so
   *  this is the supplier's account across every customer on it. It can never corroborate or
   *  contradict one facility's cooling claim; render it as the denominator the claim is read
   *  against, never as the facility's makeup. */
  supplier_withdrawal?: ProvenancedValue | null;
  /** Whether the instruments can reach this facility's water at all (#1686). */
  route?: CoolingWaterRoute | null;
  disclosed_cycles?: ProvenancedValue | null;
  /** Always an `[inference]` bracket, never a headline scalar (the carried discipline). */
  backsolved_cycles?: ProvenancedValue | null;
  seasonality_warm_ratio?: number | null;
}

/** The C2 records-request payload riding a `gap`/`reservation_conflict` row. */
export interface ReconciliationLead {
  kind: string;
  site: string;
  facility: string;
  subject: string;
  records_sought: string[];
  holder: string;
  rationale: string;
  epic_ref?: string | null;
  tag: string;
}

/** One secondary corroborator (air-permit PM or Tier II chemistry) — sharpens the finding,
 *  never changes the outcome. The two variants share a render shape; the PM fields belong to
 *  the air permit, `chemicals` to Tier II. */
export interface ReconciliationCorroborator {
  state: string;
  stance: CorroboratorStance;
  citation: string;
  tag: string;
  confidence: Confidence;
  finding: string;
  tower_count?: number | null;
  pm10_tpy?: number | null;
  pm25_tpy?: number | null;
  chemicals?: string[];
}

export interface CoolingCorroborators {
  air_permit: ReconciliationCorroborator;
  tier2_chemistry: ReconciliationCorroborator;
  net_stance: CorroboratorStance;
  summary: string;
}

/** One reconciliation row (`bosc.hydrology.cooling_reconcile.ReconciliationRecord`), shipped
 *  verbatim from the committed reference artifact. `is_control` is always false in a bundle —
 *  the Intel calibration row is excluded at export — but typed so a consumer can assert it. */
export interface ReconciliationRecordRow {
  site: string;
  facility: string;
  is_control: boolean;
  claimed_archetype: CoolingModel;
  claim_source: SourceKind;
  claim_citation: string;
  account: CoolingWaterAccount;
  outcome: ReconcileOutcome;
  recommended_archetype?: CoolingModel | null;
  recommended_source?: string | null;
  /** The pin KEPT for a reservation_conflict (a ceiling can't re-pin an archetype). */
  kept_archetype?: CoolingModel | null;
  lead?: ReconciliationLead | null;
  corroborators?: CoolingCorroborators | null;
  tag: string;
  confidence: Confidence;
  finding: string;
}

/** The `cooling-reconciliation` object feed (`bosc.site.cooling_reconciliation`): the site's
 *  OWN candidate row(s) of the committed claim-vs-record account, plus the harness's
 *  discipline rules as MUST-render `caveats` (callers render, never drop). */
export interface CoolingReconciliation {
  site: string;
  asof: string;
  source: string;
  caveats: string[];
  candidates: ReconciliationRecordRow[];
}

/** One (radius, drawdown) sample of the cone profile (`bosc.hydrology.drawdown.DrawdownPoint`). */
export interface DrawdownPoint {
  radius_ft: number;
  drawdown_ft: number;
}

/** The hypothetical pumping stress behind a drawdown cone (`bosc.hydrology.drawdown.DrawdownScenario`). */
export interface DrawdownScenario {
  name: string;
  pumping_mgd: ProvenancedValue;
  duration_days: number;
  aquifer_material: string;
  note: string;
}

/**
 * The groundwater well-drawdown screen (`bosc.hydrology.drawdown.DrawdownResult`) — a Theis
 * cone of depression over the ODNR well-log census + literature aquifer parameters, all
 * `[inference]` (`tag`). `dewaters` is the headline: at the low-transmissivity end of the
 * bracket the cone exceeds the saturated thickness (the aquifer cannot sustain the load).
 * The pumping stress is HYPOTHETICAL — the campus draws municipal surface water; no
 * groundwater withdrawal is on record.
 */
export interface DrawdownReport {
  county: string;
  scenario: DrawdownScenario;
  material: string;
  confinement: string;
  transmissivity_ft2_day: ProvenancedValue;
  storativity: ProvenancedValue;
  saturated_thickness_ft: number | null;
  drawdown_at_well_ft: ProvenancedValue;
  radius_of_influence_ft: ProvenancedValue;
  dewaters: boolean;
  sustainable: boolean;
  affected_domestic_wells: number | null;
  profile: DrawdownPoint[];
  tag: string;
  caveats: string[];
}

/** One dewatering well's cone of impact (`bosc.hydrology.dewatering.WellCone`), all `[inference]`. */
export interface DewateringCone {
  record_no: string;
  aquifer_type: string | null;
  q_gpm: number | null;
  saturated_thickness_ft: number | null;
  operating_days: number;
  active: boolean;
  transmissivity_ft2_day: ProvenancedValue;
  radius_of_influence_ft: ProvenancedValue;
}

/** A domestic census well inside the composite cone (`bosc.hydrology.dewatering.ImpactedWell`). */
export interface DewateringImpactedWell {
  object_id: string;
  well_use: string | null;
  aquifer_type: string | null;
  distance_ft: number;
  /** Sum of every dewatering well's Cooper-Jacob cone at this point, bracketed (`[inference]`). */
  composite_drawdown_ft: ProvenancedValue;
  /** The well's own buffer before going dry: total depth − static level (ft). */
  available_column_ft?: number | null;
  /** drawdown / available column (≥ 1 ⇒ the drawdown would dewater this well). */
  column_consumed_frac?: number | null;
  /** The composite drawdown meets/exceeds the well's own available column; null when the column is unknown. */
  goes_dry?: boolean | null;
  /** Position relative to the field along the regional gradient. */
  gradient_position?: "down-gradient" | "up-gradient" | "cross-gradient" | null;
}

/**
 * The regional water-table gradient near the field (`bosc.hydrology.dewatering.HydraulicGradient`),
 * fit from census head (`dem_elev − static`). The groundwater analog of upstream/downstream: a
 * radial cone is direction-blind, but a down-gradient well sees the field ~upstream of it. All
 * `[inference]`.
 */
export interface HydraulicGradient {
  flow_bearing_deg: number; // compass bearing groundwater flows TOWARD (down-gradient)
  magnitude_ft_per_mi: number;
  n_wells: number;
  r2: number;
  note: string;
}

/** One period's baseflow reach statistics (`bosc.hydrology.dewatering_discharge.ReachWindow`). */
export interface DischargeReachWindow {
  label: string; // "dewatering" | "baseline"
  start: string;
  end: string;
  n_days: number;
  upstream_median_cfs: number;
  upstream_min_cfs: number;
  baseflow_days: number;
  baseflow_gain_median_cfs: number;
  baseflow_resid_median_cfs: number;
  provisional_fraction: number;
}

/**
 * The dewatering discharge-signal screen (`bosc.hydrology.dewatering_discharge.DischargeScreen`) —
 * can the pumped water be seen in the river? Compares the reach gain between two USGS gages over the
 * pumping window vs. a prior-year baseline. `outcome: "not_separable"` is the honest Lima headline:
 * the ~7.6 cfs discharge is swamped by the incremental drainage. Gage flow is `[verified]`; every
 * attribution is `[inference]`.
 */
export interface DischargeScreen {
  upstream_gage: string;
  upstream_name: string;
  downstream_gage: string;
  downstream_name: string;
  incremental_da_sqmi: number;
  expected_discharge_cfs: ProvenancedValue;
  window: DischargeReachWindow;
  baseline: DischargeReachWindow;
  baseflow_gain_delta_cfs: number;
  baseflow_resid_delta_cfs: number;
  upstream_floor_delta_cfs: number;
  separable: boolean;
  outcome: "not_separable" | "elevated_gain" | "elevated_floor";
  tag: string;
  note: string;
  caveats: string[];
}

/**
 * Reservoir-recharge context over the pumping window
 * (`bosc.hydrology.dewatering_discharge.ReservoirRecharge`) — the primary supply gage's flow regime
 * (median + days above the pumping passby). Recharge is independent of the campus grading; this is
 * context, not a dewatering effect.
 */
export interface ReservoirRecharge {
  gage: string;
  gage_name: string;
  passby_cfs: number;
  window_median_cfs: number;
  baseline_median_cfs: number;
  window_refill_days: number;
  baseline_refill_days: number;
  window_days: number;
  baseline_days: number;
  tag: string;
  note: string;
  caveats: string[];
}

/**
 * The DOCUMENTED peer of `DrawdownReport` (`bosc.hydrology.dewatering.DewateringImpact`) — the
 * construction-dewatering wellfield the developer installed to lower the water table for site
 * grading, as a superposition of Cooper-Jacob cones over the ODNR well-log census. The wells,
 * rates, and dates are `[verified]` ODNR records; every drawdown is `[inference]`, bracketed.
 * `impacted_wells` are the domestic census wells the composite cone draws down more than a foot.
 * `as_of` is the ODNR records-pull snapshot date the cone was evaluated at. `discharge_screen` +
 * `reservoir_recharge` (1.39.0) answer "where did the pumped water go?" and are absent for a site
 * with no bracketing gage reach.
 */
export interface DewateringReport {
  county: string;
  well_count: number;
  active_count: number;
  total_capacity_mgd: number;
  operating_window: string;
  as_of: string;
  centroid_lat: number;
  centroid_lon: number;
  cones: DewateringCone[];
  impacted_wells: DewateringImpactedWell[];
  /** The regional groundwater gradient near the field (1.40.0) — makes the flagged wells directional. */
  hydraulic_gradient?: HydraulicGradient | null;
  discharge_screen?: DischargeScreen | null;
  reservoir_recharge?: ReservoirRecharge | null;
  tag: string;
  caveats: string[];
}

// --- the reservoir-drawdown budget (`water-budget` feed, contract 2.13.0, #1363) ---------------
// The OPERATING water constraint for a site supplied from off-stream storage: the campus's
// makeup draws down shared reservoirs, so the binding screen is drawdown, not the instantaneous
// river depletion `hydrology-scenarios` bounds (`watermark.hydrology.supply`).

/** One upground reservoir (`watermark.hydrology.model.Reservoir`). */
export interface SupplyReservoir {
  id: string;
  name: string;
  built?: number | null;
  capacity_mg: number;
  surface_area_acres?: number | null;
  source_river: string;
  citation?: string | null;
}

/** Storage grouped by the river that refills it (`RiverStorage`). */
export interface RiverStorage {
  river: string;
  capacity_mg: number;
  share_pct: number;
  /** Reservoir ids — resolve names through `supply.reservoirs`. */
  reservoirs: string[];
  pump_stations?: number | null;
  /** The USGS gauge on the refill river. */
  gage?: string | null;
}

/** The modelled drawdown budget (`WaterBudget`) — an `[inference]` on `[reference]` storage. */
export interface WaterBudget {
  tier: string;
  scenario: string;
  total_storage_mg: number;
  municipal_production: ProvenancedValue;
  campus_makeup: ProvenancedValue;
  campus_consumptive: ProvenancedValue;
  gross_production_mgd: number;
  campus_share_pct: number;
  drought_reserve_days_baseline: number;
  drought_reserve_days_buildout: number;
  drought_reserve_lost_days: number;
  annual_refill_burden_mg: number;
  plant_headroom_mgd?: number | null;
  warnings: string[];
}

/** One demand scenario run through the gauge record (`RefillScenario`). */
export interface RefillScenario {
  label: string;
  demand_mgd: number;
  required_storage_mg: number;
  pct_of_capacity: number;
  worst_spell_start?: string | null;
  worst_spell_days?: number | null;
  survives: boolean;
}

/** The refill-adequacy screen over the aligned gauge record (`RefillAdequacy`). The per-river
 *  flow statistics and the evaporation sink ride in the feed too; only what a page reads is typed. */
export interface RefillAdequacy {
  period_start: string;
  period_end: string;
  aligned_days?: number | null;
  storage_capacity_mg: number;
  annual_supply_multiple?: number | null;
  scenarios: RefillScenario[];
}

/** The `water-budget` object feed (`SupplyBudgetProfile`). */
export interface WaterBudgetFeed {
  site: string;
  supply: {
    site?: string | null;
    reservoirs: SupplyReservoir[];
    plant_capacity: ProvenancedValue;
    current_production: ProvenancedValue;
    sources: string[];
    caveats: string[];
  };
  total_storage_mg: number;
  storage_by_river: RiverStorage[];
  budget: WaterBudget;
  refill?: RefillAdequacy | null;
}

// --- the campus floodplain finding (`campus-floodzone` feed, contract 2.16.0, #2373) ------------

/** The `campus-floodzone` object feed (`CampusFloodzoneFeed`): the FEMA Special Flood Hazard
 *  Area zones that intersect the recorded campus PARCELS, and those within `nearby_buffer_m` of
 *  them — a parcel intersection, never a building-footprint one. `source_path` is the committed
 *  file the finding was read from. */
export interface CampusFloodzoneFeed {
  footprint: string;
  in_parcels_zones: string[];
  nearby_buffer_m: number;
  nearby_zones: string[];
  firm: string;
  citation: string;
  source_path: string;
}

// --- the State's incentive registers (`local-incentives` feed, contract 2.20.0) -----------------

/** One tax figure on an annual report, as the local government filed it. `column` is the source's
 *  own field name (it does not define `cy` or `ytd`); a null amount is a blank, never a zero. */
export interface FiledTaxFigure {
  property: "real" | "personal";
  measure: "paid" | "forgone";
  column: "cy" | "ytd" | "previous year" | "total";
  amount_usd: number | null;
}

/** What Ohio's CRA / enterprise zone / TIF registers say about one of the site's own incentive
 *  instruments (`LocalIncentiveItem`). `status` is a reviewed judgement; `not_found` is a fact
 *  about the register on `register_data_date`, not evidence that nothing was filed. */
export interface LocalIncentiveItem {
  instrument: string;
  register?: "cra" | "ez" | "tif" | null;
  status: "matched" | "not_found" | "not_expected" | "outside_register";
  matched_on?: string | null;
  /** What a `not_found` rests on (contract 2.21.0); null on every other status. The area number
   *  was looked up statewide, the text in the register's name column, statewide or, on a `county`
   *  scope, in `search_county` alone. */
  search_area?: string | null;
  search_text?: string[] | null;
  search_scope?: "statewide" | "county" | null;
  search_county?: string | null;
  /** The latest date on any row the register holds for `search_county`. */
  county_newest_date?: string | null;
  /** The adoption date the site's own register gives the instrument. */
  instrument_adopted?: string | null;
  register_data_date?: string | null;
  listed_name?: string | null;
  agreement_number?: string | null;
  listed_date?: string | null;
  rate_pct?: number | null;
  term_years?: number | null;
  /** The first tax year the site's own instrument states for its exemption; null if none does. */
  exemption_first_tax_year?: number | null;
  exemption_first_tax_year_cite?: string | null;
  reports: { report_year: number | null; figures: FiledTaxFigure[] }[];
  source_url?: string | null;
  citation: Citation;
}

// --- the commitments ledger (`commitments` feed, contract 2.26.0, #2421) ------------------------

/** The standing of a promise or of a later record, as the ledger tags it. */
export type CommitmentEvidence = "verified" | "reference" | "inference" | "open";

/** How a promise stands against the later records joined to it. `matched` means the same
 *  measure, place and period; `inference` that a later record bears on it and one of the three
 *  does not match; `open` that no later record is held. None of the three is a verdict. */
export type CommitmentStanding = "matched" | "inference" | "open";

/** One later record joined to a promise. `quantity` is a number the source prints and `value` a
 *  reading that is not a number. A record with neither prints no figure, and a reader supplies
 *  none. */
export interface CommitmentRecord {
  id: string;
  what: string;
  quantity?: number | null;
  value?: string | null;
  unit?: string | null;
  period: string;
  evidence: CommitmentEvidence;
  source: string;
  page?: string | null;
  vintage: string;
  note?: string | null;
}

/** One promise from a site's commitments ledger (`CommitmentItem`). A `commitment` is a term
 *  read on an instrument's page; a `claim` is a party's own account. `instrument_held` is what
 *  the record holds of that instrument, and travels with every row read from it. */
export interface CommitmentItem {
  id: string;
  kind: "commitment" | "claim";
  party: string;
  owed_to?: string | null;
  promise: string;
  quantity?: number | null;
  unit: string;
  place: string;
  period: {
    text: string;
    due?: string | null;
    start?: string | null;
    end?: string | null;
    recurs: "once" | "annual";
  };
  evidence: CommitmentEvidence;
  instrument: string;
  instrument_kind?: string | null;
  instrument_held?: string | null;
  instrument_held_note?: string | null;
  source: string;
  page?: string | null;
  standing: CommitmentStanding;
  /** Null on an `open` row; stated on every row that joins a record. */
  unit_matches?: boolean | null;
  geography_matches?: boolean | null;
  period_matches?: boolean | null;
  basis: string;
  holder?: string | null;
  records: CommitmentRecord[];
  note?: string | null;
  as_of: string;
  ledger: string;
}

// --- the thermal / CWA §316(a) screen (`thermal` feed, contract 1.41.0) ------------------------
// The third cooling axis: the platform publishes cooling VOLUME (`hydrology-scenarios`) and
// discharge CHEMISTRY (the toxics screen); these carry the discharge's HEAT
// (`bosc.hydrology.thermal`, epic #1715).

/**
 * A row's rollup band. `critical` = the fully-mixed temperature clears Ohio's daily-maximum
 * criterion (a §316(a) / thermal-mixing-zone question, never an automatic violation);
 * `exempt` = the OAC 3745-1-06 (O)(5) closed-cycle-blowdown off-ramp applies; `dry` = the
 * archetype rejects its heat to the air; `uncharacterized` = the permit reports no temperature.
 */
export type ThermalFlag = "critical" | "elevated" | "exempt" | "dry" | "context" | "uncharacterized";

/** One design low flow's band. `no_capacity` = a 0 cfs design flow or an ambient already at the
 *  criterion — any heat load exceeds by construction (the screen reports `null`, never `Inf`). */
export type ThermalFlowFlag = "exceedance" | "approach" | "ok" | "no_capacity";

/**
 * Where a row's heat load COMES FROM — the distinction the screen never conflates.
 * `data_center` is MODELLED from the disclosed IT load (an inference about a facility that is not
 * yet discharging); `permitted_discharger` is OBSERVED from the permittee's own reported effluent
 * temperature × flow (a measurement). Read this before quoting any number off a row.
 */
export type ThermalKind = "data_center" | "permitted_discharger";

/** A heat load read against the Ohio daily-max criterion at one design low flow
 *  (`bosc.hydrology.thermal.ThermalFlowScreen`) — the heat analog of `AssimilativeCheck`. */
export interface ThermalFlowScreen {
  flow_label: string; // "1Q10" | "7Q10" | "summer 30Q10"
  design_flow: ProvenancedValue; // cfs
  /** ρ·cp·Q·(daily_max − ambient); 0 when the reach has no flow or no headroom. */
  thermal_capacity_mw: number | null;
  delta_t_c?: ProvenancedValue | null; // fully-mixed rise; null when unbounded
  mixed_c?: ProvenancedValue | null; // ambient + ΔT; null when unbounded
  exceedance_factor: number | null; // reject_heat / thermal_capacity
  capacity_fraction: number | null; // thermal_capacity / reject_heat
  /** ΔT / (daily_max − ambient) — the DILUTION-CORRECTED peer of `exceedance_factor`, and what
   *  `flag` is set from wherever the mixed temperature is computable. Ohio's criterion is a
   *  temperature, so the temperature is the test; `exceedance_factor` divides by the reach's
   *  design flow alone and so overstates a discharge whose own flow dominates the reach. */
  headroom_fraction?: number | null;
  mixed_over_criterion?: boolean | null;
  flag: ThermalFlowFlag;
  note?: string | null;
}

/** One Great Lakes representative-important-species thermal limit vs the mixed temperature
 *  (`bosc.hydrology.thermal.RisThresholdCheck`) — biological context for a §316(a)
 *  balanced-indigenous-community read. `[reference]`: federal guidance (EPA-833-F-23-007), not law. */
export interface ThermalRisCheck {
  common_name: string;
  scientific_name: string;
  life_stage: string;
  metric: "acute_upper" | "optimal_upper";
  limit_c: number;
  exceeded: boolean | null; // null when the mixed temperature is unbounded (exceeded by construction)
}

/**
 * A permittee's own reported effluent-temperature record (`bosc.hydrology.thermal.DmrThermalObservation`),
 * verbatim from EPA ECHO and reduced to °C by its REPORTED unit (ICIS carries temperature under
 * 00010 °C *and* 00011 °F, and this corridor uses both). `monitor_only` records a permit that
 * requires temperature monitoring but sets no numeric limit — a cited absence, not a clean bill of
 * health. `permitted_limit_outfall` matters: a permit's ceiling and its discharging outfall are
 * often DIFFERENT outfalls, so `over_permitted_limit` is null unless the limit binds this one.
 */
export interface ThermalDmrObservation {
  npdes_id: string;
  permit_name?: string | null;
  window: string;
  outfall?: string | null;
  monitoring_location?: string | null;
  parameter_code?: string | null; // 00010 (°C) | 00011 (°F)
  reported_unit?: string | null;
  n_obs: number;
  effluent_c?: ProvenancedValue | null; // peak reported daily maximum
  mean_monthly_avg_c?: number | null;
  flow?: ProvenancedValue | null; // the same outfall's reported monthly-average flow, MGD
  permitted_limit_c?: ProvenancedValue | null;
  permitted_limit_outfall?: string | null;
  limit_seasonal?: boolean;
  /** `true` = monitored but uncapped on the reporting outfall; `null` = the permit reports no
   *  temperature at all, so nothing is asserted about a monitoring requirement. */
  monitor_only?: boolean | null;
  reported_exceedances?: number; // ECHO's own determination, never computed here
  over_criterion?: boolean | null;
  over_permitted_limit?: boolean | null;
  instream_c?: ProvenancedValue | null; // the permit's own upstream/downstream river station
  instream_station?: string | null;
  note?: string | null;
}

/** The derived-vs-observed cross-check (`bosc.hydrology.thermal.ThermalCalibration`). The verdict
 *  grades the MODEL, not the facility: `conservative` = the screen runs hotter than the corridor's
 *  record (the defensible direction); `understated` = the record is hotter than the screen. */
export interface ThermalCalibration {
  basis: string;
  modeled_effluent_c?: number | null;
  observed_effluent_c?: number | null;
  observed_source?: string | null;
  delta_c?: number | null;
  verdict: "conservative" | "consistent" | "understated" | "unvalidated";
  design_ambient_c?: number | null;
  observed_instream_c?: number | null;
  ambient_delta_c?: number | null;
  note?: string | null;
}

/** One cooling archetype's in-stream heat load (`bosc.hydrology.thermal.ThermalScenario`). The
 *  three scenarios span the heat PARTITION, not uncertainty in the load — two orders of magnitude
 *  apart — so running all three is the robustness claim, quantified. */
export interface ThermalScenario {
  scenario: "conservative_bound" | "once_through" | "evaporative_blowdown";
  basis: string;
  reject_heat_mw?: ProvenancedValue | null; // the condenser rejection (same in every case)
  instream_heat_mw?: ProvenancedValue | null; // the share that reaches the receiving water
  instream_fraction?: number | null;
  discharge_flow?: ProvenancedValue | null; // MGD
  effluent_c?: ProvenancedValue | null;
  flow_screens: ThermalFlowScreen[];
  flag: ThermalFlag | "context";
  note?: string | null;
}

/** One facility's heat load vs its receiving reach (`bosc.hydrology.thermal.ThermalDischargeScreen`). */
export interface ThermalDischargeScreen {
  facility: string;
  facility_key: string;
  kind: ThermalKind;
  npdes_id?: string | null;
  facility_type?: string | null; // ECHO's POTW / NON-POTW, for an observed discharger
  cooling_model?: CoolingModel | null; // null for an observed discharger
  method_disclosed: boolean;
  reject_heat_mw?: ProvenancedValue | null; // the condenser rejection
  /** The heat actually screened into the reach — kept distinct from `reject_heat_mw` so a
   *  measurement is never displayed as an inference. */
  instream_heat_mw?: ProvenancedValue | null;
  receiving_water?: string | null;
  receiving_water_source?: string | null;
  zone_id?: string | null;
  zone_rule?: string | null;
  design_period?: string | null; // the peak-summer half-month label, e.g. "Jun 16-30"
  daily_max_c?: ProvenancedValue | null; // the Ohio ceiling, `[reference]`
  ambient_c?: ProvenancedValue | null; // background T_s
  headroom_c?: number | null; // daily_max − ambient
  discharge_flow?: ProvenancedValue | null; // MGD
  flow_screens: ThermalFlowScreen[];
  ris_checks: ThermalRisCheck[];
  scenarios: ThermalScenario[]; // modelled rows only
  dmr?: ThermalDmrObservation | null;
  calibration?: ThermalCalibration | null; // modelled rows only
  blowdown_exempt?: boolean | null; // null = not a closed-cycle case, or undetermined (note says which)
  blowdown_exempt_note?: string | null;
  flag: ThermalFlag;
  detail: string;
}

/** The screen's provenance header (`ThermalDischargeInventory.meta`, an untyped dict in Python
 *  whose keys are set by `build_screen` — typed here because the frontend reads them). */
export interface ThermalScreenMeta {
  subject: string;
  source: string;
  site: string;
  receiving_water?: string | null;
  zone_id?: string | null;
  zone_rule?: string | null;
  design_period?: string | null;
  daily_max_c?: number | null;
  ambient_c?: number | null;
  ambient_source?: string | null;
  /** The zone's seasonal-average criterion standing in as a design ambient — what the screen
   *  would have used had the corridor carried no observed in-stream temperature. */
  reference_ambient_c?: number | null;
  facility_count: number;
  modelled_count: number;
  industrial_count: number;
  critical_count: number;
  dmr_window?: string | null;
  corridor_permits?: number | null;
  corridor_permits_with_thermal_record?: number | null;
  observed_instream_station?: string | null;
  observed_instream_c?: number | null;
  observed_effluent_analog?: string | null;
  observed_effluent_analog_c?: number | null;
  monitor_only_permits: string[];
  permits_over_daily_max_criterion: string[];
  caveats: string[];
}

/**
 * The `thermal` feed (`bosc.hydrology.thermal.ThermalDischargeInventory`, contract 1.41.0) — the
 * receiving-water temperature-rise / CWA §316(a) screen. Fully-mixed, design-low-flow,
 * order-of-magnitude: no CORMIX plume model, no mixing-zone credit, no decay. A mixed temperature
 * over the daily-max criterion flags the need for a permit-level thermal / §316(a) analysis, **not
 * an automatic violation**. Site-gated by `meta.site` at export, so a peer never inherits the
 * reference site's corridor.
 */
export interface ThermalScreenReport {
  meta: ThermalScreenMeta;
  screens: ThermalDischargeScreen[];
}

/** One dated Esri Wayback aerial release (the `geo/imagery` feed's `meta.wayback`). */
export interface WaybackRelease {
  date: string; // e.g. "2014-12"
  release: number; // the Wayback releaseNum, substituted into the tile template
}

/** Properties on an imagery-AOI feature (the footprint + its bbox for the view fit). */
export interface ImageryAoiProps {
  layer: string;
  label?: string;
  color?: string;
  site?: string;
  bbox?: number[];
}

/** The `geo/imagery` feed shape (issue #72): AOI footprints + the dated ladder. A real
 *  GeoJSON FeatureCollection (typed with geojson `Feature`/`Geometry`) so consumers read
 *  it without an `as unknown as` cast (#585). */
export interface ImageryFeed extends FeatureCollection<Geometry, ImageryAoiProps> {
  feed?: string;
  meta?: {
    crs?: string;
    subject?: string;
    wayback?: {
      tile_url_template: string; // carries `{release}` + `{z}/{y}/{x}`
      attribution?: string;
      note?: string;
      releases: WaybackRelease[];
    };
  };
}

export interface RseiFacility {
  name?: string | null;
  city?: string | null;
  pounds?: number | null;
  score?: number | null;
  /** True when EPA's UNROUNDED modeled total is positive. `score` is rounded to 0.1, so a
   *  modeled facility can show 0.0 — read "was it modeled?" from this, never `score > 0`. */
  scored?: boolean;
  [k: string]: unknown;
}

export interface RseiInventory {
  meta: {
    subject?: string;
    source?: string;
    version?: string;
    facility_count?: number;
    scored_facility_count?: number;
    caveats?: string[];
    [k: string]: unknown;
  };
  county_name?: string;
  facilities: RseiFacility[];
}

/** One EPA SDWIS public water system the enclave runs itself (`bosc.connectors.federal.WaterSystem`). */
export interface EnclaveWaterSystem {
  pwsid: string;
  name: string;
  system_type?: string | null; // CWS / NTNCWS / TNCWS
  source_type?: string | null; // GW / SW / GU
  population_served?: number | null;
  service_connections?: number | null;
  owner_type?: string | null;
  is_active?: boolean | null;
}

/** One EPA ECHO NPDES discharge the enclave holds itself (`bosc.connectors.federal.Discharge`). */
export interface EnclaveDischarge {
  npdes_id: string;
  name: string;
  registry_id?: string | null;
  permit_status?: string | null;
  permit_type?: string | null;
  county?: string | null;
  county_fips?: string | null;
  federal_agency?: string | null;
  design_flow_mgd?: number | null;
  actual_average_flow_mgd?: number | null;
  latitude?: number | null;
  longitude?: number | null;
}

/**
 * The `enclave` feed (`bosc.enclave.EnclaveProfile`, #1664) — a federal installation's OWN land,
 * water, wastewater, power and toxics.
 *
 * Present only for a site whose primary facility is a `federal_installation`. Read it instead of
 * the data-center columns of `facility`, and read `toxics.scope_note` before comparing anything
 * here to the site's county `rsei` feed: a straddling enclave reports TRI from a different county
 * than the site's economic unit, so the county backdrop does not contain it *by construction*.
 */
export interface EnclaveFeed {
  meta: { subject?: string; registers?: string[]; grounding_record?: string; note?: string };
  slug: string;
  name: string;
  component: string;
  agency: string;
  status: FacilityStatus;
  record_relpath: string;
  land?: {
    register_name: string;
    feature_name: string;
    site_name: string;
    operational_status: string;
    is_joint_base: boolean;
    register_acres: number;
    parts?: number;
    record_acres?: number | null;
    // Negative ⇒ the register draws LESS land than the record describes. When
    // `acreage_note` is set the two materially disagree and the boundary is a PARTIAL
    // footprint — never render it as the installation's area.
    acreage_delta_pct?: number | null;
    acreage_note?: string | null;
    relpath: string;
    note?: string;
  } | null;
  water: {
    systems: EnclaveWaterSystem[];
    population_served?: number | null;
    service_connections?: number | null;
    supply_wells?: number | null;
    well_fields?: number | null;
    treatment_units?: number | null;
    aquifer?: string | null;
    withdrawal_mgd?: number | null;
    withdrawal_citation?: string | null;
  };
  wastewater: {
    discharges: EnclaveDischarge[];
    reported_average_flow_mgd?: number | null;
    reported_flow_note?: string;
  };
  power: { load_mw?: number | null; load_citation?: string | null; note?: string };
  toxics: {
    tri_facility_id?: string | null;
    tri_county_fips?: string | null;
    tri_county_name?: string | null;
    epa_registry_id?: string | null;
    rsei?: RseiFacility | null;
    rsei_relpath?: string | null;
    site_rsei_fips: string;
    site_rsei_county_name: string;
    scope_disagreement: boolean;
    scope_note: string;
    cercla_gap_note?: string;
    npl_site_id?: string | null;
    npl_listed_on?: string | null;
    npl_citation?: string | null;
    waste_disposal_sites?: number | null;
    disposal_period?: string | null;
    contaminants: string[];
    statutory_authority?: string | null;
  };
  citations: string[];
}

/** A glossary concept (`bosc.site.feeds.ConceptItem`, issue #68). */
export interface ConceptItem {
  slug: string;
  title: string;
  kind: string;
  aliases: string[];
  tags: string[];
  summary: string;
  related: string[];
  body: string;
}

// --- curated-entity + economics feeds (Pages cutover, #103) -------------------

/** A cloud-consumer candidate (`candidates` feed) — demand-fit, not corpus-derived. */
export interface CandidateItem {
  name: string;
  entity_key?: string | null; // resolves into the entities feed when in the graph
  tier: number;
  kind?: string | null;
  sector?: string | null;
  location?: string | null;
  workload_classes: string[];
  confirmed_cloud_relationship?: string | null;
  speculative?: boolean;
  basis?: string | null;
}

/** One federal fiscal year's prime-award obligations (annual flow, #1662). */
export interface FederalAnnualFlow {
  fiscal_year: number;
  obligations: number;
}
/** One PSC/NAICS category's share of a recipient's federal obligations (#1662). */
export interface FederalCategory {
  code: string;
  name: string;
  obligations: number;
}
/** A USASpending federal-award record joined to a matched corpus entity (#1662, ME-C). */
export interface ContractorAward {
  entity_key: string;
  recipient_name: string;
  uei: string;
  total_obligations: number;
  nexus: string; // verified | context | open
  defense_share?: number | null; // DoD-family / all-agency obligations, 0..1
  annual_obligations: FederalAnnualFlow[];
  by_psc: FederalCategory[];
  by_naics: FederalCategory[];
}

/** A DoD-prime pattern match (`defense-contractors` feed) — leads, not verdicts. Each match that
 *  resolves to a USASpending recipient carries the federal dollars it already reached (#1662),
 *  and `tag` types the "lead, not verdict" caveat that used to live only in the page's prose
 *  callout (#1663): `open` when the patterns matched nothing, `inference` for a bare name-pattern
 *  hit, `verified` only when a UEI-pinned award's curated nexus corroborates it. */
export interface DefenseContractor {
  name: string;
  note?: string | null;
  patterns: string[];
  matched_entities: string[]; // entity keys
  awards?: ContractorAward[];
  total_obligations?: number | null; // Σ distinct matched awards (USD); null if none
  nexus?: string | null; // strongest matched nexus (verified > context > open); null if none
  tag?: FactStatus; // register of the corridor-presence claim (#1663)
  tag_basis?: string | null; // why that register
}

/** A parcel row from the defense-land GIS scan (#1663). The GIS columns arrive as extra keys and
 *  are verbatim from the county service (`record_tag`); what the scan claims the parcel *is* —
 *  a prime's holding, the JSMC — is a separate claim with its own register. Reading one tag for
 *  both is the mistake the pair exists to prevent. */
export interface ScanParcel extends Record<string, unknown> {
  record_tag?: FactStatus; // register of the row's own GIS columns
  attribution?: string | null; // what the scan claims this parcel IS
  attribution_tag?: FactStatus; // and the register of that claim
  attribution_basis?: string | null;
}

export interface DefenseContractors {
  contractors: DefenseContractor[];
  prime_owned: ScanParcel[];
  army_controlled: ScanParcel[];
  notes?: { subject?: string; source?: string; finding?: string; [k: string]: unknown } | null;
}

/** A minimal reference to a related LEI entity — the `direct`/`ultimate` parent of an
 *  LEI record (`watermark.gleif.LeiRef`), an `{lei, name}` pair, never a bare code. */
export interface LeiRef {
  lei: string;
  name: string;
}

/** One GLEIF LEI record (`lei` feed) — corridor entity parents. */
export interface LeiRecord {
  lei: string;
  legal_name: string;
  jurisdiction?: string | null;
  legal_form?: string | null;
  entity_status?: string | null;
  registration_status?: string | null;
  direct_parent?: LeiRef | null;
  ultimate_parent?: LeiRef | null;
  legal_address?: { city?: string; region?: string; country?: string } | null;
  last_update?: string | null;
  watchlist_name?: string | null;
  note?: string | null;
}
export interface LeiInventory {
  meta: {
    subject?: string;
    source?: string;
    record_count?: number;
    with_reported_parent?: number;
    method?: string;
    [k: string]: unknown;
  };
  records: LeiRecord[];
  leads: unknown[];
}

/** The localized BLS QCEW / Census baseline (`economics-baseline` feed). */
export interface EconSector {
  naics: string;
  sector_name: string;
  /** QCEW `disclosure_code = N` (contract 2.10.0): BLS withheld employment, pay and the LQ to
   *  protect an employer. Those figures are then absent — render "not disclosed", never 0.
   *  Absent on a pre-2.10 bundle (read as `false`). */
  suppressed?: boolean;
  /** Null exactly when `suppressed`. */
  annual_avg_employment?: ProvenancedValue | null;
  establishments?: ProvenancedValue | null;
  avg_annual_pay?: ProvenancedValue | null; // QCEW average annual pay per covered job (USD/year)
  avg_weekly_wage?: ProvenancedValue | null; // QCEW average weekly wage (USD/week)
  location_quotient?: ProvenancedValue | null;
}
/** One government-ownership slice of county employment (QCEW own 1/2/3, agglvl 71, #1661) — the
 *  federal/state/local jobs the private-only `sectors` mix cannot show; their sum plus the private
 *  sectors reconciles the all-ownership total. Same provenanced shape as `EconSector`. */
export interface EconOwnership {
  ownership: string; // QCEW own_code: "1" (federal), "2" (state), "3" (local)
  ownership_name: string; // "Federal Government" | "State Government" | "Local Government"
  suppressed?: boolean; // as on `EconSector`: employment / pay / LQ withheld by BLS
  annual_avg_employment?: ProvenancedValue | null; // null exactly when `suppressed`
  establishments?: ProvenancedValue | null;
  avg_annual_pay?: ProvenancedValue | null;
  avg_weekly_wage?: ProvenancedValue | null;
  location_quotient?: ProvenancedValue | null;
}
export interface EconTrendPoint {
  year: number;
  total_employment: ProvenancedValue;
  establishments?: ProvenancedValue | null;
}
export interface EconPopPoint {
  year: number;
  population: ProvenancedValue;
}
export interface EconomicBaseline {
  fips: string;
  area_name: string;
  latest: {
    year: number;
    area_name?: string;
    total_employment?: ProvenancedValue;
    establishments?: ProvenancedValue;
    avg_annual_pay?: ProvenancedValue | null; // county-wide average annual pay (all ownerships)
    avg_weekly_wage?: ProvenancedValue | null;
    sectors: EconSector[];
    government?: EconOwnership[]; // federal/state/local ownership (QCEW own 1/2/3), #1661
  };
  trend: EconTrendPoint[];
  population?: { points: EconPopPoint[]; [k: string]: unknown } | null;
  median_household_income?: ProvenancedValue | null; // ACS5 B19013 (#1110)
  unit_caveat?: string | null; // county-straddle caveat promoted from prose note (#1661)
  coverage_note?: string | null; // QCEW coverage boundary — excludes active-duty military (#1661)
  note?: string | null;
}

/** Household energy burden (`energy-burden` feed, #1110): % of median household income
 *  (Census B19013) spent on residential electricity + heating (EIA). A fully `[derived]`
 *  consumer-impact metric — every figure carries its citation. */
export interface EnergyBurden {
  area: string;
  area_name: string;
  median_household_income: ProvenancedValue; // connector (Census B19013)
  avg_household_kwh_yr: ProvenancedValue; // assumption
  residential_electricity_price: ProvenancedValue; // connector (EIA)
  electricity_annual_cost: ProvenancedValue; // derived
  electricity_burden_pct: ProvenancedValue; // derived
  avg_household_mcf_yr: ProvenancedValue; // assumption
  residential_gas_price: ProvenancedValue; // connector (EIA)
  gas_annual_cost: ProvenancedValue; // derived
  gas_burden_pct: ProvenancedValue; // derived
  combined_annual_cost: ProvenancedValue; // derived: electricity + gas $/yr
  combined_burden_pct: ProvenancedValue; // derived
  method?: string;
  caveats?: string[];
}

/** One annual point on an EIA series (`consumer-energy` feed): `period` + native-unit `value`.
 *  Provenance is carried once at the series level, not repeated per point (`bosc.economics.model`). */
export interface EnergyPricePoint {
  period: string; // "2023" (annual) or "2023-12"
  value: number; // native units — see the series' `value.unit`
}
/** One EIA consumer energy-price (or sales) series, with its full annual history. */
export interface ConsumerEnergyPrice {
  series_id: string;
  label: string;
  fuel: "electricity" | "natural_gas";
  metric: "price" | "sales";
  period: string; // latest period; mirrors points[-1].period
  area: string;
  value: ProvenancedValue; // latest point; native units in `.unit`
  points: EnergyPricePoint[]; // full annual series, oldest→newest
}
/** The committed EIA consumer energy-cost reference (`consumer-energy` feed). */
export interface ConsumerEnergyCosts {
  area: string;
  area_name: string;
  prices: ConsumerEnergyPrice[];
  source?: string;
  note?: string;
}

/**
 * The facility demand → consumer-price-pressure sensitivity (`economics-demand-pressure` object
 * feed; `bosc.economics.model.FacilityDemandPressure`, #1105). Facility-gated — absent for a site
 * with no documented campus.
 *
 * Read the registers, not just the numbers (#1642, E2): `demand_share_pct` and
 * `households_equivalent` are the EIA-cited headline; the `price_pressure_pct_*` band is a
 * deliberately STYLIZED screening sensitivity off a stated transmission coefficient — never a
 * forecast of anyone's bill, and the campus buys at wholesale, not the residential price shown.
 * `caveats` carries that discipline as data; render it, don't drop it.
 */
export interface FacilityDemandPressure {
  area: string;
  facility_draw_mw: ProvenancedValue; // derived from PowerBasis.facility_draw (#87); carries low/high
  load_factor: ProvenancedValue; // assumption
  annual_consumption_gwh: ProvenancedValue; // derived
  state_retail_sales_gwh: ProvenancedValue; // connector (EIA)
  demand_share_pct: ProvenancedValue; // derived — the defensible headline
  avg_household_kwh_yr: ProvenancedValue; // assumption
  households_equivalent: ProvenancedValue; // derived — the defensible headline
  residential_price: ProvenancedValue; // connector (EIA); the consumer reference, NOT the campus bill
  transmission_coefficient: ProvenancedValue; // assumption (banded)
  price_pressure_pct_low: ProvenancedValue; // derived — STYLIZED
  price_pressure_pct_high: ProvenancedValue; // derived — STYLIZED
  method?: string;
  caveats?: string[];
}

// --- economics-scenarios: the economic argument as bands (#1665, epic #1659 ME-F) ---

/**
 * A low/central/high band — the deliverable, never a point estimate. The Python model
 * (`watermark.economics.model.ScenarioBand`) refuses `low == high`, so a consumer can rely on
 * `high > low` and on `central` lying inside. `dist` says how the interior is shaped:
 * `profiles` means the band is the ENVELOPE of the discrete scenario corners, so no distribution
 * is asserted between them — don't sample it as if one were.
 */
export interface ScenarioBand {
  low: number;
  central: number;
  high: number;
  unit: string; // "usd" | "usd_per_job" | "fraction" | "jobs" | "MW_per_job" | "x" | …
  dist: "triangular" | "uniform" | "profiles";
}

/** One published source pooled into a scenario axis's band. */
export interface ScenarioSource {
  name: string;
  year?: number | null;
  url?: string | null;
  contributes?: string;
}

/**
 * One cited driver of the economic argument. `band` is null for a **corroboration** axis that
 * asserts no range of its own (a qualitative finding from other jurisdictions) — render those as
 * context, never as a magnitude. `site_status` (`open` | `comparative` | `context`) is what keeps
 * an industry range from being read as a fact about this campus; surface it beside the band.
 */
export interface ScenarioAxis {
  key: string;
  label: string;
  question: string; // the [open] question the axis bears on — an axis sharpens, never answers
  band?: ScenarioBand | null;
  tag: FactStatus; // never "verified" — the model refuses it
  confidence: "low"; // likewise fixed low
  site_status: string;
  drives?: string[];
  basis?: string;
  sources?: ScenarioSource[];
  resolving_record?: string | null;
}

/** One discrete what-if corner: the two knobs turned, and the ledger priced on them. */
export interface ScenarioProfile {
  key: string; // "stated" | "equipment" | "hyperscale" | "govcloud"
  label: string;
  note?: string;
  basis?: string;
  building_share: number;
  jobs: number;
  abatement_usd: number;
  kept_usd: number;
  exemption_usd: number;
  net_subsidy_usd: number;
  abatement_per_job_usd: number;
  net_subsidy_per_job_usd: number;
}

/** One ledger line as a band across the scenario corners. */
export interface ScenarioLine {
  key: string;
  label: string;
  band: ScenarioBand;
  tag: FactStatus;
  confidence: "low";
  note?: string;
  resolving_record?: string | null;
}

/** A load-bearing figure the record does not fix, plus the record that would collapse its band. */
export interface WithheldInput {
  key: string;
  label: string;
  band: ScenarioBand;
  tag: FactStatus;
  confidence: "low";
  why?: string;
  resolving_record?: string;
}

/** One named modeling constant, carrying its citation and register. */
export interface ScenarioConstant {
  key: string;
  label: string;
  value: ProvenancedValue;
}

export interface ExpansionEconomicsCase {
  it_mw: number;
  facility_mw: number;
  annual_gwh: number;
  energy_usd_year: number | null;
  capacity_usd_year: number | null;
  it_mw_per_stated_job: number;
  staffing: ScenarioBand | null;
  forgone_property_usd_mwh: ScenarioBand;
  retained_property_usd_mwh: ScenarioBand;
}

/**
 * The economic argument as disciplined scenario bands (`economics-scenarios` object feed;
 * `watermark.economics.model.EconomicScenarios`, #1665 ME-F). The typed replacement for figures
 * this frontend used to hardcode (`craProfiles.ts`) and the docs used to carry as prose.
 *
 * INSTRUMENT-gated: absent for a site with no abatement agreement on the record, which is why a
 * peer's report locks and asks for its own agreement instead of being priced off another county's
 * mills. `tag` is always `open` and `confidence` always `low` — a scenario here structurally
 * cannot be an assertion, and the `govcloud` profile in particular is a labeled counterfactual,
 * NOT a claim the facility does defense work. Render `disclaimer`; don't drop it.
 */
export interface EconomicScenarios {
  service_expansion?: {
    need: string;
    source: string;
    attribution: "[inference]";
    tag: "open";
    confidence: "low";
    load_factor: number;
    energy_usd_mwh: ProvenancedValue | null;
    capacity_usd_mw_day: ProvenancedValue | null;
    baseline: ExpansionEconomicsCase;
    initial: ExpansionEconomicsCase;
    ultimate: ExpansionEconomicsCase;
  } | null;
  site: string;
  site_name: string;
  instrument: string; // the abatement agreement this prices, named
  instrument_record: string; // the committed extraction it is read from
  tag: "open";
  confidence: "low";
  constants?: ScenarioConstant[];
  withheld?: WithheldInput[];
  axes?: ScenarioAxis[];
  profiles?: ScenarioProfile[];
  lines?: ScenarioLine[];
  load_per_job?: ScenarioLine | null; // null where the site has no derivable power basis
  method?: string;
  disclaimer?: string;
  caveats?: string[];
}

// --- grid: the per-site grid backdrop (object feed; bosc.grid.model, #94 / GP-E #1642) ---

/**
 * A non-numeric identification carrying provenance (`bosc.grid.model.CitedFact`) — the string
 * analogue of {@link ProvenancedValue}. A serving utility is *cited*, never asserted, so
 * `citation` is always populated; `source` maps onto the same evidence discipline
 * (`document`/`connector` → verified, `reference`/`assumption` → asserted).
 */
export interface CitedFact {
  value: string;
  source: SourceKind;
  citation: string;
  confidence?: Confidence;
}

/** EIA-861 annual profile for the serving utility (`bosc.grid.model.UtilityProfile`). */
export interface UtilityProfile {
  utility: string;
  ownership?: string; // EIA-861 ownership ("Investor Owned" / "Municipal" / "Cooperative"); "" if unread
  eia_source?: string;
  retail_sales_gwh: ProvenancedValue; // THE utility denominator — the figure `gridLoad.ts` used to hardcode
  customers?: ProvenancedValue | null;
  avg_price_cents_kwh?: ProvenancedValue | null;
}

/** EIA-930 annual profile for the balancing authority / RTO (`bosc.grid.model.BalancingAuthorityProfile`). */
export interface BalancingAuthorityProfile {
  ba: string;
  eia_source?: string;
  annual_load_gwh: ProvenancedValue;
}

/** The campus load as a share of utility / BA / state load (`bosc.grid.model.GridLoadShare`). */
export interface GridLoadShare {
  campus_load_mw: ProvenancedValue; // total facility draw, central (#87)
  load_factor: ProvenancedValue; // assumption
  annual_consumption_gwh: ProvenancedValue; // derived
  utility_retail_gwh: ProvenancedValue;
  ba_load_gwh: ProvenancedValue;
  state_retail_gwh: ProvenancedValue;
  share_of_utility_pct: ProvenancedValue; // derived
  share_of_ba_pct: ProvenancedValue; // derived
  share_of_state_pct: ProvenancedValue; // derived — the most robust (connector-sourced denominator)
}

/** The cited electric-service chain (`bosc.grid.model.ServingUtility`): who delivers retail power,
 *  within which balancing authority, under which regulator. */
export interface ServingUtility {
  utility: CitedFact;
  holding_company: CitedFact;
  balancing_authority: CitedFact;
  rto: CitedFact;
  retail_regulator: CitedFact;
  note?: string;
  /** True when `utility` is the county's EIA-861 BENCHMARK utility, not the campus's own retail
   *  utility — every share struck against it is a share of the benchmark. Absent ⇒ false. */
  county_benchmark?: boolean;
}

/**
 * The per-site **grid backdrop** (`grid` object feed; `bosc.grid.model.GridProfile`, #1642 E1).
 *
 * A backdrop-floor read: it describes the *place*, not any campus proposed on it — so
 * `load_share` is **null** for a site with no disclosed facility rather than a fabricated share.
 * This feed is why the presentation tier no longer needs Lima's denominators as literals: read
 * `utility_profile.retail_sales_gwh` / `ba_profile.annual_load_gwh` /
 * `load_share.state_retail_gwh` from here (see `gridBackdrop.ts`).
 */
export interface GridProfile {
  serving_utility: ServingUtility;
  utility_profile: UtilityProfile;
  ba_profile: BalancingAuthorityProfile;
  load_share?: GridLoadShare | null;
  note?: string;
}

// --- network: the cross-site basin synthesis (object feed; bosc.network, #308/#323) ---
export interface NodeScreen {
  npdes: string;
  discharger: string;
  receiving_water?: string | null;
  design_flow_mgd?: number | null;
  dilution_ratio?: number | null;
  flag?: string | null; // ok | tight | violation (when screened)
  status: string; // screened | no_receiving_water | no_7q10 | no_design_flow | not_in_inventory
  detail?: string;
}
export interface NodeGrid {
  utility?: string | null;
  ownership?: string | null;
  holding_company?: string | null;
  balancing_authority?: string | null;
  retail_regulator?: string | null;
  avg_price_cents_kwh?: number | null;
}
export interface NodeEconomy {
  year?: number | null;
  total_employment?: number | null;
  employment_change_pct?: number | null;
  population?: number | null;
  manufacturing_lq?: number | null;
  information_lq?: number | null;
}
export interface NodeToxics {
  facility_count?: number | null;
  top_emitter?: string | null;
  vintage_last_year?: number | null;
}
/** A disclosed facility's real-world lifecycle stage (`watermark.sites.FacilityLifecycle`, #1628,
 *  extended in #2418). The first five are the progress line the status rail walks; `live` is in
 *  service in whole or in part, `operating` is the disclosed build complete and in service. The
 *  last three are ENDED stages: the project stopped, and the stage says how. Read off the bundle,
 *  not a hardcoded dict. Member order is the Python enum's, and a Python test compares the two. */
export type FacilityStatus =
  | "investigation"
  | "confirmed"
  | "construction"
  | "live"
  | "operating"
  | "withdrawn"
  | "rejected"
  | "decommissioned";

/** The disclosed data-center end-use archetype (`bosc.sites.DcEndUse`) — the SAME vocabulary as the
 *  end-use explorer's `DcKey`, aliased (not re-typed) so the two can never drift (#1628 review).
 *  `null`/absent ⇒ the end use is `[open]` (never asserted). */
export type FacilityEndUse = import("./endUse").DcKey;

export interface NodeActivity {
  has_disclosed_facility: boolean;
  facility_count?: number;
  facility_status?: FacilityStatus | null;
  operator?: string | null;
  end_use?: FacilityEndUse | null;
  it_load_mw?: number | null;
  summary?: string;
}

/** What KIND of facility a `facility` row describes (`bosc.sites.FacilityKind`, #1664). Defaults
 *  to `data_center` — every row before the enclave seam — so this discriminates rather than
 *  reclassifies. A `federal_installation` carries NONE of the data-center columns (they are
 *  forbidden at the model level): read its land/water/wastewater/toxics off the `enclave` feed,
 *  and never read its absent `it_load_mw` as a campus whose MW is merely undisclosed.
 *  A `steam_electric_station` (2.29.0) has its own NPDES record and no campus dimensions.
 *  A `paper_mill` (2.27.0, #2418) is a mill grounded by its own issued discharge permit. It
 *  carries none of those columns either, and `campusToSize` refuses it. */
export type FacilityKind =
  | "data_center"
  | "federal_installation"
  | "steam_electric_station"
  | "treatment_works"
  | "battery_manufacturer"
  | "paper_mill";

/** How a facility's PER-ENGINE genset rating is grounded (`bosc.sites.GensetRatingBasis`, #1771).
 *
 *  The genset count is a verbatim permit disclosure everywhere it appears; the rating is not, and
 *  the backup total inherits whichever grade this carries. `draft_only` — stated on the draft
 *  public notice and redacted as CBI in the issued permit (Lima's ~2,750 ekW): still a record
 *  figure, `[verified: draft]`, and the redaction is the story. `draft_pending` — stated on a
 *  draft whose final has NOT issued (Sidney's draft PTI P0141118): also `[verified: draft]`, but
 *  nothing is redacted because there is no issued permit, so it must never render the withheld-
 *  record story. `derived` — the permit states no
 *  electrical rating at all and the figure is back-derived (Fort Wayne, from heat input):
 *  `[inference]`, so a total resting on it is never rendered as verified. */
export type GensetRatingBasis = "disclosed" | "draft_only" | "draft_pending" | "derived";

export interface BuildingPlan {
  candidates?: (BuildingPlan["equipment"][number] & { plan_use: string; scenario: string })[];
  context_plan?:
    | (Pick<BuildingPlan, "document" | "record" | "page" | "caption"> & {
        note: string;
        references: Record<string, string>;
        alternatives: string;
        areas: (BuildingPlan["equipment"][number] & { possible_unit?: string | null })[];
      })
    | null;
  imagery?: {
    corners: [[number, number], [number, number], [number, number]];
    scenes: Record<string, string>;
  } | null;
  scope_note?: string | null;
  project_url?: string | null;
  registration?: {
    origin: [number, number];
    latitude: number;
    longitude: number;
    bearing: number;
    metres_per_pixel: number;
    basis: string;
    record?: string | null;
  } | null;
  document: string;
  record: string;
  page: number;
  caption: string;
  citation: string;
  outlines: Record<string, [number, number][]>;
  north: "up" | "left";
  equipment: { label: string; detail: string; rings: [number, number][][] }[];
}

/** A project point as reported by a cited instrument. */
export interface FacilityPoint {
  latitude: number;
  longitude: number;
  citation: string;
}

export interface FacilityBoundary {
  basis: "holding" | "tax_map" | "rezoning" | "federal";
  identifiers: string[];
  citation: string;
}

export interface TowerCase {
  makeup: ProvenancedValue;
  evaporation: ProvenancedValue;
  blowdown: ProvenancedValue;
  four_cycle_blowdown: ProvenancedValue;
  supply: WaterBudget | null;
}

export interface GridPollutant {
  annual_lb_mwh: ProvenancedValue;
  baseline: ProvenancedValue;
  initial: ProvenancedValue;
  ultimate: ProvenancedValue;
}

export interface ExpansionCase {
  service_mw: number;
  it_low_mw: number;
  it_mw: number;
  it_high_mw: number;
  annual_gwh: number;
}

export interface HB176Assessment {
  as_of: string;
  incentive: string;
  outstanding: string;
  geography: string;
  environment: string;
  analysis_url: string;
  records_url: string;
}

/** One disclosed facility — the `facility` feed row (`watermark.site.feeds.FacilityItem`). */
export interface FacilityItem {
  /** Instrument coordinates and feature selectors are independent of town viewports. */
  project_points?: FacilityPoint[];
  map_boundary?: FacilityBoundary | null;
  key: string;
  name: string;
  is_primary: boolean;
  status: FacilityStatus;
  /** Ended stages only (2.24.0): the furthest progress stage the project reached, and the
   *  citation for the ending. An ended row keeps its disclosed figures as the record of what was
   *  proposed; take a facility to size from `campusToSize`, never from this row directly. */
  status_reached?: FacilityStatus | null;
  status_citation?: string | null;
  kind?: FacilityKind;
  /** Industrial permits held directly, separate from a treatment provider's permit. */
  npdes_permits?: string[];
  npdes_citation?: string | null;
  indirect_discharge?: {
    permit: string;
    receiving_plant: string;
    receiving_plant_permit: string;
    citation: string;
  } | null;
  operator?: string | null;
  operator_citation?: string | null;
  end_use?: FacilityEndUse | null;
  end_use_citation?: string | null;
  facility_type?: string | null;
  hb176_federal_lease?: string | null;
  hb176_assessment?: HB176Assessment | null;
  hb176?:
    | (HB176Assessment & {
        scenario_mw: number;
        scenario_basis: string;
        scenario_years: number;
      })
    | null;
  infrastructure?: {
    instrument: "permit" | "executed_utility_agreement";
    party: string;
    metric: string;
    quantity: number;
    unit: "generators" | "gal/day" | "acres";
    citation: string;
    source_url: string;
    scope: string;
  } | null;
  service_expansion?: {
    need: string;
    source: string;
    attribution: "[inference]";
    pue_low: number;
    pue: number;
    pue_high: number;
    load_factor: number;
    initial: ExpansionCase;
    ultimate: ExpansionCase;
    air?: {
      subregion: string;
      year: number;
      baseline_gwh: ProvenancedValue;
      co2e: GridPollutant;
      nox: GridPollutant;
      so2: GridPollutant;
    } | null;
    water?: {
      wue: ProvenancedValue;
      cycles: ProvenancedValue;
      pump_capacity: ProvenancedValue | null;
      baseline: TowerCase;
      initial: TowerCase;
      ultimate: TowerCase;
    } | null;
  } | null;
  design_capacity?: { mw: number; applicant: string; record_relpath: string; citation: string } | null;
  it_load_mw?: number | null;
  it_load_low_mw?: number | null;
  it_load_high_mw?: number | null;
  // The two IT-load groundings stay distinct so permit-grounded vs screening-bracket is a typed
  // discriminant, not a prose regex (#1697 / #1628 review): exactly one is set on a disclosed load.
  air_permit_citation?: string | null;
  air_permit_relpath?: string | null;
  it_load_citation?: string | null;
  /** The grade of the LOAD alone (2.30.0, #1837); null = the load is open. The manifest's `facility`
   *  domain cannot stand in for it: a documented cooling method lifts that to `live` too. */
  it_load_grounding?: "permit" | "disclosure" | "screening" | "reference" | null;
  // The disclosed backup fleet (#1771). `genset_total_mw` is the CITED total, transcribed from
  // the record — Lima's `~313 MW`, not the components' 313.5 product — with the transcription
  // marker as data. Null total = no total is on this fleet's record, so a consumer that needs
  // one derives it from count × rating and must label it derived. `genset_rating_basis` grades
  // the per-engine rating (`draft_only` = on the draft, CBI-redacted in the issued permit;
  // `draft_pending` = on a draft whose final has not issued;
  // `derived` = back-derived from heat input) so a consumer can grade the backup figure without
  // reading permit prose.
  genset_count?: number | null;
  genset_mw?: number | null;
  genset_rating_basis?: GensetRatingBasis | null;
  genset_total_mw?: number | null;
  genset_total_approximate?: boolean;
  genset_total_citation?: string | null;
  gross_floor_area_sqft?: number | null;
  disclosed_investment_usd?: number | null;
  disclosure_citation?: string | null;
  cooling_model: CoolingModel;
  cooling_model_source: "document" | "connector" | "reference" | "assumption";
  cooling_model_citation: string;
  /** The cooling-water intake an instrument states for this facility (2.30.0, #1837). */
  makeup_mgd?: number | null;
  makeup_citation?: string | null;
  /** Cooling discharge basis. A capacity ceiling must never be read as a flow. */
  blowdown_mgd?: number | null;
  blowdown_citation?: string | null;
  blowdown_is_ceiling?: boolean | null;
  parcels_relpath?: string | null;
  footprint_relpath?: string | null;
  /** Full instrument inventory. genset_count may cover a smaller modeled fleet. */
  equipment?: {
    record: string;
    generators: number;
    generator_groups: Record<string, number>;
    hall_layout?: {
      reference_hall: string;
      generator_row: string;
      tower_row: string;
      hall_evidence: Record<string, string>;
      generator_groups: string[];
      tower_groups: Record<string, number>;
      basis: string;
    } | null;
    towers: number | null;
    scope: string;
  } | null;
  building_plan?: BuildingPlan | null;
  equipment_plan?: BuildingPlan | null;
  building_footprint_acres?: number | null;
  building_footprint_citation?: string | null;
}

/** The manifest's compact facility block (`bosc.site.feeds.FacilitySummary`, #1628) — the primary
 *  campus's lifecycle status + the facility count, the per-slug source the badge reads. */
export interface FacilitySummary {
  status: FacilityStatus;
  /** Set only when `status` is an ended stage (2.24.0): how far the project got. */
  status_reached?: FacilityStatus | null;
  count: number;
  primary_name: string;
  primary_operator?: string | null;
  primary_kind?: FacilityKind;
  primary_end_use?: FacilityEndUse | null;
}
export interface WatershedNode {
  slug: string;
  place: string;
  county: string;
  huc8: string;
  receiving_water: string;
  drainage_path: string[];
  subtree: string; // Auglaize | Tiffin | Maumee mainstem
  downstream: string; // the collector node it drains into, or the basin sink
  regime: string; // receiving-water taxonomy
  screen: NodeScreen;
  grid: NodeGrid;
  economy: NodeEconomy;
  toxics: NodeToxics;
  activity: NodeActivity;
}
export interface BasinNetwork {
  sink: string;
  shared_constraint: string;
  generated_at?: string | null;
  nodes: WatershedNode[];
}

// --- routed storm hydrograph (#1184) ------------------------------------------------------
// The loop's design-storm hydrograph routed down the cited confluence graph via Muskingum-Cunge:
// how much a channel attenuates + lags one reach's inflow peak. Mirrors the Python
// `watermark.hydrology.model.ReachRouting`.
export interface ReachRouting {
  node_id: string;
  name: string;
  length_ft: number;
  slope: number;
  inflow_peak_cfs: number;
  inflow_time_to_peak_hr: number;
  outflow_peak_cfs: number;
  outflow_time_to_peak_hr: number;
  attenuation_pct: number; // peak reduction across the reach, >= 0
  lag_hr: number; // delay in time-to-peak across the reach, >= 0
  subreaches?: number; // series Courant≈1 sub-reaches the reach was split into (WS-09 / #1609)
  courant?: number; // sub-reach Courant number c·Δt/Δx — routing validity flag, ≈ 1
}

// The `routed-hydrograph` object feed — the routed outlet hydrograph vs. the naive summed
// (un-routed) one, plus the per-reach attenuation/lag. Mirrors `RoutedHydrographNetwork`.
export interface RoutedHydrographNetwork {
  tier: "tier0";
  scenario: string;
  site: string; // the loop's site label (e.g. "Lima")
  return_period_yr: number;
  storm_depth_in: number;
  dt_hr: number;
  times_hr: number[];
  outlet_hydrograph_cfs: number[]; // routed at the outlet
  summed_hydrograph_cfs: number[]; // naive superposition of local inflows (un-routed)
  routed_peak_cfs: number;
  summed_peak_cfs: number;
  peak_attenuation_pct: number; // 100 * (summed_peak - routed_peak) / summed_peak
  routed_time_to_peak_hr: number;
  summed_time_to_peak_hr: number;
  lag_hr: number; // routed_time_to_peak - summed_time_to_peak
  reaches: ReachRouting[];
  warnings: string[];
}

// --- air dispersion field (GPU field/flow viz, epic #1237 / #1232) ------------------------
// The gridded AERMOD concentration surface the deck.gl FieldLayer renders. Distinct from the
// `air-dispersion` NAAQS *screen* feed. Mirrors `bosc.site.feeds.DispersionField`.

/** The receptor-grid geometry in AERMOD model metres (source at the origin, X=east, Y=north). */
export interface DispersionGrid {
  nx: number;
  ny: number;
  dx_m: number;
  dy_m: number;
  x0_m: number; // SW-corner easting, relative to the source at (0, 0)
  y0_m: number; // SW-corner northing
}

/** The model grid's WGS84 corner box — a deck.gl `[west, south, east, north]` bounds box. */
export interface DispersionGeoRef {
  crs: string; // "WGS84 (EPSG:4326)"
  source_lon: number;
  source_lat: number;
  sw_lon: number;
  sw_lat: number;
  ne_lon: number;
  ne_lat: number;
}

/** One averaging period's gridded surface + its NAAQS reference line. */
export interface DispersionPeriodField {
  residential_values?: number[]; // same order as residential.points, never the grid
  onsite?: [number, number][];
  boundary_values?: (number | null)[];
  averaging_period: string; // AERMOD AVE token: "1" | "8" | "24" | "ANNUAL" | ...
  values: (number | null)[]; // µg/m³, row-major `values[iy * nx + ix]`; null = no receptor
  max_conc_ug_m3: number | null;
  naaqs_ug_m3: number | null;
  /** peak > standard — a screening flag, not a violation. `null` when there is no peak or no
   *  standard to compare: a field nothing was modeled for never reads "not over". */
  exceeds_naaqs: boolean | null;
}

/**
 * A gridded AERMOD dispersion surface for one pollutant (`bosc.site.feeds.DispersionField`).
 * `provenance` is fixed to `"assumption"` — the permit redacts the genset stack as CBI, so every
 * concentration is `[inference]`, never `[verified]`. `available` is false (with empty `values`)
 * when the AERMOD binary/met was absent: the geometry/geo_ref/NAAQS lines are real, nothing faked.
 */
export type RowCase = "compact" | "apart" | "turned" | "north-compact" | "north-apart" | "north-turned";
export type AxisCase = "ew" | "ns" | "north-ew" | "north-ns";
export type PlacementCase = "north" | "spread" | "north-spread" | RowCase | AxisCase;
export interface PlacementExperiment {
  plume_sha256?: string | null;
  row_geometry?: {
    per_row: number;
    compact_gap_m: number;
    pitch_m: number;
    angle_deg: number;
    centers_m: [number, number][];
    hub_move_m: number;
  } | null;
  north_m: number;
  east_m: number;
  halls: number;
  main_units: number;
  hub_id: string;
  cases: { case: PlacementCase; sources_m: [number, number][]; index: WindowIndex; run: DispersionRun }[];
}
export interface DispersionField {
  placement?: PlacementExperiment | null;
  wind?: ([number, number] | null)[];
  windows?: { halls: number; run: DispersionRun; index: WindowIndex }[];
  schedules?: {
    schedule: string;
    weather?: {
      day: string;
      season: string;
      mean_speed_ms: number;
      mean_from_deg: number;
      direction_consistency: number;
      hourly: [number, number][];
    } | null;
    year: number;
    basis: string;
    run: DispersionRun | null;
    residential_run: DispersionRun | null;
    periods: DispersionPeriodField[];
    screens: ConcentrationScreen[];
    layouts: HallField[];
  }[];
  residential_run?: DispersionRun | null;
  residential?: {
    site: string;
    source: string;
    query: string;
    credit: string;
    retrieved: string;
    extent: [number, number, number, number];
    points: [number, number, number, string, number][];
  } | null;
  boundary_m?: [number, number][];
  sources_m?: [number, number][];
  screens?: ConcentrationScreen[];
  layouts?: HallField[];
  site: string;
  pollutant: string;
  unit: string; // "ug/m3"
  provenance: "assumption";
  available: boolean;
  grid: DispersionGrid;
  geo_ref: DispersionGeoRef;
  periods: DispersionPeriodField[];
  stack_is_assumption: boolean;
  engine_version: string;
  caveats: string[];
  note: string;
}

// --- air-dispersion NAAQS screen (committed-run path, contract 2.18.0; `run.parts` 2.19.0) ---
// Mirrors `watermark.air.aermod.dispersion.DispersionResult`, the parts the pages read. A row
// carries screens only when a committed AERMOD run is published; `run` says which run and
// whether it is still `current` (a `stale` one publishes no screens).

/** One averaging period screened against its NAAQS, over ambient receptors. */
export interface HallField {
  residential_run?: DispersionRun | null;
  source_ids: string[];
  assumptions: string[];
  halls: string[];
  sources_m: [number, number][];
  hub_id: string;
  fleet_emission_g_s: number;
  provenance: "assumption";
  run: DispersionRun | null;
  periods: DispersionPeriodField[];
  screens: ConcentrationScreen[];
}

export interface ConcentrationScreen {
  peak_x_m?: number | null;
  peak_y_m?: number | null;
  pollutant: string;
  averaging_period: string;
  max_conc_ug_m3: number;
  statistic: string;
  rank: number | null;
  naaqs_ug_m3: number | null;
  naaqs_species: string | null;
  pct_of_naaqs: number | null;
  /** `null` when the period has no standard; `false` only means "compared, and not over". */
  exceeds_naaqs: boolean | null;
  peak_at_domain_edge: boolean;
  in_property_max_ug_m3: number | null;
}

/** The committed run a row was read from (`watermark.air.aermod.runs.DispersionRun`). */
export interface DispersionRun {
  state: "current" | "stale";
  reasons: string[];
  artifact: string;
  run_date: string; // ISO date
  engine: { version: string; binary_sha256: string };
  deck: { name: string; sha256: string };
  met: {
    year: number | null;
    surface_wban: string;
    upperair_wmo: string;
    aermet_version: string;
    surface_characteristics: { method: string; standing: string; citation: string; detail: string };
  };
  /** AERMOD's own `MODELING OPTIONS USED` line, and the terrain option in it. */
  terrain: string;
  model_options: string[];
  warnings: number;
  /** `warnings`, by AERMOD message code (`aermod.out` itself is not committed). */
  warning_tally: { code: string; pathway: string; count: number; first: string }[];
  /**
   * How the run was executed (contract 2.19.0): empty for one AERMOD execution, else one entry
   * per execution, each over a subset of the deck's receptors. The committed plotfiles are the
   * same artifact either way; for a run made in parts `warnings` is the whole deck's count.
   */
  parts: {
    receptors: number;
    deck_sha256: string;
    output_sha256: string;
    warnings: number;
    plotfiles: Record<string, string>; // averaging period → sha256 of the part's own plotfile
  }[];
  synthetic: boolean;
}

/** The standard one averaging period is screened against: the basis, carried run or no run. */
export interface ScreenStandard {
  averaging_period: string;
  statistic: string;
  naaqs_ug_m3: number;
  naaqs_species: string;
}

/** One pollutant's screen row of the `air-dispersion` feed. */
export interface DispersionResult {
  stack?: Record<
    "height_m" | "diameter_m" | "exit_velocity_ms" | "exit_temp_k",
    { value: number; unit: string }
  >;
  site: string;
  pollutant: string;
  available: boolean;
  engine_version: string;
  run: DispersionRun | null;
  stack_is_assumption: boolean;
  modeled_sources: number;
  averaging_periods: string[];
  standards: ScreenStandard[];
  screens: ConcentrationScreen[];
  any_naaqs_exceeded: boolean | null;
  caveats: string[];
  note: string;
}

// --- reach-network centerlines (GPU flow viz, epic #1237 / #1235) --------------------------
// The real river-centerline geometry the deck.gl FlowLayer advects particles over. Mirrors
// `bosc.site.feeds.ReachNetwork`. Verbatim NHDPlus (USGS NLDI), keyed by `node_id` so the
// FlowMap island joins each reach's flow magnitude (routed-hydrograph) and deficit state
// (hydrology-scenarios) by node — this feed carries geometry only.

/** One reach node's river centerline — a downstream-oriented (lon, lat) polyline. */
export interface ReachLine {
  node_id: string; // the network.yaml node id (join key into routed-hydrograph / scenarios)
  name: string;
  receiving_water?: string | null;
  downstream?: string | null; // the node this reach drains into (null at the outlet)
  length_km: number;
  coordinates: [number, number][]; // (lon, lat), ordered head → downstream
}

/** The reach network's river-centerline geometry (`bosc.site.feeds.ReachNetwork`). */
export interface ReachNetwork {
  site: string;
  crs: string;
  reaches: ReachLine[];
  note: string;
  caveats: string[];
}

// --- water seasonal evaporation / net-atmospheric-withdrawal field (epic #1237 / #1236) ----
// The seasonal climograph the deck.gl FieldLayer renders as a cartesian month-axis strip. The
// field scalar is net atmospheric withdrawal (reference ET0 - precip, mm/day). Mirrors
// `bosc.site.feeds.SeasonalField`.

/** One month of the seasonal climograph: the climate drivers + the low-flow screen. */
export interface SeasonalMonthCell {
  month: string; // JAN..DEC
  growing_season: boolean; // ET0 > precip this month
  et0_mm_day: number;
  precip_mm_day: number;
  net_atmospheric_mm_day: number; // ET0 - precip — the field scalar
  low_flow_cfs: number; // the cited design low flow applied this month
  low_flow_basis: string; // "30Q10 summer" | "7Q10 annual"
  consumptive_cfs: number; // this month's net consumptive draw
  multiple: number | null; // draw / low_flow (null when the floor is 0)
}

/**
 * The seasonal evaporation / net-atmospheric-withdrawal climograph (`bosc.site.feeds.SeasonalField`).
 * `provenance` is fixed to `"reference"` — the climograph is the cited NASA POWER normals + FAO-56
 * ET0. The per-month `multiple` overlays the *modeled* buildout draw against the cited seasonal low
 * flow, so that read alone is `[inference]` (surfaced in the SSR table/probe, not the mm/day raster).
 * `available` is false (with empty `months`) when the climate/scenario inputs were absent.
 */
export interface SeasonalField {
  site: string;
  scenario: string;
  cooling_model: string | null;
  unit: string; // "mm/day" — the field scalar's unit
  provenance: "reference";
  available: boolean;
  consumptive_cfs: number | null; // the headline draw screened (cfs)
  annual_7q10_cfs: number | null;
  summer_30q10_cfs: number | null;
  one_q10_cfs: number | null;
  annual_multiple: number | null; // draw / annual 7Q10
  summer_multiple: number | null; // draw / summer 30Q10 — the seasonal headline
  growing_season_months: string[];
  months: SeasonalMonthCell[];
  caveats: string[];
  note: string;
}

// --- boom-origin hypotheses + their evidence cells (#308) --------------------------------
/** One reading of the boom — content of a directory hypothesis (`bosc.hypotheses.Hypothesis`). */
export interface HypothesisItem {
  id: string; // "water" | "defense" | "surveillance"
  number: string; // "H1" | "H2" | "H3"
  name: string;
  /**
   * The question the hypothesis exists to answer (contract 1.52.0, #1917) — interrogative, and
   * what every surface leads with. `claim` is the CANDIDATE ANSWER under test and
   * `predicted_evidence` its answer key; the three are not interchangeable.
   *
   * Optional here, and required in the Python model, on purpose: a bundle exported before 1.52.0
   * carries no `question`, and the frontend builds against whatever is committed. Consumers fall
   * back to `claim` — the same sentence in the indicative — rather than rendering a blank.
   */
  question?: string;
  claim: string;
  thesis: string;
  status: "reference" | "emerging";
  signals: string[];
  groups: string[];
  fields: string[];
  related_docs: string[];
  predicted_evidence: string[];
}

/** One (site x hypothesis) evidence cell (`bosc.hypotheses.HypothesisAssessment`). */
export interface HypothesisAssessmentItem {
  site: string;
  hypothesis: string;
  signal?: string | null;
  tag: import("./evidence").TagKind; // the canonical evidence vocabulary (#579)
  sub_thesis?: string | null; // investigative-frame tag (#905): coercion | end-use | capture | opacity | nexus
  group?: string | null;
  fields: Record<string, string>;
  citations: Citation[];
}

// --- open-questions feed (`bosc.site.feeds.OpenQuestionItem`, issue #1568, epic #1560 wk B) ---
/** Where a still-open question was aggregated from: a `leads`-board row or a hypothesis-matrix cell. */
export type OpenQuestionOrigin = "lead" | "hypothesis";

/**
 * One unanswered question in the corpus — an `[open]`-tagged lead or hypothesis cell.
 *
 * A **projection** feed (`bosc.site.open_questions`), not a new extraction: it aggregates every
 * still-open thread the bundle already ships — the `[open]`-tagged rows of the `leads` board and
 * the `[open]`-tagged cells of the `hypothesis-assessments` matrix — into one flat, provenanced
 * list (an `[inference]` lead, a labelled reading rather than a gap, is deliberately excluded, so
 * every row is `[open]`). The lead-derived fields (`kind`/`status`/`issue`) are present only for
 * `origin === "lead"`; the hypothesis-derived fields (`hypothesis`/`hypothesis_label`/`signal`)
 * only for `origin === "hypothesis"`.
 */
export interface OpenQuestionItem {
  /** Stable id: the lead id, or `hyp:<hypothesis>:<site>` for a matrix cell. */
  id: string;
  origin: OpenQuestionOrigin;
  /** The open question — the lead title, or a synthesized cell prompt. */
  question: string;
  /** One honest paragraph of context (never fabricated). */
  detail: string;
  /** The real provenance citation — where this gap is recorded. */
  source: string;
  // lead-derived context (present when origin === "lead") — the lead:kind:* / lead:status:* vocab.
  kind?: import("./leads").LeadKind | null;
  status?: import("./leads").LeadStatus | null;
  issue?: number | null;
  // hypothesis-derived context (present when origin === "hypothesis").
  hypothesis?: string | null; // the hypothesis id ("water" | "defense" | "surveillance")
  hypothesis_label?: string | null; // the human hypothesis label, e.g. "H1 Water & Coercion"
  signal?: string | null; // the cell's signal strength ("anchor"|"strong"|"moderate"|"watch")
}

/**
 * The open questions that are `slug`'s OWN, out of a site's `open-questions` feed.
 *
 * A peer's feed is already its own. The reference build's is not, on purpose: Lima hosts the
 * network's hypothesis matrix, so its feed carries every site's `[open]` cell, and the
 * network-global `/wiki/open-questions` board reads exactly that. A per-site page reading the same
 * feed raw publishes those threads under Lima's URL: `/network/lima/study/missing` listed "Open
 * thread — H1 Water & Coercion @ van-wert" as one of "the site's open questions", with eight more.
 *
 * So a per-site reader filters here and the wiki does not. A matrix thread says whose it is in its
 * id (`hyp:<hypothesis>:<site>`, minted by `watermark.site.open_questions`); a lead comes from the
 * site's own leads store and is always its own.
 */
export function siteOpenQuestions(rows: readonly OpenQuestionItem[], slug: string): OpenQuestionItem[] {
  return rows.filter((q) => q.origin !== "hypothesis" || q.id === `hyp:${q.hypothesis ?? ""}:${slug}`);
}

// --- corpus-index feed (`bosc.site.feeds.CorpusNodeItem`, issue #1573, epic #1560 wk C) ------
/** The BOSC display kind of a corpus node — the yidam `class` folds several of these into one. */
export type CorpusNodeKind =
  | "site"
  | "entity"
  | "person"
  | "concept"
  | "hypothesis"
  | "lead"
  | "open-question"
  | "relation"
  /** One committed extraction (#2134) — the corpus the other kinds are derived from. */
  | "record"
  | "node";

/**
 * One node of the yidam corpus mirror — a browsable row for the `/wiki/corpus` node-index page.
 *
 * A **projection** feed (`bosc.site.corpus_index`), not a new extraction: it re-reads the projected
 * corpus mirror into a flat, sortable table. `node_class` is the yidam class
 * (`artifact`/`concept`/`hypothesis`/`question`/`record`/`relation`); `kind` is the finer BOSC display kind
 * (an `artifact` is a site anchor, an entity, or a person; a `question` is a lead or an open cell).
 * `links_out` is the node's outgoing-edge count, `links_in` the edges pointing at it, `lines` the
 * serialized-node line count (parity with `yidam corpus-index`). `updated` is the newest commit
 * date (`YYYY-MM-DD`) of the committed source the node derives from — null when it has none.
 */
export interface CorpusNodeItem {
  /** The yidam node id — `<class>/<name>`. */
  id: string;
  /** The yidam class — `artifact` | `concept` | `hypothesis` | `question` | `record` | `relation`. */
  node_class: string;
  /** The finer BOSC display kind, refined from the node's meta. */
  kind: CorpusNodeKind;
  label: string;
  /** `"site"` | `"network"` (from the node's meta), when known. */
  scope?: string | null;
  links_out: number;
  links_in: number;
  lines: number;
  /** ISO date of the newest commit touching the node's source(s), or null when unknown. */
  updated?: string | null;
}

// --- corpus-nodes retrieval feed (`bosc.site.feeds.CorpusRetrievalNodeItem`, #1575, wk D2) ----
/**
 * One corpus-mirror node as a client-side retrieval unit — the searchable peer of `CorpusNodeItem`.
 *
 * The `corpus-nodes` feed (`bosc.site.corpus_nodes`) is the substrate behind the wiki "ask this
 * concept" affordance: the same mirror the `/wiki/corpus` map projects, but carrying each node's
 * searchable `text` (the canonical `node_text` the semantic index also embeds — so lexical and
 * vector surfaces tokenize the same content), its `evidence` tag when it bears one, its wiki page
 * key `ref` (the concept slug for a `concept` node), and its undirected 1-hop `neighbors`. A concept
 * page loads it, scopes to the concept's neighborhood, and runs client-side lexical retrieval over
 * that subset — offline, no server (the D3 spike's verdict, #1576).
 */
export interface CorpusRetrievalNodeItem {
  /** The yidam node id — `<class>/<name>`. */
  id: string;
  /** The BOSC display kind (same mapping as `corpus-index`). */
  kind: CorpusNodeKind;
  label: string;
  /** Searchable blob — label · description · class · salient meta (reconciled with the vector index). */
  text: string;
  /** The node's evidence tag when it bears one (`[open]` leads/questions, `[inference]`), else null. */
  evidence?: FactStatus | null;
  /** Wiki page key — the concept slug for a `concept` node (slug↔node join + route param), else null. */
  ref?: string | null;
  /** Undirected 1-hop neighbor ids (out-links ∪ in-links), the graph a concept's neighborhood walks. */
  neighbors: string[];
}

// --- the data catalog (`bosc.site.feeds.CatalogItem`, epic #631 Phase 3 / #659) -----------
/** One storage file of a catalog dataset. */
export interface CatalogStorageFile {
  relpath: string;
  media_type: string;
  lfs: boolean;
}
/** The reconcile snapshot for a dataset (`data/catalog/_observed.yaml`), scoped to THIS site.
 *  For a `slug-scoped` dataset that is the site's own file — the bundle used to publish one
 *  network-wide aggregate into every site's feed, so a site with no copy still read
 *  `exists: true` over its siblings' bytes (#2066). A site holding no copy now reads
 *  `exists: false` with zeroed counts. */
export interface CatalogObserved {
  exists: boolean;
  sha256?: string | null;
  size_bytes: number;
  lfs_materialized: boolean;
  file_count: number;
  stale: boolean;
  asof?: string | null;
  /** Where this copy stands against its own clock (contract 2.22.0, #2420). `stale` only ever
   *  meant `overdue`; the other three all arrived as `stale: false` and were all shown as fresh.
   *  Absent or null = no verdict (a copy the site does not hold, or a pre-2.22 bundle). */
  standing?: "current" | "overdue" | "undated" | "uncheckable" | null;
}
/** How widely a `slug-scoped` dataset is held across the network (#2066).
 *  Carried by the REFERENCE BUILD ONLY — it is the one figure the network-global
 *  `/about/catalog` page needs and a single site's record cannot give it. Membership rather
 *  than bytes: a checksum over every site's concatenated files answers no question, and moved
 *  on every re-pull of any site. */
export interface CatalogNetworkObserved {
  sites_present: number;
  sites_total: number;
}

/** One registered dataset in the data catalog — what exists, where from, license, freshness. */
export interface CatalogItem {
  id: string;
  title: string;
  scope: string;
  collection: string;
  status: string;
  producer_kind: string;
  command?: string | null;
  connector_ref?: string | null;
  source: string;
  external_url?: string | null;
  license?: string | null;
  access_tier: string;
  site_scope: string;
  /** Whether the dataset is this site's own (contract 2.23.0). False only on the reference
   *  build, which also carries every other site's rows for the network catalog page. A bundle
   *  that predates the field carries only owned rows, so absent reads as owned. */
  own?: boolean;
  cadence: string;
  ttl_days?: number | null;
  /** The DECLARED pull date: typed into the catalog entry, one value for every site holding
   *  the dataset. The standing is measured against it; it is not this site's own date. */
  last_refreshed?: string | null;
  /** The date THIS SITE's copy last changed in the repository, read from git (contract 2.23.0,
   *  #2420). A floor, not a check date: a pull that returned identical data leaves no commit.
   *  Null when git has no answer (an uncommitted file, a shallow clone). Never show today. */
  last_changed?: string | null;
  /** UTC date of a recorded connector success for this site (2.32.0). */
  last_checked?: string | null;
  tags: string[];
  storage: CatalogStorageFile[];
  observed?: CatalogObserved | null;
  observed_network?: CatalogNetworkObserved | null;
  citation: Citation;
}

/** A dataset's freshness state, derived from its reconcile snapshot.
 *  `undated` and `unscheduled` are the two ways a dataset can be present and unmeasured (#2420):
 *  the first is on a schedule nobody can check, the second was never on one.
 *  `unpulled` is distinct from `missing` on purpose (#2066): a `slug-scoped` dataset the site has
 *  no copy of is not a gap in the checkout, it is a connector that has not been run here yet. The
 *  two used to be indistinguishable because a site published its siblings' aggregate and so never
 *  reported absence at all. */
export type CatalogFreshness =
  | "fresh"
  | "stale"
  | "undated"
  | "unscheduled"
  | "missing"
  | "unpulled"
  | "unmaterialized"
  | "unknown";

/** Reduce the observed snapshot to a single freshness state for display.
 *  Pass the row's `site_scope` to separate `unpulled` from `missing`; without it a per-site
 *  dataset the site does not hold reads as a missing file, which is a different claim. */
export function catalogFreshness(
  o: CatalogObserved | null | undefined,
  siteScope?: string,
): CatalogFreshness {
  if (!o) return "unknown";
  if (!o.exists) return siteScope === "slug-scoped" ? "unpulled" : "missing";
  if (!o.lfs_materialized) return "unmaterialized"; // LFS pointer in this checkout — expected
  if (o.stale || o.standing === "overdue") return "stale";
  // `fresh` is a claim: someone measured this copy's age and it is inside its allowance. A
  // dataset that exists and is not stale is NOT thereby fresh (#2420) — 297 of 311 used to read
  // that way while only 14 could ever have read otherwise. Python decides the standing
  // (`watermark.catalog.reconcile.clock_standing`); this only names it for display.
  switch (o.standing) {
    case "current":
      return "fresh";
    case "undated":
      return "undated"; // on a schedule, with no date to measure it against
    case "uncheckable":
      return "unscheduled"; // pulled on demand, or a fixed snapshot: on no clock at all
    default:
      return "unknown"; // no verdict in the bundle — never rounded up to fresh
  }
}

// --- greenops: Watermark's own compute footprint (`bosc.greenops.model.GreenopsReport`) ---
// The self-reported usage → electricity → water derivation the sustainability page reads
// (#1076/#1084, bundle contract 1.21.0). Intentionally a PARTIAL mirror — only the fields
// `/about/sustainability` renders; the committed `schemas/greenops.schema.json` stays
// authoritative. Every numeric is a `ProvenancedValue` whose `source` is `derived` or
// `assumption` — never `document`/`connector`, so no figure ever renders `[verified]`
// (enforced Python-side by `GreenopsReport.assert_no_verified`).

/** A labeled provenanced quantity — one bar / slice / month in a breakdown series. */
export interface GreenopsQuantity {
  label: string;
  value: ProvenancedValue;
}

/** One report headline stat (compute / AI inferences / electricity / water / carbon). */
export interface GreenopsHeadline {
  key: string;
  label: string;
  value: ProvenancedValue;
  sub: string;
  source_label: string; // display name of where it came from (not the ProvenancedValue citation)
}

/** One derivation note under the methodology block. */
export interface GreenopsMethodology {
  title: string;
  body: string;
}

/** Whether the usage exports behind the figures are a real pull or a shaped sample (#1643/F3).
 *  Composed Python-side from each export's own marker, which the connectors stamp from the
 *  fetch path — the page must not present `illustrative` magnitudes as a measured footprint. */
export type GreenopsBasis = "illustrative" | "measured";

/** Electricity split by workload scope: rented infrastructure vs model inference (#1643/F2).
 *  Inference runs on the provider's accelerators and bills as tokens, not energy; reporting it
 *  separately is what lets the total include it without implying it is metered like the rest. */
export interface GreenopsEnergy {
  unit: string;
  infrastructure: ProvenancedValue;
  inference: ProvenancedValue;
}

/** The CO2e account (#1643/F1). `derived_location_based` is our model over the eGRID subregion
 *  rate; the provider figures are AWS's own. Location- and market-based are NOT interchangeable
 *  — market-based prices contracted procurement, so it is shown beside, never instead. */
export interface GreenopsCarbon {
  unit: string;
  derived_location_based: ProvenancedValue;
  provider_location_based?: ProvenancedValue | null;
  market_based?: ProvenancedValue | null;
  intensity?: ProvenancedValue | null;
  subregion?: string | null;
  reconciliation: string;
}

/** The assembled compute-footprint report the sustainability page reads. */
export interface GreenopsReport {
  period: { label: string; start: string; end: string; kind: string };
  headline: GreenopsHeadline[];
  compute_by_function: { unit: string; functions: GreenopsQuantity[] };
  ai_by_task: { unit: string; tasks: GreenopsQuantity[] };
  electricity: {
    unit: string;
    monthly: GreenopsQuantity[];
    grid: ProvenancedValue;
    renewable: ProvenancedValue;
  };
  energy?: GreenopsEnergy | null;
  carbon?: GreenopsCarbon | null;
  water: {
    unit: string;
    // Tenant-attributed: `direct` is our PROVIDER's facility cooling apportioned to us by
    // billed IT-kWh (we run no data center), `indirect` the upstream generation increment.
    // Field names kept for feed stability; see `WaterDraw` for why they compose (#1643/F4).
    direct: ProvenancedValue;
    indirect: ProvenancedValue;
    budget_cap: ProvenancedValue;
  };
  methodology: GreenopsMethodology[];
  sources: string[];
  basis?: GreenopsBasis;
  note: string;
}

/** Map a provenanced value's `source` onto an evidence badge — greenops figures are modeled,
 *  so `derived`/`assumption` (and anything not `document`/`connector`) render `[inference]`,
 *  never `[verified]`. */
export function provenanceEvidence(
  pv: Pick<ProvenancedValue, "source"> | null | undefined,
): "verified" | "inference" {
  return pv?.source === "document" || pv?.source === "connector" ? "verified" : "inference";
}

// --- helpers -----------------------------------------------------------------

/** A URL-safe slug from any label/key (e.g. an entity key "AMAZON COM SERVICES"). */
export function slugify(s: string): string {
  return s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

/** Human-readable byte size. */
export function formatBytes(n: number): string {
  if (!n) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(units.length - 1, Math.floor(Math.log(n) / Math.log(1024)));
  const v = n / 1024 ** i;
  return `${v >= 100 || i === 0 ? Math.round(v) : v.toFixed(1)} ${units[i]}`;
}

export interface WindowIndex {
  encoding: "rle-peak-hour-v2";
  year: number;
  width: number;
  scale: number;
  hours: number;
  receptors: number;
  starts: number;
  complete: number;
  calm: number[];
  missing: number[];
  series_sha256: string;
  post_sha256: string;
  deck_sha256: string;
  output_sha256: string;
  quality_sha256: string;
}
