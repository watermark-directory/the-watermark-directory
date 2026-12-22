"""The one live-request loop every EPA ECHO REST connector shares (``echo``, ``echo_dmr``).

Called only from inside a connector's ``fetch`` callable, so a cached or fixture-served request
never reaches it. Each attempt first takes a slot from the shared ECHO budget
(:mod:`watermark.connectors._ratelimit`, ``settings.echo_hourly_budget`` per rolling hour, one
file under ``settings.shared_cache_dir`` for every worktree and process), so a long pull paces
itself under the throttle instead of discovering it. A 429 that gets through anyway waits the
server's ``Retry-After`` where it sends one, else the doubling backoff, capped at
``echo_retry_max_s``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from watermark.config import Settings
from watermark.connectors import _ratelimit
from watermark.logging import get_logger

log = get_logger(__name__)


def budget_path(settings: Settings) -> Path:
    return settings.shared_cache_dir / "ratelimit" / "echo.budget"


def get_json(
    settings: Settings,
    url: str,
    params: dict[str, Any],
    *,
    label: str,
    not_ready: Callable[[Any], bool] | None = None,
    on_never_ready: Callable[[], Exception] | None = None,
) -> Any:
    """GET ``url`` as JSON under the shared ECHO budget, retrying throttles (and ``not_ready``).

    ``not_ready`` marks an HTTP-200 body that is "not finished" rather than data (a QID ECHO is
    still building); it is retried on the same backoff, and still unready on the last attempt
    raises ``on_never_ready()`` so nothing half-built reaches the cache. A 429 on the last attempt
    raises :class:`httpx.HTTPStatusError`.
    """
    attempts = max(1, settings.echo_max_retries)
    for attempt in range(attempts):
        last = attempt == attempts - 1
        backoff = min(settings.echo_retry_base_s * (2**attempt), settings.echo_retry_max_s)
        _ratelimit.acquire(budget_path(settings), limit=settings.echo_hourly_budget, label="echo")
        resp = httpx.get(url, params=params, timeout=settings.hydro_request_timeout_s)
        if resp.status_code == 429 and not last:
            wait = _ratelimit.retry_after_s(
                getattr(resp, "headers", None), backoff, ceiling=settings.echo_retry_max_s
            )
            log.info("echo.throttled", service=label, attempt=attempt, wait_s=wait)
            time.sleep(wait)
            continue
        resp.raise_for_status()
        body = resp.json()
        if not_ready is not None and not_ready(body):
            if last:
                raise (on_never_ready or (lambda: RuntimeError(f"{label}: never ready")))()
            log.info("echo.working", service=label, attempt=attempt, wait_s=backoff)
            time.sleep(backoff)
            continue
        return body
    raise AssertionError("unreachable: the loop returns or raises")  # pragma: no cover
