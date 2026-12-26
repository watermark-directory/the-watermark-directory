"""Unit tests for watermark.site.gh_leads — label parsing and merge logic."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from watermark.site.feeds import LeadItem
from watermark.site.gh_leads import GithubIssue, issue_to_lead, merge_leads

_FIXTURE = Path(__file__).parent / "fixtures" / "gh_leads" / "lima.json"


def _load_fixture() -> list[GithubIssue]:
    raw = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    from watermark.site.gh_leads import _extract_labels

    return [
        GithubIssue(
            number=item["number"],
            title=item["title"],
            body=item.get("body") or "",
            labels=_extract_labels(item.get("labels", [])),
            state=item["state"],
            html_url=item["html_url"],
        )
        for item in raw
    ]


def _issue(**overrides: object) -> GithubIssue:
    defaults = {
        "number": 7,
        "title": "Test issue",
        "body": "Some body text.",
        "labels": [
            "area:evidence",
            "site:lima",
            "lead:kind:signal",
            "lead:status:unanswered",
            "lead:tag:inference",
        ],
        "state": "open",
        "html_url": "https://github.com/watermark-directory/the-watermark-directory/issues/7",
    }
    defaults.update(overrides)
    return GithubIssue(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# issue_to_lead
# ---------------------------------------------------------------------------


def test_issue_to_lead_happy_path() -> None:
    issue = _issue()
    lead = issue_to_lead(issue)
    assert lead is not None
    assert lead.id == "GH-7"
    assert lead.kind == "signal"
    assert lead.status == "unanswered"
    assert lead.tag == "inference"
    assert lead.title == "Test issue"
    assert lead.detail == "Some body text."
    assert lead.source == "watermark-directory/the-watermark-directory#7"
    assert lead.issue == 7
    assert lead.note is None


def test_issue_to_lead_missing_kind() -> None:
    issue = _issue(labels=["area:evidence", "site:lima", "lead:status:unanswered"])
    assert issue_to_lead(issue) is None


def test_issue_to_lead_missing_status() -> None:
    issue = _issue(labels=["area:evidence", "site:lima", "lead:kind:signal"])
    assert issue_to_lead(issue) is None


def test_issue_to_lead_ambiguous_kind() -> None:
    issue = _issue(
        labels=[
            "area:evidence",
            "lead:kind:signal",
            "lead:kind:question",
            "lead:status:unanswered",
        ]
    )
    assert issue_to_lead(issue) is None


def test_issue_to_lead_tag_default() -> None:
    issue = _issue(labels=["area:evidence", "lead:kind:signal", "lead:status:low"])
    lead = issue_to_lead(issue)
    assert lead is not None
    assert lead.tag == "open"


def test_issue_to_lead_detail_truncated() -> None:
    long_body = "x" * 3_000
    issue = _issue(body=long_body)
    lead = issue_to_lead(issue)
    assert lead is not None
    assert len(lead.detail) == 2_001  # 2000 chars + "…"
    assert lead.detail.endswith("…")


# ---------------------------------------------------------------------------
# merge_leads
# ---------------------------------------------------------------------------


def _hand_curated(id: str = "MANUAL-1") -> LeadItem:
    return LeadItem(
        id=id,
        kind="signal",
        status="unanswered",
        tag="open",
        title="A hand-curated lead",
        detail="Curated by hand, no issue link.",
        source="corpus-completeness-audit",
    )


def _gh_lead(number: int = 7, title: str = "GH lead") -> LeadItem:
    return LeadItem(
        id=f"GH-{number}",
        kind="question",
        status="unanswered",
        tag="open",
        title=title,
        detail="Pulled from GitHub.",
        source=f"watermark-directory/the-watermark-directory#{number}",
        issue=number,
    )


def test_merge_leads_preserves_handcurated() -> None:
    existing = [_hand_curated(), _gh_lead(5)]
    merged = merge_leads([], existing)
    assert len(merged) == 1
    assert merged[0].id == "MANUAL-1"


def test_merge_leads_replaces_gh_backed() -> None:
    old_gh = _gh_lead(7, title="Old title")
    new_gh = _gh_lead(7, title="Updated title")
    existing = [_hand_curated(), old_gh]
    merged = merge_leads([new_gh], existing)
    assert len(merged) == 2
    gh_entry = next(m for m in merged if m.issue == 7)
    assert gh_entry.title == "Updated title"


def test_merge_leads_appends_new() -> None:
    existing = [_hand_curated()]
    new_gh = _gh_lead(9)
    merged = merge_leads([new_gh], existing)
    assert len(merged) == 2
    assert any(m.issue == 9 for m in merged)


def test_merge_leads_preserves_curated_lead_citing_an_issue() -> None:
    # A curated board (bowling-green, findlay, …) cites its tracking issue in `issue`; the sync
    # must not treat that as GitHub-owned and delete it when the issue isn't returned.
    cited = _hand_curated("WATER-50K-VS-600K").model_copy(update={"issue": 2089})
    merged = merge_leads([], [cited, _gh_lead(5)])
    assert merged == [cited]


def test_merge_leads_keeps_several_curated_leads_on_one_issue() -> None:
    # Two curated leads tracked in the same issue are not collapsed into one GH-<n> mirror.
    a = _hand_curated("A").model_copy(update={"issue": 1477})
    b = _hand_curated("B").model_copy(update={"issue": 1477})
    merged = merge_leads([_gh_lead(1477)], [a, b])
    assert [m.id for m in merged] == ["A", "B"]


def test_merge_leads_does_not_mirror_an_issue_a_curated_lead_cites() -> None:
    cited = _hand_curated("CURATED").model_copy(update={"issue": 7})
    merged = merge_leads([_gh_lead(7), _gh_lead(9)], [cited])
    assert [m.id for m in merged] == ["CURATED", "GH-9"]


def test_committed_boards_survive_an_empty_sync() -> None:
    # Every committed curated lead survives a sync that returns nothing; only GH-<n> mirrors go.
    from watermark.site.leads import export_leads

    root = Path(__file__).parent.parent / "data" / "site"
    for store in [root / "leads.yaml", *sorted(root.glob("*/leads.yaml"))]:
        existing = export_leads(store)
        merged = merge_leads([], existing)
        assert merged == [item for item in existing if not item.id.startswith("GH-")], store


def test_committed_boards_lose_no_text_to_a_yaml_comment() -> None:
    # An unquoted ` #1382` starts a YAML comment, so the citation loads cut off and still validates.
    root = Path(__file__).parent.parent / "data" / "site"
    cut: list[str] = []
    for store in [root / "leads.yaml", *sorted(root.glob("*/leads.yaml"))]:
        text = store.read_text(encoding="utf-8")
        lines = text.split("\n")
        for token in yaml.scan(text, Loader=yaml.SafeLoader):
            if isinstance(token, yaml.ScalarToken) and token.plain:
                end = token.end_mark
                if re.match(r"\s+#\d", lines[end.line][end.column :]):
                    cut.append(f"{store.relative_to(root)}:{end.line + 1}")
    assert not cut, f"quote the value, or move the issue number to `issue`: {cut}"


def test_merge_leads_gh_sorted_by_issue_number() -> None:
    gh = [_gh_lead(20), _gh_lead(3), _gh_lead(11)]
    merged = merge_leads(gh, [])
    issue_nums = [m.issue for m in merged]
    assert issue_nums == [3, 11, 20]


# ---------------------------------------------------------------------------
# fixture coverage
# ---------------------------------------------------------------------------


def test_fixture_two_valid_one_skipped() -> None:
    issues = _load_fixture()
    leads = [item for issue in issues if (item := issue_to_lead(issue)) is not None]
    assert len(leads) == 2  # issue 44 lacks lead:kind → skipped
    assert {ld.issue for ld in leads} == {42, 43}


@pytest.mark.parametrize(
    "fixture_issue_number,expected_kind", [(42, "question"), (43, "redaction")]
)
def test_fixture_kind_mapping(fixture_issue_number: int, expected_kind: str) -> None:
    issues = _load_fixture()
    issue = next(i for i in issues if i.number == fixture_issue_number)
    lead = issue_to_lead(issue)
    assert lead is not None
    assert lead.kind == expected_kind


def test_sync_reports_shadowed_mirrors_apart_from_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A GH-42 mirror dropped because a curated lead now cites #42 (still open in the fixture) is
    # "shadowed", not "closed"; GH-99, whose issue the fetch no longer returns, is the closed one.
    import yaml
    from typer.testing import CliRunner

    from watermark.cli import app
    from watermark.config import get_settings

    store = tmp_path / "site" / "leads.yaml"
    store.parent.mkdir(parents=True)
    curated = _hand_curated("CURATED").model_copy(update={"issue": 42})
    leads = [curated, _gh_lead(42), _gh_lead(99)]
    store.write_text(
        yaml.safe_dump({"leads": [item.model_dump(exclude_none=True) for item in leads]}),
        encoding="utf-8",
    )
    monkeypatch.setenv("WATERMARK_DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        result = CliRunner().invoke(
            app,
            ["--site", "lima", "leads", "sync", "--dry-run", "--fixture", str(_FIXTURE)],
            terminal_width=200,
        )
    finally:
        get_settings.cache_clear()
    assert result.exit_code == 0, result.output
    rows = {
        line.split("│")[1].strip(): line.split("│")[2].strip()
        for line in result.output.splitlines()
        if line.count("│") >= 3
    }
    assert rows["GH-backed removed (closed)"] == "1"
    assert rows["GH-backed shadowed by a curated lead"] == "1"
