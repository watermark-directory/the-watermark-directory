"""A basin's NPDES inventory built from EPA's bulk downloads, not the ECHO REST service.

The fallback for a basin the live :mod:`~watermark.hydrology.connectors.echo` pull cannot
reach. In December 2026 the Upper Wabash could not be pulled live: ECHO answered
``get_facilities`` (461 rows) but refused every ``get_qid`` page with HTTP 429 or a
still-building ``"Working"`` result across three days of spaced retries. EPA publishes the
same records as two national files, and this module reads them:

* ``echo_exporter.zip`` — one row per FRS facility: ``FAC_DERIVED_HUC`` (the HUC-8 the live
  ``p_huc`` filter matches on), county, coordinates, federal agency, CWA enforcement counts.
* ``npdes_downloads.zip`` — ICIS-NPDES: ``ICIS_FACILITIES.csv`` (permit -> FRS id, facility
  name) and ``ICIS_PERMITS.csv`` (one row per permit *version*: status, POTW indicator,
  permit type, design flow, receiving water).

Both are cached once per machine checkout in the shared bulk store
(:mod:`watermark.connectors.bulk`, ``data/cache/bulk/echo/``) with a sidecar recording the URL,
the server's ``Last-Modified``, the retrieval time and the sha256, and are streamed out of the
zip, never extracted. The output is :class:`echo.HucResult` rows, so
deduplication, the curated overlay and the YAML writer are the live path's own.

**What this is not.** It does not reproduce ECHO's ``p_act=Y`` "active" set, and does not
pretend to. Measured 2026-12-16 against the 25 committed live HUC-8 counts, no rule over the
permit's ICIS status reproduces them: excluding expired permits under-counts every basin,
including them over-counts every basin, and no expiry window closes the gap. So this path
states its own rule (:data:`ACTIVE_STATUSES`, applied to each permit's **latest** version) and
records each row's status, which lets a reader apply a stricter one. Field agreement with the
live service was measured the same day over the Hocking and Maumee inventories and is
written into :data:`CAVEATS`; a field the bulk files carry differently is labelled, never
silently equated with the live one.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from watermark.config import Settings, get_settings
from watermark.connectors import bulk, to_float, to_int, to_str
from watermark.hydrology.connectors._cache import HydroOfflineError
from watermark.hydrology.connectors.echo import Basin, Facility, HucResult, resolve_basin
from watermark.logging import get_logger

log = get_logger(__name__)

BASE_URL = "https://echo.epa.gov/files/echodownloads"
EXPORTER = "echo_exporter.zip"
NPDES = "npdes_downloads.zip"
_EXPORTER_CSV = "ECHO_EXPORTER.csv"
_FACILITIES_CSV = "ICIS_FACILITIES.csv"
_PERMITS_CSV = "ICIS_PERMITS.csv"

SOURCE = (
    "EPA ECHO bulk downloads — echo_exporter.zip (FRS facility, FAC_DERIVED_HUC) + "
    "npdes_downloads.zip (ICIS_FACILITIES, ICIS_PERMITS)"
)

# Every column each table is READ for — checked by name before a row is accepted, so an absent
# column (a schema change upstream) fails loudly instead of reading as a column of blanks.
EXPORTER_COLUMNS: tuple[str, ...] = (
    "REGISTRY_ID",
    "NPDES_FLAG",
    "FAC_DERIVED_HUC",
    "FAC_COUNTY",
    "FAC_LAT",
    "FAC_LONG",
    "FAC_FEDERAL_AGENCY",
    "CWA_COMPLIANCE_STATUS",
    "CWA_INFORMAL_COUNT",
    "CWA_FORMAL_ACTION_COUNT",
)
FACILITY_COLUMNS: tuple[str, ...] = (
    "NPDES_ID",
    "FACILITY_UIN",
    "FACILITY_NAME",
    "FACILITY_TYPE_CODE",
)
PERMIT_COLUMNS: tuple[str, ...] = (
    "EXTERNAL_PERMIT_NMBR",
    "VERSION_NMBR",
    "PERMIT_STATUS_CODE",
    "FACILITY_TYPE_INDICATOR",
    "PERMIT_TYPE_CODE",
    "TOTAL_DESIGN_FLOW_NMBR",
    "STATE_WATER_BODY_NAME",
    "RAD_WBD_HUC12S",
)

# The `scope` line each emitted file carries, in place of the live path's. A row here is a
# SELECTED ICIS permit record, not a confirmed active surface-water discharge: the selection
# admits Individual IU (non-NPDES, sewer-discharging) and Associated Permit Records too.
SCOPE_ALL = (
    "selected ICIS permit records (latest version, status EFF/ADC/EXP/NON) at FRS facilities in "
    "the basin; inclusion does not establish an active surface-water discharge"
)
SCOPE_POTW = (
    "POTWs only (ICIS_PERMITS FACILITY_TYPE_INDICATOR == POTW, on the primary permit or one "
    "merged into it at the same FRS facility)"
)
# Replace echo._GENERIC_CAVEATS, which name the live REST fields.
GENERIC_CAVEATS: tuple[str, ...] = (
    "The POTW flag rests on ICIS_PERMITS FACILITY_TYPE_INDICATOR; dedup keeps a POTW "
    "designation carried by any selected permit at the same FRS facility.",
    "Facilities link to HUCs via the ECHO Exporter's FAC_DERIVED_HUC; a facility that didn't "
    "geocode can be missed.",
    "design_flow_mgd is null where ICIS returned no value; it is never estimated.",
    "npdes_ids_secondary lists only other permits that passed the same selection at the same "
    "FRS facility; the Exporter's NPDES_IDS association list is not used.",
)

# ICIS permit status codes kept, on the permit's latest version: effective, administratively
# continued, expired, and NON (kept verbatim; its meaning is not documented in the download).
# Terminated (TRM) and retired (RET) permits are dropped. Expired permits are kept because the
# live service lists many of them; each row carries its code so a reader can drop them.
ACTIVE_STATUSES: frozenset[str] = frozenset({"EFF", "ADC", "EXP", "NON"})

# ICIS PERMIT_TYPE_CODE -> the description the live service returns (CWPPermitTypeDesc).
# Only pairs OBSERVED on the same permit in both sources (Hocking, Maumee, Muskingum, Scioto,
# 2026-12-16) are mapped; any other code is emitted verbatim rather than guessed at.
PERMIT_TYPE_DESC: dict[str, str] = {
    "NPD": "NPDES Individual Permit",
    "GPC": "General Permit Covered Facility",
    "IIU": "Individual IU Permit (Non-NPDES)",
    "APR": "Associated Permit Record",
}

CAVEATS: tuple[str, ...] = (
    "Built from EPA's bulk downloads, not the live ECHO service; reported_count is null "
    "because no live QueryRows was retrieved with the rows.",
    "Membership: every permit at an FRS facility whose FAC_DERIVED_HUC is in the basin, on its "
    "latest ICIS version, with status EFF/ADC/EXP/NON (permit_status on each row). This is not "
    "ECHO's p_act=Y rule, which no ICIS status rule reproduced across 25 live HUC-8 counts.",
    "Measured against live pulls (Hocking, Maumee, 2026-12-16): name, FRS id, POTW flag, "
    "permit type, HUC-8, county and formal-action count agree; receiving_water (ICIS "
    "STATE_WATER_BODY_NAME, upper-cased) agreed on ~72% of Maumee rows, the live field being "
    "sourced elsewhere; design_flow_mgd is the latest permit version's and was null on ~4% of "
    "rows that had one live.",
    "compliance_status is the ECHO Exporter's facility-level CWA_COMPLIANCE_STATUS, a different "
    "vocabulary from the live per-permit CWPSNCStatus; a blank CWA_INFORMAL_COUNT or "
    "CWA_FORMAL_ACTION_COUNT stays null (the live service reported 0 for some such rows).",
)


_SOURCE_DIR = "echo"


class EchoBulkError(RuntimeError):
    """A bulk file is missing a member or column this module reads."""


def cache_dir(settings: Settings) -> Path:
    """The shared bulk store's ECHO folder — one copy per machine checkout, not per worktree."""
    return settings.bulk_cache_dir / _SOURCE_DIR


