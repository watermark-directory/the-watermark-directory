"""Guards on the two things that made every dev loop slow, so neither comes back unnoticed.

Both regressions are silent — nothing fails, a command just takes five or forty seconds longer —
which is exactly how they went unmeasured. Profiled before the fix: PyYAML's pure-Python loader
was 46 s of a 50 s Lima export, and `import watermark.cli` spent 4.5 s of 5.9 s importing torch.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from watermark import yamlio

# Heavy ML stacks no plain command needs. `watermark.site.embeddings` imports the model lazily;
# a module-level import anywhere on the CLI's import path puts these back on every invocation.
_HEAVY = ("torch", "sentence_transformers", "transformers", "sklearn", "scipy", "lancedb")


def test_importing_the_cli_does_not_load_the_ml_stack() -> None:
    code = (
        f"import sys, watermark.cli\nprint(','.join(m for m in {_HEAVY!r} if m in sys.modules))\n"
    )
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert out == "", f"`import watermark.cli` pulled in: {out} — import it inside the function"


def test_yaml_reads_go_through_libyaml() -> None:
    if not yaml.__with_libyaml__:
        pytest.skip("this PyYAML wheel was built without libyaml; the fallback loader is correct")
    assert yamlio.USING_LIBYAML


@pytest.mark.parametrize(
    "text",
    [
        "a: 1\nb: [~12345, 2.50, '03', 2024-01-05]\nc: {d: null, e: yes, f: 0o17}\n",
        "- &x {k: v}\n- *x\n- |\n  block\n  text\n- >-\n  folded\n  text\n",
        "amount: $109,307.69\napprox: ~12345\nunicode: Défiance — “quoted”\n",
        "",
    ],
)
def test_the_fast_loader_builds_what_the_reference_loader_builds(text: str) -> None:
    fast, ref = yamlio.safe_load(text), yaml.safe_load(text)
    assert fast == ref
    assert repr(fast) == repr(ref)  # same TYPES too: 1 vs 1.0 vs True compare equal


def test_malformed_yaml_still_raises_yamlerror() -> None:
    with pytest.raises(yaml.YAMLError):
        yamlio.safe_load("a: [1, 2\nb: }")


def test_no_mirror_reaches_the_export(monkeypatch: pytest.MonkeyPatch) -> None:
    """The web build exports several sites at once; each must leave the ONE shared .yidam/ alone."""
    from typer.testing import CliRunner

    import watermark.site
    from watermark.cli import app, pipeline

    seen: dict[str, object] = {}

    class _Result:
        out_dir = Path("bundle")
        feed_count = 0
        row_total = 0
        feeds: tuple[()] = ()
        mirror_nodes = 0
        mirror_graph_issues = 0
        exports: tuple[()] = ()

    def fake_export(**kwargs: object) -> _Result:
        seen.update(kwargs)
        return _Result()

    monkeypatch.setattr(watermark.site, "export_bundle", fake_export)
    monkeypatch.setattr(pipeline, "_export_preflight", lambda: None)

    assert CliRunner().invoke(app, ["export", "--no-mirror"]).exit_code == 0
    assert seen["skip_mirror"] is True
    assert CliRunner().invoke(app, ["export"]).exit_code == 0
    assert seen["skip_mirror"] is False
