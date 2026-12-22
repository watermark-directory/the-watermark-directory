"""A rolling-window request budget shared across processes (and worktrees) through one file.

EPA ECHO throttles each client to roughly 300 requests an hour. Retrying a 429 on a short
exponential backoff cannot recover from that — the window is an hour — and two commands running
at once (an onboard in one worktree, a DMR pull in another) each believe they have the whole
budget. So every live request first takes a slot here: the file records the timestamps of the
requests made in the last ``window_s`` seconds, under an exclusive ``flock``, and a caller over
budget sleeps until the oldest slot ages out instead of spending a request on a certain 429.

Pure machinery: the caller passes the file path and the limit. Nothing here reads settings.
"""

from __future__ import annotations

import fcntl
import json
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from watermark.logging import get_logger

log = get_logger(__name__)


def acquire(path: Path, *, limit: int, window_s: float = 3600.0, label: str = "") -> float:
    """Take one request slot from the budget at ``path``; return the seconds spent waiting.

    ``limit <= 0`` disables the budget. A corrupt or foreign file reads as an empty window, so
    the worst a damaged budget can do is let one burst through to the server's own 429.
    """
    if limit <= 0:
        return 0.0
    path.parent.mkdir(parents=True, exist_ok=True)
    waited = 0.0
    while True:
        with path.open("a+") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                fh.seek(0)
                try:
                    stamps = [float(t) for t in json.loads(fh.read() or "[]")]
                except (ValueError, TypeError):
                    stamps = []
                now = time.time()
                stamps = sorted(t for t in stamps if now - t < window_s)
                if len(stamps) < limit:
                    stamps.append(now)
                    fh.seek(0)
                    fh.truncate()
                    fh.write(json.dumps(stamps))
                    fh.flush()  # visible to the next lock holder before this one lets go
                    return waited
                wait = stamps[len(stamps) - limit] + window_s - now + 0.5
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)
        log.warning("ratelimit.wait", budget=label or path.stem, limit=limit, wait_s=round(wait))
        time.sleep(wait)
        waited += wait


def retry_after_s(
    headers: object, fallback: float, *, ceiling: float, now: datetime | None = None
) -> float:
    """The server's ``Retry-After`` where it sent one, else ``fallback``; capped at ``ceiling``.

    RFC 9110 allows either delay-seconds or an HTTP-date; a date is read relative to ``now``
    (receipt time). A missing or unparseable header falls back rather than guessing.
    """
    raw = None
    get = getattr(headers, "get", None)
    if callable(get):
        raw = get("retry-after") or get("Retry-After")
    wait = fallback
    if raw is not None:
        text = str(raw).strip()
        try:
            wait = float(text)
        except ValueError:
            try:
                when = parsedate_to_datetime(text)
            except (TypeError, ValueError):
                when = None
            if when is not None:
                if when.tzinfo is None:
                    when = when.replace(tzinfo=UTC)
                wait = (when - (now or datetime.now(UTC))).total_seconds()
    return max(0.0, min(wait, ceiling))