def _legacy_paths(settings: Settings, name: str) -> tuple[Path, ...]:
    """Where ``name`` was cached before the shared store (#2245): ``data/cache/hydrology/
    echo-bulk/`` of THIS checkout, then of the main one. One path for a relocated ``data_dir``."""
    rel = Path("hydrology") / "echo-bulk" / name
    return tuple(dict.fromkeys((settings.cache_dir / rel, settings.shared_cache_dir / rel)))


Archive = bulk.Archive


def ensure(settings: Settings, name: str, *, refresh: bool = False) -> Archive:
    """The bulk file ``name`` with its verified sidecar: downloaded if absent or ``refresh``.

    A cached archive is reused (offline included) only when its bytes still hash to the
    sidecar's ``sha256``, so the provenance published with an inventory is bound to the
    archive the rows were read from; a mismatched pair is refused, never trusted. One copy
    serves every site and worktree (:mod:`watermark.connectors.bulk`); a copy left at the
    old per-worktree path is adopted rather than downloaded again.
    """
    try:
        return bulk.ensure(
            settings.bulk_cache_dir,
            source=_SOURCE_DIR,
            name=name,
            url=f"{BASE_URL}/{name}",
            offline=settings.hydro_offline,
            timeout_s=settings.hydro_request_timeout_s,
            refresh=refresh,
            legacy_paths=_legacy_paths(settings, name),
            offline_error=HydroOfflineError,
        )
    except bulk.BulkArchiveError as exc:
        raise EchoBulkError(f"{exc} Re-run with --refresh-bulk to download it again.") from exc


