"""The one YAML reader: ``safe_load`` backed by libyaml when the wheel carries it.

The corpus is ~2,000 committed YAML artifacts and nearly every command parses a large share of
them. Profiled on a Lima ``watermark export --check``, PyYAML's pure-Python ``SafeLoader`` was 46 s
of a 50 s run; the C ``CSafeLoader`` parses the same files to the same objects about 8x faster.
PyYAML ships it in every wheel built against libyaml but ``yaml.safe_load`` never selects it, so
the choice has to be made here.

Read YAML through this module, never ``yaml.safe_load`` directly (ruff ``TID251`` enforces it in
``src/``). Writers are deliberately untouched: dump time is negligible and a writer's output bytes
are what the committed artifacts are compared on.

The two loaders build identical objects for valid input. They differ only in the *wording* of a
``yaml.YAMLError`` on malformed input — the exception types are the same.
"""

from __future__ import annotations

from typing import IO, Any

import yaml

_Loader: type[yaml.SafeLoader] | type[yaml.CSafeLoader]
try:
    _Loader = yaml.CSafeLoader
except AttributeError:  # pragma: no cover — a PyYAML built without libyaml: correct, just slower
    _Loader = yaml.SafeLoader

#: Whether reads are going through libyaml (surfaced for diagnostics and the guard test).
USING_LIBYAML = _Loader is not yaml.SafeLoader


def safe_load(stream: str | bytes | IO[str] | IO[bytes]) -> Any:
    """Parse the first YAML document in ``stream`` — a drop-in for ``yaml.safe_load``."""
    return yaml.load(stream, Loader=_Loader)
