# CLAUDE.md — `watermark.connectors`

Neutral, subsystem-agnostic connector plumbing. Defers to the root
[`CLAUDE.md`](../../../CLAUDE.md).

- **One cache/offline/fixture path for every subsystem.** `_cache.cached_get` is the
  single primitive the hydrology, economics, gis, poi, and civic connectors all call.
  It holds no subsystem logic: the caller passes its own `cache_dir`
  (`settings.<x>_cache_dir`), `offline` flag, `fixtures_dir`, and `ttl_hours`.
- **Resolution order:** fresh on-disk cache → committed fixture (offline) → live
  fetch (cached). An offline miss raises `offline_error` naming the exact key to
  record — so a fixture gap is actionable, never a silent empty.
- **`cached_get_traced` also says *when* the payload was retrieved** (`CacheTrace`, WS-21 #1621).
  `fetched_at` is written into every cache/fixture record but used to stop here, so a connector
  had no way to date the value it built — an offline replay of a months-old fixture was tagged
  exactly like a live pull. The trace carries `origin` + `fetched_at` + the `ttl_hours` that
  governed the resolution, and `.stale` is `age > ttl`. Two rules that keep it honest: an
  **undated** fixture is stale (absence of a time can't establish currency), and the yardstick
  is the connector's **own declared TTL** — NWIS's instantaneous-values service says one hour,
  the slow-moving default a week — so widening a quantity's currency is a reviewable one-line
  claim, not a per-call-site judgement. `live` and `cache` are fresh by construction (only a
  within-TTL entry is served), so `.stale` picks out exactly the replayed fixture.
- **Offline errors are subsystem-specific.** `OfflineError` is the neutral base;
  each subsystem may pass a subclass so callers can catch precisely:
  `HydroOfflineError` (`watermark.hydrology.connectors`), `ImageryOfflineError`
  (`watermark.gis.raster`). Hydrology's flavored `cached_get`
  (`watermark.hydrology.connectors._cache`) wraps this one with the `hydro_*` defaults.
- **No `os.environ`, no config import here.** This module is pure machinery; all
  configuration arrives as explicit arguments from the calling subsystem.
- Don't put a `fetch`'s HTTP call here — that lives in the connector. Keep this layer
  about caching and the offline contract only.
- **`bulk.py` is the store for national bulk ARCHIVES** (RSEI, ECHO Exporter, ICIS-NPDES), not
  a `cached_get` cache: one copy per machine checkout under the caller's
  `settings.bulk_cache_dir`, sidecar-verified (sha256) under a `flock` on every use, every
  write (download, adoption copy, sidecar) atomic, and an archive at a source's old per-worktree
  path is adopted rather than re-downloaded. **Read an archive through `Archive.handle`, never
  by reopening its path**: a refresh replaces the file, and only the handle opened under the lock
  is guaranteed to be the generation whose record you will publish. It does its own streaming download
  of the archive. `_ratelimit.py` is the cross-process rolling-window
  request budget (the ECHO pacer's machinery). Both take paths/limits as arguments.
- **`_echo_http.py` is the one live-request loop for EPA ECHO, in every subsystem** — the second
  HTTP call this package makes, and it is here, not under `hydrology/`, because ECHO throttles
  the *client* (~300 requests/hour): `hydrology/connectors/echo.py`, `echo_dmr.py` and
  `federal.py` must draw from one budget, and the neutral package cannot import hydrology. Each
  attempt takes a `_ratelimit` slot from `shared_cache_dir/ratelimit/echo.budget`; a 429 waits
  `Retry-After` (else doubling backoff), capped at `echo_retry_max_s`. It imports no config: the
  caller builds an `EchoPolicy` from the settings it already holds, keeping its own timeout. It
  runs only inside a `cached_get` fetch. Don't write a second ECHO retry loop.
- **`federal.py` is the exception that proves the "neutral plumbing" rule** — it *is* a
  connector, and it lives here rather than under `hydrology/connectors/` because a federal
  enclave is not a hydrology subject (#1664). It wraps three keyless, public-domain registers
  that exist precisely because the county-scoped instruments the rest of the platform uses
  cannot see a military base: **DoD MIRTA** (site boundaries — the enclave is off the county
  tax rolls, so no CAMA parcel layer will ever carry it), **EPA SDWIS** (the base's own
  community water systems), and **EPA ECHO CWA** (its own NPDES discharges). Fixtures live at
  `tests/fixtures/federal/<connector>/`; the offline error is `FederalOfflineError`.
  ECHO columns are selected **by ObjectName** and mapped to their ColumnID from
  `cwa_rest_services.metadata` **on every pull**, never by index and never from a fixed table —
  the same repo-wide ECHO rule as `hydrology/connectors/echo.py`. The IDs shift under an
  unchanged version string (by two after column 18, by 2026-11-02), and a stale ID returns
  `None`, not an error; a name the metadata no longer lists refuses the pull. Its ECHO requests
  (metadata + per-permit) go live through `_echo_http`; MIRTA and SDWIS keep a plain GET. Acreage is the one derived value and is measured from the
  published geometry in the **site's own UTM zone**, never transcribed.