def file_record(path: Path) -> dict[str, Any]:
    """The sidecar recorded when ``path`` was downloaded."""
    return bulk.file_record(path)


def _rows(archive: Archive, member: str, needed: tuple[str, ...]) -> Iterator[dict[str, str]]:
    """Rows of one CSV member, streamed out of the zip; columns checked by NAME first.

    Read through the archive's pinned handle, never by reopening its path: a concurrent
    refresh would otherwise feed this pull bytes its recorded provenance does not describe.
    """
    name = archive.path.name
    with zipfile.ZipFile(archive.handle) as zf:
        if member not in zf.namelist():
            raise EchoBulkError(f"{name} has no member {member}")
        with zf.open(member) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"))
            missing = [c for c in needed if c not in (reader.fieldnames or [])]
            if missing:
                raise EchoBulkError(f"{name}/{member} lacks columns {missing}")
            yield from reader


def _version(row: dict[str, str]) -> int:
    return to_int(row.get("VERSION_NMBR")) or 0


def _huc12(raw: str | None) -> str | None:
    """First HUC-12 code of ICIS's ``RAD_WBD_HUC12S`` (``"<code>:<name>"``, possibly several)."""
    text = (raw or "").strip()
    return text.split(":", 1)[0].split()[0] if text else None


def facility_from_bulk(
    permit: dict[str, str], icis: dict[str, str], fac: dict[str, str], *, queried_huc8: str
) -> Facility:
    """One :class:`Facility` from a permit version, its ICIS facility and its exporter row."""
    code = to_str(permit.get("PERMIT_TYPE_CODE"))
    water = to_str(permit.get("STATE_WATER_BODY_NAME"))
    return Facility(
        name=to_str(icis.get("FACILITY_NAME")),
        frs_registry_id=to_str(icis.get("FACILITY_UIN")),
        npdes_id=to_str(icis.get("NPDES_ID")),
        # Not the Exporter's NPDES_IDS: that list carries permits this selection excluded.
        # Dedup merges the npdes_id of every SELECTED permit at the facility instead.
        npdes_ids_all=None,
        facility_type=to_str(permit.get("FACILITY_TYPE_INDICATOR")),
        facility_type_code=to_str(icis.get("FACILITY_TYPE_CODE")),
        permit_type=PERMIT_TYPE_DESC.get(code or "", code),
        design_flow_mgd=to_float(permit.get("TOTAL_DESIGN_FLOW_NMBR")),
        receiving_water=water.upper() if water else None,
        huc8=(to_str(fac.get("FAC_DERIVED_HUC")) or "")[:8] or None,
        huc12=_huc12(permit.get("RAD_WBD_HUC12S")),
        latitude=to_float(fac.get("FAC_LAT")),
        longitude=to_float(fac.get("FAC_LONG")),
        county=to_str(fac.get("FAC_COUNTY")),
        federal_agency=to_str(fac.get("FAC_FEDERAL_AGENCY")),
        compliance_status=to_str(fac.get("CWA_COMPLIANCE_STATUS")),
        informal_enf_count=to_int(fac.get("CWA_INFORMAL_COUNT")),
        formal_enf_count=to_int(fac.get("CWA_FORMAL_ACTION_COUNT")),
        queried_huc8=queried_huc8,
        permit_status=to_str(permit.get("PERMIT_STATUS_CODE")),
    )


