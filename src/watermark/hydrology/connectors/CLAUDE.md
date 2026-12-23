# CLAUDE.md — `watermark.hydrology.connectors`

Live public-data connectors (USGS NWIS, NOAA Atlas-14, EPA ECHO, USDA SSURGO/SDA, County/City
GIS, FEMA NFHL, ORC, LSC). Defers to the root [`CLAUDE.md`](../../../../CLAUDE.md).

- **GIS is schema-driven, not jurisdiction-hardcoded (#237).** `allen_gis.py` (parcel/CAMA)
  and `lima_gis.py` (zoning + floodzone) read their ArcGIS **field names + encodings** from the
  active site's `GisParcelSchema`/`GisZoningSchema`/`GisFloodSchema`
  (`watermark.connectors.gis_schema`), carried on `SiteProfile.gis_parcel`/`gis_zoning`/`gis_flood`
  (the *instances* live in `watermark.sites`). A new jurisdiction is config — register a schema; do
  **not** copy a connector or hardcode a field. A `None` schema makes the connector/CLI refuse
  cleanly (no fabricated cross-jurisdiction query). The endpoint URL is the per-site
  `parcels_url`/`zoning_url`/`floodzone_url`. The FEMA NFHL is the *shared national* flood
  field-map (`NATIONAL_NFHL_FLOOD_SCHEMA`), so any US site's floodzone is one connector.
  `OHIO_STATEWIDE_PARCEL_SCHEMA` is the analogous *shared statewide* parcel field-map for an Ohio
  county with no parcel REST of its own (e.g. Findlay/Hancock) — each site `model_copy`s it with a
  per-county `query_scope` (`County='Hancock'`, ANDed into every query) and its own `reference_dir`.
  It is a partial, owner-redacted layer: an empty `owner_field` makes owner/defense search refuse,
  and land use is decoded `leading_int` (`"511: Res-Custom Code"` -> `511`).

- **A connector is a pure sync `fn(..., settings) -> pydantic`.** Keep the network
  call inside the `fetch` callable you hand to `_cache.cached_get` — never call
  `httpx` directly past the cache, and never read `os.environ` (use `settings`).
- **`cached_get` resolves: fresh on-disk cache → committed fixture (offline) → live
  fetch.** So tests never hit the network. A fresh connector/key needs a committed
  fixture under [`tests/fixtures/hydrology/<connector>/<key>.json`](../../../../tests/fixtures/hydrology/);
  an offline miss raises `HydroOfflineError` naming the exact key to record.
- **The one exception: a national bulk ARCHIVE is not a `cached_get` response** (`echo_bulk.py`,
  #2245, as `watermark.rsei` before it). EPA's ECHO Exporter and ICIS-NPDES zips are ~810 MB
  together: no committed fixture can stand in for them, and `cached_get`'s JSON-payload cache
  cannot hold them. They live in the **shared bulk store** (`watermark.connectors.bulk`, under
  `settings.bulk_cache_dir` = the MAIN checkout's `data/cache/bulk/`, so every worktree and every
  site reuses one copy; RSEI's ~447 MB zip shares it) with a sidecar (URL, `Last-Modified`,
  `retrieved_at`, sha256), and the discipline `cached_get` gives is kept by hand: offline with
  no cached archive raises `HydroOfflineError`; a cached archive is used only if it still hashes to its sidecar (so the published provenance is the consumed archive's);
  a reuse past `hydro_cache_ttl_hours` marks the pull `replayed`; and `--refresh-bulk` forces a
  fresh download. Tests build tiny stand-in zips in `tmp_path` instead of replaying a recording.
  **Many basins read the archives ONCE** (`echo_bulk.fetch_basins_bulk`, `watermark npdes --bulk
  --all-bulk-basins`, the peer of `rsei.build_inventories`): membership is kept per basin, so each
  basin's rows are exactly its lone `fetch_basin_bulk` pull (which is now a one-basin call of it);
  only the cost changes. `--all-bulk-basins` takes its basin list from the catalog entries whose
  `npdes` command carries `--bulk`, and reconciles every curation overlay before writing any file.
  Don't extend this exception to an ordinary JSON/CSV endpoint.
- **Every live ECHO request goes through `watermark.connectors._echo_http.get_json`** (inside the
  connector's `fetch`, with an `EchoPolicy.from_settings(settings, timeout_s=...)`). It lives in the
  neutral package because `connectors/federal.py` spends the same budget.
  ECHO throttles at ~300 requests/hour, a window no short backoff outlasts, so each request first
  takes a slot from one rolling-hour budget file under `settings.shared_cache_dir`
  (`echo_hourly_budget`; shared by every process and worktree) and a 429 that still gets through
  waits `Retry-After`, capped at `echo_retry_max_s`. Don't write a second retry loop.
- **A replayed fixture is a *dated* reading, not a current one** (WS-21, #1621). A connector
  that mints a `ProvenancedValue` calls `_cache.cached_get_traced` (not `cached_get`) and uses
  the returned `CacheTrace` twice: `asof` gets the payload's own **observation** timestamp where
  it has one (NWIS's `dateTime`, the trough/peak the statistic was read from) and falls back to
  `trace.fetched_at`; `confidence` goes through `_cache.confidence_for`, which steps down one
  rung when the trace is stale. A committed fixture is a **recorded live pull**, so `source`
  stays `connector` and the value stays `[verified]` — it really did come off the service. What
  it may not claim is currency, and the two levers that say so are the date and the confidence.
  The degradation is a single **monotone** step (`watermark.provenance.degrade`), so it composes
  with a connector's own down-weighting instead of fighting it: an NWIS reading that is both
  provisional (#1602) and replayed stays at the `low` floor rather than bouncing. A connector
  reading an **explicit date window** (`fetch_instantaneous_series`, `fetch_daily_discharge`)
  discards the trace on purpose — every point is already dated by NWIS, so nothing it feeds can
  read as current. Where the payload carries no observation time at all (a NOAA Atlas-14 depth
  table, an SSURGO/SDA rating: published editions that stamp no version on the response) the
  **pull date is the value's only date**, which is exactly why an undated replay used to pass
  for a fresh read.
- **Select API columns/fields by name, never by index** (ECHO by **ObjectName**;
  same discipline for the GIS/portal connectors). Column order is not stable.
- **Never fabricate or backfill.** A `null` from the API stays `null`; a derived
  flag is tagged `derived`. The headline-count and caveat discipline in
  [`data/reference/echo/README.md`](../../../../data/reference/echo/README.md) is the
  model to follow.
- **A document-cited correction to connector output is an OVERLAY, never a hand edit.**
  `echo_curation.py` is the pattern (#1698): *not* a connector (no network, no
  `cached_get`), it loads a committed, cited overlay
  (`data/reference/echo/curation/<basin>-wwtp.receiving-water.yaml`) and `echo.py` merges it
  into every pull, so a refresh can't clobber reviewed data. A hand edit inside regenerated
  output is silently reverted by the next pull — that's the bug this replaced. The overlay
  never overrides live data silently either: each entry pins the FRS id and records the
  upstream value observed at review time. A pull whose upstream has moved off it **refuses
  to write** when the disagreement is real — `conflict` (upstream now says something else)
  or `stale` (the record is gone from a pull that covered it) — rather than paper over it.
  `superseded` (upstream caught up and now says the same thing) is **not** a refusal: the
  write proceeds on upstream's own value and the run reports the entry as retirable.
  `mode: caveat` records a correction without touching the field. The same overlay carries
  `design_flow_corrections` (#2371) under the same rules, for a design flow the plant's own
  permit contradicts; the record keeps ECHO's figure as `design_flow_echo`. Reuse this
  shape for any other connector that needs a reviewed correction; don't invent a second one.
- **`padus.py` places protected areas near a campus; `padus_curation.py` says which are
  groundwater-fed.** The connector reads USGS PAD-US for the units within a search radius of the
  site's recorded parcels and measures the edge-to-edge distance in the site's UTM zone. PAD-US
  carries **no hydrology**, so a unit's `groundwater_dependence` comes only from the site's cited
  overlay (`data/reference/padus/curation/<slug>.groundwater-dependence.yaml`), the
  `echo_curation` shape reused. PAD-US mints `OBJECTID`/`GlobalID` **per edition**, so an entry
  is pinned by unit name + state + feature class plus the acreage and local designation seen at
  review, and a `stale`, `conflict` or `ambiguous` pin refuses the write. Never classify a unit
  from its name, and never raise an entry above the standing its citations bear (a journal
  abstract or agency page is `reference`). The edition is cited from the layer's own
  `copyrightText`; the un-suffixed `Protection_Mechanism_Category` service on the same host is
  still v3.0.
- **Water temperature lives under TWO NPDES parameter codes, and a permit uses one or the
  other** (`echo_dmr.py`, #1718): **00010** is degrees Celsius, **00011** degrees Fahrenheit.
  Both are live in the same Lima corridor — the WWTP (OH0026069) reports 00010 while the Lima
  Refinery (OH0002623) and PCS Nitrogen (OH0002615) report 00011 — so watching only the 00010
  the epic named would have found *none* of the industrial dischargers. `fetch_thermal_record`
  pulls both plus the flow (50050) and merges. Reduction rules: a value converts by **its own**
  stated unit and a stated-but-unrecognized unit **drops** the row (never read as if it were
  already °C); only a value with no unit label at all falls back to the parameter code's
  definitional unit. Keep the daily-maximum ("DD") rows apart from the monthly averages ("MK") —
  OAC 3745-1-35 Table 35-11 prints an **Average** row and a **Daily Maximum** row per zone, and
  the screen reads the daily-max criterion, so the DD observation is the one that matches it.
  A reported value under any *other* statistic is counted in `n_obs` (via `n_unscreened_obs`) but
  never screened: "reported under a statistic we don't read" has to stay distinguishable from
  "nothing reported", and `screenable` — not `n_obs > 0` — is what selects an outfall to screen.
  A numeric permit limit converts by `LimitUnitDesc` where ECHO carries one, else by the
  reported value's unit (a permit may cap in a unit the permittee doesn't report in) and is
  **seasonal**, so the reported figure is the warm-season ceiling with `limit_seasonal` set;
  a permit with no numeric limit at all is `monitor_only` — a cited absence, not a clean bill.
  An `Upstream/Downstream Monitoring` location is an **in-stream** (receiving-water) reading,
  categorically different from an effluent one, and is never averaged in with one.
- **ECHO's own standardized DMR value is not trustworthy for every parameter — read
  `LimitUnitDesc`** (`echo_dmr.py`, #1860). `DmrRow` carries both the reported value (whose
  `DMRUnitDesc` is often null, because the permittee reports in the limit's unit) and ECHO's
  `DMRValueStdUnits`/`StdUnitDesc`. For flow (50050) and phosphorus (00665) the standardization is
  sound and `_flow_mgd` rightly prefers it. For **overflow volume (74063) it is wrong by 1e12**:
  ECHO *divides* by a million where it should multiply, publishing a reported `1.656 Mgal`
  (1,656,000 gal) as `0.00000166 gal`. Confirmed on two permits in different counties — Van Wert
  WWTP OH0027910 and Lima WWTP OH0026069 — so it is an ECHO-wide defect, not one permit's record.
  For **overflow occurrence (74062)** the standardization is arithmetically right but changes the
  quantity's meaning: the permittee reports `occur/mo` (a monthly COUNT — which is why the MO AVG
  and DAILY MX rows carry the identical number), and ECHO rescales it to `occur/d`
  (2 occur/mo -> 0.0658 occur/d). Nothing in this package reads either magnitude today —
  `summarize_discharge` uses 74063 only to COUNT overflow outfalls, never to size them — so the
  defect corrupts nothing yet; a caller that needs a volume must convert from `limit_unit`
  (`Mgal`) and must not touch `std_value`.

- **`fetch_effluent_chart(parameter_code=...)` narrows the pull server-side.** A whole-permit
  chart for a major industrial permit is enormous (the Lima Refinery's three-year chart is
  ~19k DMR rows / 22 MB) — unreviewable as a committed fixture. ECHO accepts exactly **one**
  code (a comma-separated list silently returns nothing), so a caller wanting several makes one
  call per code and merges. The filter is added to the request only when set, so an unfiltered
  pull keeps its existing cache key and the pre-#1718 fixtures stay valid.
- Committed reference datasets a connector regenerates live under
  `data/reference/<source>/` (each with a README naming its source and gaps); raw
  responses cache under the git-ignored `data/cache/`.
