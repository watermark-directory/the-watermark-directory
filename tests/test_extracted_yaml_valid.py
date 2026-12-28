"""Every committed YAML under ``data/`` must parse.

Guards against latent syntax errors that pass ruff/mypy but break downstream
loaders — e.g. an unquoted scalar containing ``": "`` (read as a nested mapping),
or a block sequence with a trailing mapping key at the same indent. Both shipped
undetected before this test existed (the corporate-records ``subject:`` value and
the PRR-index ``minutes_corroboration`` block), because no test loaded these files.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from watermark import yamlio

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"

_YAML_FILES = sorted(set(DATA_DIR.rglob("*.yaml")) | set(DATA_DIR.rglob("*.yml")))


def test_yaml_discovery_nonempty() -> None:
    """Sanity-check the glob actually finds the committed artifacts."""
    assert _YAML_FILES, f"no YAML files discovered under {DATA_DIR} — glob is broken"


@pytest.mark.parametrize(
    "yaml_path",
    _YAML_FILES,
    ids=[str(p.relative_to(REPO_ROOT)) for p in _YAML_FILES],
)
def test_committed_yaml_parses(yaml_path: Path) -> None:
    """Each committed YAML artifact loads without a parse error.

    Read through ``watermark.yamlio`` — the libyaml loader every command reads the corpus with —
    so this asserts what its docstring promises: that the file does not break a downstream
    loader. It is also about 8x faster than the pure-Python loader this test used to pay for on
    every one of ~1,600 files.
    """
    try:
        yamlio.safe_load(yaml_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:  # pragma: no cover - failure path
        pytest.fail(f"{yaml_path.relative_to(REPO_ROOT)} is not valid YAML:\n{exc}")


def test_no_value_is_cut_off_at_a_number_sign() -> None:
    """No value loses its tail to a YAML comment.

    An unquoted `` #417-25`` starts a comment, so ``record: Resolution #417-25 (2025-05-27)`` loads
    as ``Resolution``. It parses, so the test above cannot see it: 114 values had shipped that way.
    A real comment is written ``# text``; ``#`` against a digit is an issue or instrument number.
    """
    cut: list[str] = []
    for path in _YAML_FILES:
        if path.is_relative_to(DATA_DIR / "cache"):
            continue
        text = path.read_text(encoding="utf-8")
        if not re.search(r"\s#\d", text):
            continue
        lines = text.split("\n")
        for token in yaml.scan(text, Loader=yamlio._Loader):
            if isinstance(token, yaml.ScalarToken) and token.plain:
                end = token.end_mark
                if re.match(r"\s+#\d", lines[end.line][end.column :]):
                    cut.append(f"{path.relative_to(REPO_ROOT)}:{end.line + 1}")
    assert not cut, f"quote these values: {cut}"
