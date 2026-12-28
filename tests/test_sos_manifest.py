"""The Ohio SOS pull manifest (#1953): its rows carry their evidence, and it covers the record."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import get_settings
from watermark.documents.sos_manifest import (
    ManifestRow,
    PullManifest,
    check,
    load,
    scan,
)
from watermark.sites import SITES

SLUGS = frozenset(SITES)


def test_the_committed_manifest_covers_every_unresolved_sos_line() -> None:
    data_dir = get_settings().data_dir
    assert check(load(data_dir), data_dir, SLUGS) == []


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _row(**kw: object) -> ManifestRow:
    base: dict[str, object] = {
        "id": "x",
        "name": "Xenon Holdings LLC",
        "sites": ["lima"],
        "sources": ["extracted/lima/register.md:1"],
        "question": "agent?",
        "status": "unsearched",
    }
    base.update(kw)
    return ManifestRow.model_validate(base)


@pytest.mark.parametrize(
    "line",
    [
        "- Ohio SOS registration for X LLC `[open]`",
        "    ohio_sos_agent: null",
        "  sos_registrations_pulled: false",
        "note: ACCESS-BLOCKED — businesssearch.ohiosos.gov refuses scripted retrieval.",
        "| Ohio SoS: Thor SPEs | not pulled |",
    ],
)
def test_scan_finds_the_unresolved_shapes(tmp_path: Path, line: str) -> None:
    _write(tmp_path, "extracted/lima/register.md", f"intro\n{line}\n")
    assert [(u.path, u.line) for u in scan(tmp_path)] == [("extracted/lima/register.md", 2)]


@pytest.mark.parametrize(
    "line",
    [
        "Agent read off the Ohio SOS filing [verified].",  # resolved
        "The SSOs at outfall 004 are [open].",  # not the registry
        "ohio_sos_agent: Registered Agents Inc",
    ],
)
def test_scan_ignores_resolved_and_unrelated_lines(tmp_path: Path, line: str) -> None:
    _write(tmp_path, "extracted/lima/register.md", line + "\n")
    assert scan(tmp_path) == []


def test_scan_skips_the_collection_and_source_records(tmp_path: Path) -> None:
    line = "Ohio SOS pull [open]\n"
    _write(tmp_path, "documents/sos/README.md", line)
    _write(tmp_path, "extracted/sos/lima/1.sos.yaml", line)
    _write(tmp_path, "documents/lima/filename-map.yaml", line)
    _write(tmp_path, "documents/lima/README.md", line)
    assert [u.path for u in scan(tmp_path)] == ["documents/lima/README.md"]


def test_an_uncited_unresolved_line_fails_the_check(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "Ohio SOS for Xenon Holdings LLC [open]\n")
    _write(tmp_path, "extracted/lima/other.md", "Ohio SOS for Y LLC [open]\n")
    findings = check(PullManifest(entities=[_row()]), tmp_path, SLUGS)
    assert len(findings) == 1
    assert findings[0].startswith("extracted/lima/other.md:1: unresolved SOS line")


def test_an_exemption_covers_a_file_and_ratchets(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "Ohio SOS for Xenon Holdings LLC [open]\n")
    _write(tmp_path, "extracted/lima/legend.md", "nothing here\n")
    manifest = PullManifest.model_validate(
        {
            "entities": [],
            "exempt": [
                {"path": "extracted/lima/register.md", "reason": "a legend"},
                {"path": "extracted/lima/legend.md", "reason": "stale"},
            ],
        }
    )
    assert check(manifest, tmp_path, SLUGS) == [
        "exempt extracted/lima/legend.md: no unresolved SOS line remains; delete the exemption"
    ]


def test_a_row_must_cite_real_sources_and_registered_sites(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "one line\n")
    row = _row(
        sites=["atlantis"],
        sources=["extracted/lima/register.md:9", "extracted/lima/gone.md"],
    )
    findings = check(PullManifest(entities=[row, row]), tmp_path, SLUGS)
    assert "x: duplicate id" in findings
    assert "x: unregistered site 'atlantis'" in findings
    assert "x: source extracted/lima/register.md:9 is past the end of the file" in findings
    assert "x: source extracted/lima/gone.md does not exist" in findings


def test_no_record_is_not_unsearched() -> None:
    with pytest.raises(ValidationError, match="searched_names"):
        _row(status="no-record", searched="2026-12-20", searched_by="requester")
    with pytest.raises(ValidationError, match="cannot carry a search"):
        _row(searched="2026-12-20")
    row = _row(
        status="no-record",
        searched="2026-12-20",
        searched_by="requester",
        searched_names=["X LLC", "X, LLC"],
    )
    assert row.status == "no-record"


def test_pulled_and_deferred_carry_their_evidence() -> None:
    with pytest.raises(ValidationError, match="shelf"):
        _row(status="pulled")
    with pytest.raises(ValidationError, match="blocked_by"):
        _row(status="deferred", reason="Indiana")
    assert _row(status="deferred", reason="Indiana", blocked_by=1452, sources=[]).blocked_by == 1452


def test_coverage_is_per_line_not_per_file(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings LLC [open]\nOhio SOS for Yttrium LLC [open]\n"
        "ohio_sos_agent: null\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == [
        "extracted/lima/register.md:2",
        "extracted/lima/register.md:3",
    ]


def test_a_row_covers_a_line_that_names_its_entity_after_it_moves(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "new intro\nOhio SOS for Xenon Holdings, LLC [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    assert check(PullManifest(entities=[row]), tmp_path, SLUGS) == []


def test_citations_compare_as_normalized_paths(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "ohio_sos_agent: null\n")
    row = _row(sources=["./extracted/lima/register.md:1"])
    assert check(PullManifest(entities=[row]), tmp_path, SLUGS) == []


def test_a_shared_extraction_must_be_in_every_sites_scope(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "one line\n")
    _write(tmp_path, "extracted/sos/sidney/1.sos.yaml", "filing: {}\n")
    _write(tmp_path, "documents/sos/sidney/filename-map.yaml", "documents: []\n")
    row = _row(
        sites=["sidney", "wilmington"],
        status="pulled",
        shelf="documents/sos/sidney/filename-map.yaml",
        extractions=["sos/sidney/1.sos.yaml"],
    )
    assert check(PullManifest(entities=[row]), tmp_path, SLUGS) == [
        "x: extraction sos/sidney/1.sos.yaml is outside wilmington's corpus scope — add it to "
        "that site's corpus_relpaths"
    ]


@pytest.mark.parametrize(
    "kw",
    [
        {"searched_by": "  ", "searched_names": ["X LLC"]},
        {"searched_by": "requester", "searched_names": ["X LLC", " "]},
    ],
)
def test_no_record_rejects_blank_search_evidence(kw: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="searched_names"):
        _row(status="no-record", searched="2026-12-20", **kw)


def test_an_exemption_needs_a_reason() -> None:
    with pytest.raises(ValidationError, match="reason"):
        PullManifest.model_validate(
            {"entities": [], "exempt": [{"path": "extracted/lima/x.md", "reason": " "}]}
        )


def test_a_name_prefix_is_not_the_entity(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings LLC [open]\nOhio SOS for Xenon Holdings II LLC [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:2"]


def test_a_line_citation_does_not_pass_to_a_new_entity_above_it(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Yttrium LLC [open]\nOhio SOS for Xenon Holdings LLC [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")  # cites register.md:1, where Xenon used to be
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_a_name_followed_by_another_name_word_is_a_different_entity(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings Services LLC [open]\n"
        "Ohio SOS for Xenon Holdings, the applicant, is [open]\n"
        "Ohio SOS: Xenon Holdings LLC is still [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_a_line_number_never_covers_prose(tmp_path: Path) -> None:
    # Yttrium Partners LP carries no recognised corporate form; it still may not inherit line 1.
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Yttrium Partners LP [open]\nOhio SOS for Xenon Holdings LLC [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_a_cover_pins_a_prose_line_by_its_text_wherever_it_moves(tmp_path: Path) -> None:
    wrapped = "are one entity is [open]: the Ohio SOS record is not held."
    _write(
        tmp_path,
        "extracted/lima/register.md",
        f"inserted\nOhio SOS for Yttrium Partners LP [open]\n{wrapped}\n",
    )
    row = _row(
        name="Xenon Holdings LLC",
        covers=[{"path": "extracted/lima/register.md", "text": wrapped}],
    )
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:2"]


def test_a_cover_needs_enough_text_to_identify_its_line() -> None:
    with pytest.raises(ValidationError, match="20 characters"):
        _row(covers=[{"path": "extracted/lima/register.md", "text": "[open]"}])


def test_a_lowercase_word_before_a_corporate_form_continues_the_name(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings services LLC [open]\nOhio SOS: Xenon Holdings. Still [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_a_structured_field_inside_prose_is_still_prose(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Yttrium Partners LP [open] (ohio_sos_agent: null)\n"
        "  ohio_sos_agent: null           # [open]\n",
    )
    row = _row(
        name="Xenon Holdings LLC",
        sources=["extracted/lima/register.md:1", "extracted/lima/register.md:2"],
    )
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_an_ambiguous_name_boundary_needs_a_pin(tmp_path: Path) -> None:
    line = "Ohio SOS for Xenon Holdings services [open]"
    _write(tmp_path, "extracted/lima/register.md", line + "\n")
    row = _row(name="Xenon Holdings LLC")
    assert len(check(PullManifest(entities=[row]), tmp_path, SLUGS)) == 1
    pinned = _row(
        name="Xenon Holdings LLC", covers=[{"path": "extracted/lima/register.md", "text": line}]
    )
    assert check(PullManifest(entities=[pinned]), tmp_path, SLUGS) == []


def test_a_comment_naming_an_entity_takes_the_field_out_of_line_coverage(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "ohio_sos_agent: null # Ohio SOS for Yttrium Partners LP [open]\n"
        "    ohio_sos_agent: null           # [open] — SoS registered agent not pulled\n",
    )
    row = _row(
        name="Xenon Holdings LLC",
        sources=["extracted/lima/register.md:1", "extracted/lima/register.md:2"],
    )
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_a_comment_outside_the_allowlist_takes_the_field_out_of_line_coverage(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "ohio_sos_agent: null # SOS for yttrium partners [open]\n"
        "  sos_registrations_pulled: false  # access-blocked; recorded above with its lead\n",
    )
    row = _row(
        name="Xenon Holdings LLC",
        sources=["extracted/lima/register.md:1", "extracted/lima/register.md:2"],
    )
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_a_connecting_word_inside_a_name_is_ambiguous(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings and Services LLC [open]\n"
        "Ohio SOS for Xenon Holdings, and its agent, is [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_any_word_after_a_name_makes_the_boundary_ambiguous(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings and Services [open]\n"
        "Ohio SOS for Xenon Holdings is still [open]\n"
        "Ohio SOS for Xenon Holdings LLC is still [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == [
        "extracted/lima/register.md:1",
        "extracted/lima/register.md:2",
    ]


def test_only_the_exact_field_comments_keep_line_coverage(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "ohio_sos_agent: null # SOS: Open Access [open]\n"
        "    ohio_sos_agent: null           # [open]\n",
    )
    row = _row(
        name="Xenon Holdings LLC",
        sources=["extracted/lima/register.md:1", "extracted/lima/register.md:2"],
    )
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]


def test_punctuation_before_more_of_a_name_is_ambiguous(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "extracted/lima/register.md",
        "Ohio SOS for Xenon Holdings, II LLC [open]\n"
        "Ohio SOS for Xenon Holdings, LLC [open]\n"
        "Ohio SOS for Xenon Holdings, the applicant, is [open]\n",
    )
    row = _row(name="Xenon Holdings LLC")
    findings = check(PullManifest(entities=[row]), tmp_path, SLUGS)
    assert [f.split(": unresolved")[0] for f in findings] == ["extracted/lima/register.md:1"]
