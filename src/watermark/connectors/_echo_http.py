"""The one live-request loop every EPA ECHO REST caller shares, whatever subsystem it sits in.

Callers: :mod:`watermark.hydrology.connectors.echo` and ``echo_dmr`` (basin inventories,
effluent charts) and :mod:`watermark.connectors.federal` (an enclave's own CWA permits). It lives
here, in the neutral package, because ECHO's throttle is per *client*, not per subsystem: a
federal pull and a basin pull running at once spend the same hourly allowance, so they must
draw from the same budget file.

Called only from inside a connector's ``fetch`` callable, so a cached or fixture-served request
never reaches it. Each attempt first takes a slot from the shared ECHO budget
(:mod:`watermark.connectors._ratelimit`, ``settings.echo_hourly_budget`` per rolling hour, one
file under ``settings.shared_cache_dir`` for every worktree and process), so a long pull paces
itself under the throttle instead of discovering it. A 429 that gets through anyway waits the
server's ``Retry-After`` where it sends one, else the doubling backoff, capped at
``echo_retry_max_s``.

Machinery like the rest of this package: it imports no config. The caller hands it an
:class:`EchoPolicy`, built from the settings object it already holds.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

from watermark.connectors import _ratelimit
from watermark.logging import get_logger

if TYPE_CHECKING:
    from watermark.config import Settings

log = get_logger(__name__)


def budget_path(shared_cache_dir: Path) -> Path:
    """The one ECHO budget file under a checkout's shared cache root."""
    return shared_cache_dir / "ratelimit" / "echo.budget"


@dataclass(frozen=True)
class EchoPolicy:
    """How a caller's live ECHO requests are paced and retried. Same budget for every caller."""

    budget: Path
    hourly_budget: int
    max_retries: int
    retry_base_s: float
    retry_max_s: float
    timeout_s: float
    follow_redirects: bool = False

    @classmethod
    def from_settings(
        cls, settings: Settings, *, timeout_s: float, follow_redirects: bool = False
    ) -> EchoPolicy:
        """The shared ``echo_*`` knobs from ``settings``; the timeout stays the caller's own."""
        return cls(
            budget=budget_path(settings.shared_cache_dir),
            hourly_budget=settings.echo_hourly_budget,
            max_retries=settings.echo_max_retries,
            retry_base_s=settings.echo_retry_base_s,
            retry_max_s=settings.echo_retry_max_s,
            timeout_s=timeout_s,
            follow_redirects=follow_redirects,
        )


def get_json(
    policy: EchoPolicy,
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
    attempts = max(1, policy.max_retries)
    for attempt in range(attempts):
        last = attempt == attempts - 1
        backoff = min(policy.retry_base_s * (2**attempt), policy.retry_max_s)
        _ratelimit.acquire(policy.budget, limit=policy.hourly_budget, label="echo")
        resp = httpx.get(
            url,
            params=params,
            timeout=policy.timeout_s,
            follow_redirects=policy.follow_redirects,
        )
        if resp.status_code == 429 and not last:
            wait = _ratelimit.retry_after_s(
                getattr(resp, "headers", None), backoff, ceiling=policy.retry_max_s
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