@dataclass(frozen=True)
class BulkPull:
    """A basin's rows from the bulk files, and the provenance of the archives they came from."""

    results: list[HucResult]
    archives: dict[str, Archive]

    @property
    def published(self) -> dict[str, str | None]:
        """Each archive's server ``Last-Modified`` date — when EPA built the data that was read."""
        return {name: _published(a.record) for name, a in self.archives.items()}

    @property
    def pull_extra(self) -> dict[str, Any]:
        """The bulk-only keys merged into the inventory's ``meta.pull`` block."""
        return {"published": self.published}


def _published(record: dict[str, Any]) -> str | None:
    raw = record.get("last_modified")
    if not raw:
        return None
    return datetime.strptime(str(raw), "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()


def _replayed(archive: Archive, settings: Settings, now: datetime) -> bool:
    """A reused archive older than the hydro cache window reads as a replay, as live does."""
    if archive.downloaded:
        return False
    stamp = archive.record.get("retrieved_at")
    if not stamp:
        return True
    age = now - datetime.fromisoformat(str(stamp)).astimezone(UTC)
    return age > timedelta(hours=settings.hydro_cache_ttl_hours)


def fetch_basin_bulk(
    basin: Basin | str,
    *,
    settings: Settings | None = None,
    refresh: bool = False,
    now: datetime | None = None,
) -> BulkPull:
    """The basin's facilities from the bulk files, one :class:`HucResult` per HUC-8, in order.

    ``refresh`` re-downloads both archives even when cached. A reused archive past
    ``hydro_cache_ttl_hours`` marks every row ``replayed`` (``meta.pull.replayed``), so a
    successful rebuild over old inputs never reads as a fresh acquisition.
    """
    [pull] = fetch_basins_bulk([basin], settings=settings, refresh=refresh, now=now)
    return pull


def fetch_basins_bulk(
    basins: Sequence[Basin | str],
    *,
    settings: Settings | None = None,
    refresh: bool = False,
    now: datetime | None = None,
) -> list[BulkPull]:
    """Every basin's :class:`BulkPull` from ONE pass over each CSV member; results in order.

    Each pull is exactly what :func:`fetch_basin_bulk` gives for that basin alone: membership
    is decided per basin (its own FRS rows, its own ICIS facility rows, in the same
    last-row-wins order), and a permit's latest version does not depend on which basin asked,
    so reading the ~810 MB once for many basins changes the cost, never a row. Two basins that
    share a HUC-8 each get it. Every pull carries the same two archives, read through their
    pinned handles, so all of them publish the generation their rows came from.
    """
    settings = settings or get_settings()
    now = now or datetime.now(UTC)
    bs = [resolve_basin(b) for b in basins]
    by_huc8: dict[str, list[int]] = {}
    for i, b in enumerate(bs):
        for huc8 in b.huc8s:
            by_huc8.setdefault(huc8, []).append(i)

    archives: dict[str, Archive] = {}
    frs: list[dict[str, dict[str, str]]] = [{} for _ in bs]
    icis: list[dict[str, dict[str, str]]] = [{} for _ in bs]
    latest: dict[str, dict[str, str]] = {}
    try:
        for name in (EXPORTER, NPDES):
            archives[name] = ensure(settings, name, refresh=refresh)
        exporter, npdes = archives[EXPORTER], archives[NPDES]

        # FRS registry id -> the basins it sits in (a union for the later, bigger tables).
        frs_basins: dict[str, set[int]] = {}
        for row in _rows(exporter, _EXPORTER_CSV, EXPORTER_COLUMNS):
            if row["NPDES_FLAG"] != "Y":
                continue
            for i in by_huc8.get((row["FAC_DERIVED_HUC"] or "")[:8], ()):
                frs[i][row["REGISTRY_ID"]] = row
                frs_basins.setdefault(row["REGISTRY_ID"], set()).add(i)

        for row in _rows(npdes, _FACILITIES_CSV, FACILITY_COLUMNS):
            for i in frs_basins.get(row["FACILITY_UIN"], ()):
                icis[i][row["NPDES_ID"]] = row
        wanted = {nid for rows in icis for nid in rows}

        for row in _rows(npdes, _PERMITS_CSV, PERMIT_COLUMNS):
            key = row["EXTERNAL_PERMIT_NMBR"]
            if key in wanted and (key not in latest or _version(row) > _version(latest[key])):
                latest[key] = row
    finally:
        for a in archives.values():
            a.close()

    stamps = [str(a.record["retrieved_at"]) for a in archives.values()]
    replayed = any(_replayed(a, settings, now) for a in archives.values())
    return [
        BulkPull(
            results=_basin_results(b, frs[i], icis[i], latest, stamps, replayed),
            archives=dict(archives),
        )
        for i, b in enumerate(bs)
    ]


def _basin_results(
    b: Basin,
    frs: dict[str, dict[str, str]],
    icis: dict[str, dict[str, str]],
    latest: dict[str, dict[str, str]],
    stamps: list[str],
    replayed: bool,
) -> list[HucResult]:
    """One basin's :class:`HucResult` per HUC-8, from its own membership and shared versions."""
    by_huc: dict[str, list[Facility]] = {h: [] for h in b.huc8s}
    for npdes_id in sorted(icis):
        permit = latest.get(npdes_id)
        if permit is None or permit["PERMIT_STATUS_CODE"] not in ACTIVE_STATUSES:
            continue
        fac = frs[icis[npdes_id]["FACILITY_UIN"]]
        huc8 = fac["FAC_DERIVED_HUC"][:8]
        by_huc[huc8].append(facility_from_bulk(permit, icis[npdes_id], fac, queried_huc8=huc8))

    results = []
    for huc8, name in b.huc8s.items():
        log.info("echo_bulk.huc", basin=b.slug, huc8=huc8, name=name, rows=len(by_huc[huc8]))
        results.append(
            HucResult(
                huc8=huc8,
                name=name,
                query_id=None,
                reported_count=None,
                stats={},
                facilities=by_huc[huc8],
                fetched_at=list(stamps),
                replayed=replayed,
            )
        )
    return results
