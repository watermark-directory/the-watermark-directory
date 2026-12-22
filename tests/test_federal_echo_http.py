"""``federal``'s ECHO requests share the one ECHO budget and 429 handling (``connectors._echo_http``).

Offline by construction: ``httpx.get`` and ``time.sleep`` are replaced, so nothing here reaches
the network or waits.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx
import pytest

from watermark.config import Settings
from watermark.connectors import _echo_http, federal


class _Resp:
    def __init__(
        self, body: dict[str, Any], status: int = 200, headers: dict[str, str] | None = None
    ) -> None:
        self.status_code = status
        self._body = body
        self.headers = headers or {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise AssertionError(f"unexpected raise on {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self._body


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path,
        shared_cache_root=tmp_path / "shared",
        federal_offline=False,
        federal_fixtures_dir=tmp_path / "fixtures",
        echo_max_retries=3,
        echo_retry_base_s=1.0,
    )


_METADATA = {
    "Results": {
        "ResultColumns": [
            {"ObjectName": name, "ColumnID": str(i)} for i, name in enumerate(federal._ECHO_COLUMNS)
        ]
    }
}


def test_an_echo_429_waits_retry_after_and_spends_the_shared_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[dict[str, Any]] = []
    replies = iter([_Resp({}, status=429, headers={"Retry-After": "7"}), _Resp(_METADATA)])

    def fake_get(url: str, **kw: Any) -> _Resp:
        calls.append({"url": url, **kw})
        return next(replies)

    slept: list[float] = []
    monkeypatch.setattr(httpx, "get", fake_get)
    monkeypatch.setattr(time, "sleep", slept.append)
    settings = _settings(tmp_path)

    qcolumns = federal._resolve_qcolumns(settings)

    assert qcolumns == ",".join(str(i) for i in range(len(federal._ECHO_COLUMNS)))
    assert len(calls) == 2  # the 429 was retried, not raised
    assert slept == [7.0]  # the server's Retry-After, not the 1 s backoff
    assert calls[0]["timeout"] == settings.federal_request_timeout_s
    # Both attempts took a slot from the SAME budget file the hydrology ECHO pulls use.
    budget = _echo_http.budget_path(settings.shared_cache_dir)
    assert len(json.loads(budget.read_text())) == 2


def test_a_cached_echo_key_never_reaches_the_live_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(_METADATA))
    settings = _settings(tmp_path)
    federal._resolve_qcolumns(settings)  # live once -> cached

    def boom(*a: Any, **k: Any) -> Any:
        raise AssertionError("a cached key went live")

    monkeypatch.setattr(_echo_http, "get_json", boom)
    federal._resolve_qcolumns(settings)


def test_mirta_and_sdwis_stay_off_the_echo_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*a: Any, **k: Any) -> Any:
        raise AssertionError("a non-ECHO register spent the ECHO budget")

    monkeypatch.setattr(_echo_http, "get_json", boom)
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp({"pwsid": "OH0000000"}))
    [ws] = federal.fetch_water_systems(["OH0000000"], settings=_settings(tmp_path))
    assert ws.pwsid == "OH0000000"
