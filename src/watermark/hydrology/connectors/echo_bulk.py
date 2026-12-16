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

Both are cached under the git-ignored ``data/cache/hydrology/echo-bulk/`` with a sidecar
recording the URL, the server's ``Last-Modified``, the retrieval time and the sha256, and are
streamed out of the zip, never extracted. The output is :class:`echo.HucResult` rows, so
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
import hashlib
import io
import json
import os
import tempfile
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from watermark.config import Settings, get_settings
from watermark.connectors import to_float, to_int, to_str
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
    "vocabulary from the live per-permit CWPSNCStatus; informal_enf_count reads a blank "
    "CWA_INFORMAL_COUNT as 0, as the live service reported every such row.",
)


class EchoBulkError(RuntimeError):
    """A bulk file is missing a member or column this module reads."""


def cache_dir(settings: Settings) -> Path:
    return settings.hydro_cache_dir / "echo-bulk"


def _sidecar(path: Path) -> Path:
    return path.with_name(path.name + ".json")


def _download(settings: Settings, name: str, path: Path) -> None:
    """Stream ``name`` to ``path`` atomically and record its sidecar (mirrors ``rsei._download``)."""
    import httpx

    url = f"{BASE_URL}/{name}"
    path.parent.mkdir(parents=True, exist_ok=True)
    log.info("echo_bulk.download", url=url, dest=str(path))
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f"{path.name}.", suffix=".part")
    tmp = Path(tmp_name)
    digest = hashlib.sha256()
    try:
        with (
            os.fdopen(fd, "wb") as out,
            httpx.stream(
                "GET", url, timeout=settings.hydro_request_timeout_s, follow_redirects=True
            ) as resp,
        ):
            resp.raise_for_status()
            last_modified = resp.headers.get("last-modified")
            for chunk in resp.iter_bytes():
                out.write(chunk)
                digest.update(chunk)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    meta = {
        "url": url,
        "last_modified": last_modified,
        "retrieved_at": datetime.now(UTC).isoformat(),
        "sha256": digest.hexdigest(),
        "bytes": path.stat().st_size,
    }
    _sidecar(path).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def ensure(settings: Settings, name: str) -> Path:
    """The cached bulk file ``name``, downloaded once if absent (refused offline)."""
    path = cache_dir(settings) / name
    if path.is_file() and _sidecar(path).is_file():
        return path
    if settings.hydro_offline:
        raise HydroOfflineError(
            f"ECHO bulk file {name} is not cached at {path} and hydro_offline is set; "
            "run online once to download it."
        )
    _download(settings, name, path)
    return path


def file_record(path: Path) -> dict[str, object]:
    """The sidecar recorded when ``path`` was downloaded."""
    data: dict[str, object] = json.loads(_sidecar(path).read_text(encoding="utf-8"))
    return data


def _rows(path: Path, member: str, needed: tuple[str, ...]) -> Iterator[dict[str, str]]:
    """Rows of one CSV member, streamed out of the zip; columns checked by NAME first."""
    with zipfile.ZipFile(path) as zf:
        if member not in zf.namelist():
            raise EchoBulkError(f"{path.name} has no member {member}")
        with zf.open(member) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"))
            missing = [c for c in needed if c not in (reader.fieldnames or [])]
            if missing:
                raise EchoBulkError(f"{path.name}/{member} lacks columns {missing}")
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
        npdes_ids_all=to_str(fac.get("NPDES_IDS")),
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
        informal_enf_count=to_int(fac.get("CWA_INFORMAL_COUNT")) or 0,
        formal_enf_count=to_int(fac.get("CWA_FORMAL_ACTION_COUNT")),
        queried_huc8=queried_huc8,
        permit_status=to_str(permit.get("PERMIT_STATUS_CODE")),
    )


def fetch_basin_bulk(basin: Basin | str, *, settings: Settings | None = None) -> list[HucResult]:
    """The basin's facilities from the bulk files, one :class:`HucResult` per HUC-8, in order."""
    settings = settings or get_settings()
    b = resolve_basin(basin)
    exporter, npdes = ensure(settings, EXPORTER), ensure(settings, NPDES)

    frs: dict[str, dict[str, str]] = {}
    for row in _rows(exporter, _EXPORTER_CSV, ("REGISTRY_ID", "NPDES_FLAG", "FAC_DERIVED_HUC")):
        if row["NPDES_FLAG"] == "Y" and (row["FAC_DERIVED_HUC"] or "")[:8] in b.huc8s:
            frs[row["REGISTRY_ID"]] = row

    icis = {
        row["NPDES_ID"]: row
        for row in _rows(npdes, _FACILITIES_CSV, ("NPDES_ID", "FACILITY_UIN", "FACILITY_NAME"))
        if row["FACILITY_UIN"] in frs
    }

    latest: dict[str, dict[str, str]] = {}
    needed = ("EXTERNAL_PERMIT_NMBR", "VERSION_NMBR", "PERMIT_STATUS_CODE")
    for row in _rows(npdes, _PERMITS_CSV, needed):
        key = row["EXTERNAL_PERMIT_NMBR"]
        if key in icis and (key not in latest or _version(row) > _version(latest[key])):
            latest[key] = row

    stamps = [str(file_record(p)["retrieved_at"]) for p in (exporter, npdes)]
    by_huc: dict[str, list[Facility]] = {h: [] for h in b.huc8s}
    for npdes_id in sorted(latest):
        permit = latest[npdes_id]
        if permit["PERMIT_STATUS_CODE"] not in ACTIVE_STATUSES:
            continue
        fac = frs[icis[npdes_id]["FACILITY_UIN"]]
        huc8 = fac["FAC_DERIVED_HUC"][:8]
        by_huc[huc8].append(facility_from_bulk(permit, icis[npdes_id], fac, queried_huc8=huc8))

    results = []
    for huc8, name in b.huc8s.items():
        log.info("echo_bulk.huc", huc8=huc8, name=name, rows=len(by_huc[huc8]))
        results.append(
            HucResult(
                huc8=huc8,
                name=name,
                query_id=None,
                reported_count=None,
                stats={},
                facilities=by_huc[huc8],
                fetched_at=list(stamps),
            )
        )
    return results


def published(settings: Settings) -> dict[str, str | None]:
    """Each bulk file's server ``Last-Modified`` date — when EPA built the data that was read."""
    out: dict[str, str | None] = {}
    for name in (EXPORTER, NPDES):
        raw = file_record(cache_dir(settings) / name).get("last_modified")
        out[name] = (
            datetime.strptime(str(raw), "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
            if raw
            else None
        )
    return out
