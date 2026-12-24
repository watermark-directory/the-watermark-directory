# CLAUDE.md — `watermark.agent`

Wraps the Claude Agent SDK and the Anthropic Messages API. Defers to the root
[`CLAUDE.md`](../../../CLAUDE.md) for global rules.

- **Two distinct surfaces, don't conflate them:**
  - `client.py` — the open-ended **research agent** (Agent SDK). Use for free-form
    Q&A over already-extracted data.
  - `extractor.py` — a **single-shot, deterministic** structured extraction
    (Messages API + forced tool use + Pydantic validation). It is *not* the Agent
    SDK on purpose: that makes vision extraction predictable and unit-testable.
- `tools.py` — in-process tools exposed to the research agent via an SDK MCP server.
  Each tool is a **thin, deterministic adapter over the pipeline** (read real data,
  never fabricate) and must return the MCP shape
  `{"content": [{"type": "text", "text": ...}]}`.
  - **Read-side resolves per active site (#424/#1504).** The extraction-reading tools
    (`list_extractions`, `read_extraction`, `program_overview`, `reconcile_*`) resolve the
    **active site's own** corpus via `_site_extracted_files` — the whole `data/extracted/` tree
    **minus every registered peer's subtree** (#1505) for the corpus home (`_CORPUS_HOME` = `watermark.sites.REFERENCE_SITE`, Lima),
    else the files in the site's `effective_corpus_scope`
    (the *same* `relpath_in_scope` predicate the export/retrieval paths use, so collection-prefixed
    records like `idem/fort-wayne/` and `oepa/urbana/` are seen, not just the bare `<slug>/` subdir).
    So a per-site run reads its own record, never another site's, and `_scoped(...)` labels whose
    corpus it is (naming the scope prefixes). Paths are shown/accepted relative to `data/extracted/`. `entities` and `timeline` also resolve
    per active site via `load_corpus(settings)` — for non-Lima sites they return that site's
    own committed extractions (empty if none, not Lima's cross-site record). The hydrology
    `list_documents` is also per-site scoped (#899): off the corpus home it filters
    `data/documents/` to paths containing the active site slug (e.g.
    `data/documents/idem/fort-wayne/`); with no matching docs it returns a helpful empty
    message rather than a `_reference_only` notice. `storm_plan_inventory` (#901) resolves via
    `active_profile(settings).storm_inventory_relpath` — `None` for sites without a committed plan;
    `sanitary_basis` (#901) resolves `data/reference/hydrology/<site>/sanitary-basis.yaml` — `None`
    for sites without a committed basis. `hydrology_balance` (#829) runs per-site for any site
    that has committed its own WWTP graph (`data/reference/<slug>/watch-items.geojson`) — else
    the `_reference_only(...)` notice (which would otherwise silently serve Lima's periplus
    graph); it site-scopes routing (`load_routing` reads `reference/hydrology/<slug>/routing.yaml`)
    and only carries a data-center campus node where a `bosc-fm2` discharge is committed. The
    remaining Lima-specific hydrology tools (`stormwater_runoff`, `hydrology_scenario`,
    `tier1_swmm`) still return a `_reference_only(...)` notice off-home — tracked in #900.
- `yidam_tools.py` — a **second** in-process SDK MCP server (`yidam`, namespace
  `mcp__yidam__*`), implementing the **frozen MCP tool contract** (RFC-0005), vendored beside it
  as `mcp_contract.json` (**contract 0.30.0**, pin `cli/v0.23.0`). The contract lists **18**
  tools; BOSC serves **13** — the seven `core` ones (`retrieve` / `get_node` / `list_nodes` /
  `open_questions` / `claims` / `check_subject` / `claim_tags`), `neighbors` (`graph`), and
  `query` / `paths` / `pack` / `estimate` / `licensed_edges` (`ontology`, since #2132; `paths`
  since the v0.23.0 re-pin). Descriptions and input schemas are **read from that file**, and the served list is
  **derived** from it by `served_tool_names()`, so a tool added upstream and not added here is
  an `ImportError` rather than a tool that quietly does not exist — which is exactly what the
  0.1.0 → 0.12.0 bump produced (#2127). **Never rename a tool or hand-write a schema here**;
  re-vendor with `mise run yidam-contract-sync` (CI proves the copy matches the pin — and the
  vendored `commit_vocabulary.json`, which is `check_subject`'s closed list, with it).

  **The five BOSC does not serve are declined honestly, not skipped.** `check_citation` is
  `dependencies`, and BOSC pins no tonpa dependency, so there is no far side for a citation to
  have drifted from. `search_sources` / `resolve_source` are `sources` (a source registry this
  repo does not keep — its sources are the catalog, already linked from nodes), and `propose` /
  `cycle` are `act` (they author into a working yidam repo, which BOSC is not). The contract's own words for that case: *"Optional is not absent: such a
  server declares false and its cases are skipped rather than passed."*

  **`ontology` is one capability for all four of its tools** — there is no way to serve
  `licensed_edges` and withhold `query`. #2132 flipped it to true by giving the ontology
  something to say: each class declares its properties and the relationships it licenses, with
  `edge_policy: exhaustive`, which is truthful because the mirror is **generated** — a
  relationship outside the declaration is a bug in `corpus_mirror`, not a coinage. The engine
  is `corpus_query.py`; this module keeps only the handlers. `paths` is upstream's algorithm,
  not an approximation of it: arcs run **both** directions, every returned path is a spelled
  `query` that was actually **run** and returned the target (a path that cannot is `withheld`
  with its rejection, never returned), and an unresolvable endpoint is an `unknown-node`
  **rejection**, not an unconnected pair. `scope` on `query`/`retrieve` reports **what
  happened**, not what was asked — always `local` here, which is how a caller learns a
  `corpora` span did not take effect. Three disciplines a shape-passing
  implementation gets wrong, each caught by an upstream case: a **rejection is an answer**, not
  an `isError`; an **absence is not a rejection** (`rejected` says the query is wrong,
  `absence` says the corpus is quiet, and at most one is non-null); and a **pack says why in
  its own `text`**, because a pack travels without the envelope and an empty one that explains
  nothing is a context window asserting the corpus has no view.

  Four rules the contract makes non-negotiable: `retrieve` is **one adaptive tool** carrying
  `degraded` on every response (never a keyword/vector pair — that makes the caller choose a
  vector space, its least informed decision), and since 0.4.0 carrying `degraded_reason`,
  `rejected` and `absence` with it — *why*, not only *whether*, because a bare boolean made a
  repo that never built an index and one whose binary cannot read its index look identical;
  `get_node` returns the **unified JSON model**, never a YAML render; the `open_questions`
  predicate is **frozen at four node arms and one edge arm** (`?` label, `[open]` in the body,
  an open tag in a property the class declared `type: claim`, a `yidam.findings` record whose
  `standing` is `open`; an edge whose `claim_tag` spells `open`) — no server may add an arm.
  The findings and edge arms are structurally empty here (no `act` tier writes findings, and the
  projection tags no edge), which is measured, not assumed. The third arm is
  the one **this repository reported missing** (goedelsoup/yidam#127, settled by widening the
  contract); and `claims` **serves the tag or serves nothing** — there is no untagged arm, and
  `total` is always the count before `k`. `capabilities()` declares what BOSC backs (`graph`
  yes; `ontology` yes since #2132 — see above; `phases`/`sangha` no — they need a working yidam
  repo; `resources` no — SDK servers register tools only; `dependencies` no — BOSC pins no
  tonpa dependency; `sources` / `act` no — see the five declined tools above). Since **contract 0.13.0** it also carries **`corpus`**, which answers *which*
  corpus is being served rather than what the server can do — `domain` (the active site slug,
  the only field distinguishing `lima`'s corpus from `findlay`'s), `commit`, `nodes`, `skills`,
  `decisions`, `indexed_commit`, `stale`. **Required in full**, so it is written as one block
  and asserted as an exact key set. `skills`/`decisions` are structurally **0** (neither is a
  class this projection emits — `.claude/skills/` holds repo-working skills, which are not
  corpus nodes). `indexed_commit` is always null because the index records no such stamp, which
  makes `stale` tri-state in earnest: **false** with no index (nothing is behind anything),
  **null** once one exists, because this server then genuinely cannot tell. ⚠️ **No vendored
  case grades any of this** — cases are per-tool and a capability is not a tool. It serves
  the corpus mirror (`watermark.site.corpus_mirror`, Epic #1560) built **in-memory** for the
  active site (offline read of
  committed corpus, cached per turn) rather than reading the git-ignored `.yidam/corpus/` tree,
  so it never depends on a prior `export`. `semantic_search` (#1564) queries the LanceDB vector
  index (`watermark.site.yidam_index`, `.yidam/index/`) — built by `watermark corpus-mirror
  --index` and lazily by this server on first use — over the **same** all-MiniLM-L6-v2 backend
  as the `/ask` embeddings + `retrieve_corpus` (`watermark.retrieval.get_provider`), so it is
  reconciled with them, not a competing index.
  The SDK's in-process server exposes **tools only** (no MCP resources), so the
  `yidam://corpus/*` "resources" are delivered as list/read tools (nodes still carry the URI).
  Wired into `client.py` via `enable_yidam` (default on, rides on `enable_tools`).
- Models come from `get_settings()` (`WATERMARK_MODEL` for research, `WATERMARK_EXTRACT_MODEL`
  for bulk extraction) — never hardcode a model id here.
- Figures come from the rendered **image**, not the OCR text layer; the extractor
  passes OCR text only as a hint.

## The method layer and the corpus mirror

Moved from the root `CLAUDE.md`.

The **investigative-method layer** is the methodology the platform's analysis and
prose are held to: `.claude/skills/` carries six abstract, agent-discoverable
skills (evidentiary-discipline is the spine; the rest defer to it), and
`docs/investigative-method/` carries the candidate agent system prompt plus the
`ENRICHMENT.md` that binds those skills to this repo's artifacts (the `[verified]`/
`[inference]`/`[reference]`/`[open]` tag vocabulary, the `EntityGraph`,
`ProvenancedValue`, `docs/legal/`, the corpus audit). The in-app `watermark.agent`
research agent already loads the discipline system prompt + the read-only research
skill subset; **#1563 completed the method-layer → in-app-agent wiring** by serving
the **yidam corpus mirror** (Epic #1560 E1/E3 — the committed corpus projected into
`yidam://corpus/*` nodes by `watermark corpus-mirror`) to it as a second in-process
MCP backend (`watermark.agent.yidam_tools`, BOSC's Python realization of
`yidam serve --mcp`), so the agent can list / read / query those nodes and run
open-questions over the projected graph. **#1564 (E4)** added a LanceDB **vector index**
over the mirror (`watermark.site.yidam_index`, `.yidam/index/` — `watermark corpus-mirror
--index`, lazily rebuilt by the MCP server) powering a `semantic_search` tool; it reuses the
**same** all-MiniLM-L6-v2 backend as the `/ask` embeddings (`watermark.retrieval.get_provider`),
so it is *reconciled* with them, not a competing index (the `/ask` feed stays canonical for
`/api/ask`). The skills are usable by repo-working agents now.

## The MCP tool contract

- **The MCP surface implements the frozen tool contract** (RFC-0005) at **0.30.0**, vendored as
  `src/watermark/agent/mcp_contract.json` and re-vendored with `mise run yidam-contract-sync`
  (which also vendors `commit_vocabulary.json`, the closed commit list `check_subject` serves);
  CI proves both copies match the pin. Tool names, descriptions and schemas come **from that
  file** — never hand-written, and the served list is **derived** from it, so a tool added
  upstream is an `ImportError` rather than a tool that quietly does not exist. BOSC serves 13 of
  18 and declines five, each by a capability it honestly lacks: `check_citation`
  (`dependencies` — no tonpa dependency), `search_sources` / `resolve_source` (`sources`), and
  `propose` / `cycle` (`act` — they author into a working yidam repo).
