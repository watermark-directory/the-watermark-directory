"""Tests for cross-document timeline assembly."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import yaml

from watermark.config import Settings
from watermark.models import (
    ComplianceInspection,
    ComplianceProgressReport,
    Deed,
    DeedExtraction,
    EnforcementOrder,
    InspectionExtraction,
    NpdesExtraction,
    NpdesPermit,
    NpdesTranscription,
    OrderExtraction,
    OrderManualRead,
    ProgressReportExtraction,
)
from watermark.pipeline.corpus import Corpus
from watermark.pipeline.timeline import _date_key, _zoning_events, build_timeline
from watermark.sites import CorpusScope, effective_corpus_scope, get_profile
from watermark.yamlio import safe_load

REPO_ROOT = Path(__file__).resolve().parents[1]


def _deed(
    rel: str, *, no: str, date: str, grantor: str, grantee: str
) -> tuple[str, DeedExtraction]:
    return rel, DeedExtraction(
        doc_id=no,
        source_path=f"/x/{no}.pdf",
        kind="deed",
        dpi=200,
        deed=Deed(instrument_no=no, recording_date=date, grantors=[grantor], grantees=[grantee]),
    )


def _permit(rel: str, *, no: str, pn: str, end: str) -> tuple[str, NpdesExtraction]:
    return rel, NpdesExtraction(
        doc_id=no,
        source_path=f"/x/{rel}",
        kind="npdes",
        dpi=150,
        permit=NpdesPermit(
            permit_no=no, facility_name="WWTP", public_notice_date=pn, comment_period_end=end
        ),
    )


def test_date_key_parses_partial_dates() -> None:
    assert _date_key("2025-08-13") == (2025, 8, 13)
    assert _date_key("2024-03") == (2024, 3, 0)
    assert _date_key("2026") == (2026, 0, 0)
    assert _date_key(None) > (9000, 0, 0)  # undated sinks to the tail
    assert _date_key("n/a") > (9000, 0, 0)


def test_build_timeline_orders_and_labels() -> None:
    corpus = Corpus(
        deeds=[
            _deed(
                "recorder/late.deed.yaml",
                no="I2",
                date="2026-03-04",
                grantor="Seller",
                grantee="Acme LLC",
            ),
            _deed(
                "recorder/early.deed.yaml",
                no="I1",
                date="2025-08-13",
                grantor="Farm",
                grantee="Acme LLC",
            ),
        ],
        permits=[_permit("oepa/p.npdes.yaml", no="2PH1", pn="2025-04-28", end="2025-05-28")],
    )
    events = build_timeline(corpus, include_curated=False)
    dates = [e.date for e in events]
    assert dates == sorted(dates, key=_date_key)  # chronological
    deed_events = [e for e in events if e.category == "deed_recorded"]
    assert {e.ref for e in deed_events} == {"I1", "I2"}
    assert "Acme LLC" in deed_events[0].parties
    cats = {e.category for e in events}
    assert {"deed_recorded", "npdes_public_notice", "npdes_comment_deadline"} <= cats


def test_a_non_title_instrument_names_its_parties_not_question_marks() -> None:
    """A lease, easement or mortgage read with the deed model keeps grantor/grantee empty (it
    conveys no title, and the entity graph reads those as `conveyed_to`), so the timeline names its
    role-pair parties instead of rendering "? → ?"."""

    def _leasehold(no: str, **parties: str) -> tuple[str, DeedExtraction]:
        deed = Deed.model_validate(
            {
                "instrument_type": "Lease",
                "instrument_no": no,
                "recording_date": "2013-10-04",
                **parties,
            }
        )
        return f"recorder/{no}.lease.yaml", DeedExtraction(
            doc_id=no, source_path=f"/x/{no}.png", kind="deed", dpi=300, deed=deed
        )

    corpus = Corpus(
        deeds=[
            _leasehold("L1", lessor="Landlord Inc.", lessee="Tenant Corp."),
            _leasehold("A1", assignor="Old Landlord", assignee="New Landlord"),
            _leasehold("E1", easement_grantor="Servient Co.", easement_grantee="Dominant Co."),
            _leasehold("M1", mortgagor="Borrower Inc.", mortgagee="Lender Corp."),
            _leasehold("N1"),
        ]
    )
    by_ref = {e.ref: e for e in build_timeline(corpus, include_curated=False)}
    assert by_ref["L1"].title == "Lease L1: Landlord Inc. → Tenant Corp."
    assert by_ref["L1"].parties == ("Landlord Inc.", "Tenant Corp.")
    assert by_ref["A1"].title == "Lease A1: Old Landlord → New Landlord"
    assert by_ref["E1"].title == "Lease E1: Servient Co. → Dominant Co."
    assert by_ref["M1"].parties == ("Borrower Inc.", "Lender Corp.")
    # No party fields at all still degrades to the old placeholder rather than inventing one.
    assert by_ref["N1"].title == "Lease N1: ? → ?"


def test_build_timeline_dedups_same_event_across_sources() -> None:
    # Same permit + same public-notice date reported by two different artifacts.
    corpus = Corpus(
        permits=[
            _permit("oepa/permit.npdes.yaml", no="2PH00006", pn="2025-04-28", end="2025-05-28"),
            _permit("oepa/fact-sheet.npdes.yaml", no="2PH00006", pn="2025-04-28", end="2025-05-28"),
        ]
    )
    events = build_timeline(corpus, include_curated=False)
    notices = [e for e in events if e.category == "npdes_public_notice"]
    assert len(notices) == 1  # collapsed to one event
    assert notices[0].also_sources == ("oepa/fact-sheet.npdes.yaml",)


def test_build_timeline_keeps_differing_dates_separate() -> None:
    # Same permit but two *different* public-notice dates must NOT collapse.
    corpus = Corpus(
        permits=[
            _permit("oepa/a.npdes.yaml", no="2PH00006", pn="2025-04-28", end="2025-05-28"),
            _permit("oepa/b.npdes.yaml", no="2PH00006", pn="2025-06-17", end="2025-05-28"),
        ]
    )
    notices = [
        e
        for e in build_timeline(corpus, include_curated=False)
        if e.category == "npdes_public_notice"
    ]
    assert {e.date for e in notices} == {"2025-04-28", "2025-06-17"}


def test_zoning_events_resolve_to_the_single_data_center_amendment() -> None:
    """The American Township zoning basis must be ONE event, not one per re-adoption date.

    The resolution PDF has no change-log, so the projector must not stamp every trustee
    re-adoption with the data-center caption (the "same change five times" defect). It resolves
    to the single carrier the corpus content-verifies — Res #09-082025, adopted 2025-09-08.
    """
    events = _zoning_events(Settings(data_dir=REPO_ROOT / "data"))
    assert len(events) == 1, [e.ref for e in events]
    (event,) = events
    assert event.category == "zoning_amendment"
    assert event.date == "2025-09-08"
    assert event.ref == "amtwp-zoning-2025-09-08"
    # The pre-deal re-adoptions must no longer masquerade as the data-center change.
    assert not {"2021-02-11", "2024-01-08", "2024-08-28"} & {event.date}
    # Honest tagging: an inference corroborated by the township minutes, not a bare assertion.
    assert "inference" in event.detail.lower()
    assert "american-township/meetings/meeting-summaries.yaml" in event.also_sources


def test_zoning_events_gated_out_of_scope() -> None:
    """A sibling site whose scope excludes ``lacrpc/`` gets no Lima zoning event (#762)."""
    settings = Settings(data_dir=REPO_ROOT / "data")
    assert _zoning_events(settings, scope=CorpusScope(include=("oepa/",))) == []


def test_curated_corridor_vocabulary_follows_the_injected_settings() -> None:
    """The curated half must read the corridor subjects of the site it is *told* to build (#2025).

    ``build_timeline`` used to take the vocabulary from ``get_settings()``, which is
    ``lru_cache``d on the process-global active site. ``export.py`` threads ``scope`` but
    exports with an injected ``Settings``, so a peer export read the right *files* and then
    filtered them through the default site's vocabulary — Findlay's three One Power meetings
    fell out of a 14-event chronology, silently, in every programmatic export (the whole test
    suite's shared bundle fixtures included). The CLI was unaffected, so the committed bundle
    and the suite's export of it disagreed with no test in a position to notice.

    Both calls below read the SAME files — ``scope`` is pinned to Findlay's — so the only
    variable is which profile supplies ``corridor_subjects``.
    """
    corpus = Corpus()
    scope = effective_corpus_scope(get_profile("findlay"))

    def corridors(site: str) -> set[str]:
        events = build_timeline(
            corpus, scope=scope, settings=Settings(data_dir=REPO_ROOT / "data", site=site)
        )
        return {
            subject
            for e in events
            if e.category == "subdivision_meeting"
            for subject in e.title.rsplit("(corridor: ", 1)[-1].rstrip(")").split(", ")
        }

    # Findlay declares one_power; Lima does not. Read with Findlay's own vocabulary, its One
    # Power meetings are on the chronology.
    assert "one_power" in corridors("findlay")
    # Read with Lima's vocabulary over the very same files, they are not — which is exactly
    # what a peer export produced before the settings were threaded.
    assert "one_power" not in corridors("lima")
    # `datacenter` is in both vocabularies, so it survives either way: proof the difference is
    # the vocabulary and not the scope silently emptying.
    assert "datacenter" in corridors("findlay") & corridors("lima")


# --- the wastewater-compliance genres (#1746/#2077/#2079) ------------------------------------


def _inspection(rel: str, **kw: object) -> tuple[str, InspectionExtraction]:
    return rel, InspectionExtraction(
        doc_id=rel,
        source_path=f"/x/{rel}",
        kind="inspection",
        dpi=200,
        inspection=ComplianceInspection(permit_no="2PE00000", facility="Lima WWTP", **kw),
    )


def _order(rel: str, **kw: object) -> tuple[str, OrderExtraction]:
    return rel, OrderExtraction(
        doc_id=rel,
        source_path=f"/x/{rel}",
        kind="order",
        dpi=200,
        order=EnforcementOrder(permit_no="2PE00000", respondent="City of Lima", **kw),
    )


def test_inspection_events_date_on_the_visit_not_the_letter() -> None:
    """An inspection is a thing that happened at the plant, weeks before the letter reporting it."""
    corpus = Corpus(
        inspections=[
            _inspection(
                "oepa/lima/a.inspection.yaml",
                inspection_date="2026-07-07",
                report_date="2026-07-16",
                type_code="CEI",
            )
        ]
    )
    (event,) = [
        e
        for e in build_timeline(corpus, include_curated=False)
        if e.category == "agency_inspection"
    ]
    assert event.date == "2026-07-07"
    assert "reported 2026-07-16" in event.detail


def test_inspection_with_only_a_report_date_contributes_nothing() -> None:
    """No fabricated visit: `oepa/lima/edoc-3170414.inspection.yaml` is in exactly this state."""
    corpus = Corpus(
        inspections=[_inspection("oepa/lima/b.inspection.yaml", report_date="2016-07-20")]
    )
    assert not [
        e
        for e in build_timeline(corpus, include_curated=False)
        if e.category == "agency_inspection"
    ]


def test_twin_portal_captures_of_one_inspection_collapse_to_one_event() -> None:
    """12 `v2` clusters in `document-versions.yaml` are one letter served at two docids.

    The key is the VISIT (permit + date + type), which is what two readings of one letter agree
    about — not the cluster manifest, which `watermark.pipeline` cannot import.
    """
    corpus = Corpus(
        inspections=[
            _inspection(
                "oepa/lima/edoc-1914739.inspection.yaml",
                inspection_date="2016-07-13",
                type_code="RI",
            ),
            _inspection(
                "oepa/lima/edoc-467350.inspection.yaml",
                inspection_date="2016-07-13",
                type_code="RI",
            ),
        ]
    )
    (event,) = [
        e
        for e in build_timeline(corpus, include_curated=False)
        if e.category == "agency_inspection"
    ]
    assert event.also_sources == ("oepa/lima/edoc-467350.inspection.yaml",)


def test_two_inspections_of_one_plant_on_one_day_stay_separate() -> None:
    """2017-12-05 and 2019-04-04 each carry a CEI *and* a biosolids inspection — hence the type."""
    corpus = Corpus(
        inspections=[
            _inspection(
                "oepa/lima/cei.inspection.yaml", inspection_date="2017-12-05", type_code="CEI"
            ),
            _inspection(
                "oepa/lima/biosolids.inspection.yaml",
                inspection_date="2017-12-05",
                inspection_type="Biosolids Generator Inspection",
            ),
        ]
    )
    events = [
        e
        for e in build_timeline(corpus, include_curated=False)
        if e.category == "agency_inspection"
    ]
    assert len(events) == 2
    assert not any(e.also_sources for e in events)


def test_order_events_ignore_a_disputed_case_no_when_deduping() -> None:
    """One 2016-07-11 letter at two docids; one capture invented a case_no from the permit number.

    Keying on the identifier the two readings DISPUTE would publish the letter twice.
    """
    corpus = Corpus(
        orders=[
            _order(
                "oepa/lima/edoc-1914761.order.yaml",
                instrument="correspondence",
                issued_date="2016-07-11",
            ),
            _order(
                "oepa/lima/edoc-463755.order.yaml",
                instrument="correspondence",
                issued_date="2016-07-11",
                case_no="2PE00000",
            ),
        ]
    )
    (event,) = [
        e
        for e in build_timeline(corpus, include_curated=False)
        if e.category == "enforcement_order"
    ]
    assert event.also_sources == ("oepa/lima/edoc-463755.order.yaml",)


def test_an_order_event_names_the_document_and_pages_its_envelope_declares() -> None:
    """The row's citation must be able to locate the record, not only its extraction (#2293).

    Carried verbatim off the envelope: the declared `source_path`, and `pages_read` as written
    (0-based — the feed tier lifts it). A two-page read stays two pages; it is never collapsed
    to one, and never widened to a range.
    """
    rel = "oepa/lima/edoc-4192703.order.yaml"
    corpus = Corpus(
        orders=[
            (
                rel,
                OrderExtraction(
                    doc_id="edoc-4192703-cf6d1893",
                    source_path="data/documents/oepa/lima/edoc-4192703.pdf",
                    kind="order",
                    pages_read=[0, 3],
                    dpi=150,
                    order=EnforcementOrder(instrument="NOV", issued_date="2026-07-16"),
                ),
            )
        ]
    )
    (event,) = build_timeline(corpus, include_curated=False)
    assert event.source == rel  # the reviewed artifact is still the citable source
    assert event.source_doc == "data/documents/oepa/lima/edoc-4192703.pdf"
    assert event.source_pages == (0, 3)


def test_a_pageless_manual_read_names_its_document_and_no_page() -> None:
    """A native Word letter has no pages: `pages_read: []` is the truth and stays empty."""
    corpus = Corpus(
        orders=[
            (
                "oepa/lima/letter.order.yaml",
                OrderManualRead(
                    doc_id="letter",
                    source_path="data/documents/oepa/lima/letter.doc",
                    kind="order",
                    pages_read=[],
                    method="text extracted from the native Word letter (textutil)",
                    order=EnforcementOrder(instrument="correspondence", issued_date="2011-12-09"),
                ),
            )
        ]
    )
    (event,) = build_timeline(corpus, include_curated=False)
    assert event.source_doc == "data/documents/oepa/lima/letter.doc"
    assert event.source_pages == ()


def test_a_collapsed_twin_keeps_the_primary_artifacts_own_locator() -> None:
    """`source`, `source_doc` and `source_pages` describe ONE artifact — the surviving primary.

    Folding the second capture's pages in would cite pages of a file the row does not name.
    """

    def capture(docid: str, pages: list[int]) -> tuple[str, OrderExtraction]:
        return f"oepa/lima/{docid}.order.yaml", OrderExtraction(
            doc_id=docid,
            source_path=f"data/documents/oepa/lima/{docid}.pdf",
            kind="order",
            pages_read=pages,
            dpi=150,
            order=EnforcementOrder(
                permit_no="2PE00000", instrument="correspondence", issued_date="2016-07-11"
            ),
        )

    corpus = Corpus(orders=[capture("edoc-1914761", [0]), capture("edoc-463755", [0, 1])])
    (event,) = build_timeline(corpus, include_curated=False)
    assert event.source == "oepa/lima/edoc-1914761.order.yaml"
    assert event.source_doc == "data/documents/oepa/lima/edoc-1914761.pdf"
    assert event.source_pages == (0,)
    assert event.also_sources == ("oepa/lima/edoc-463755.order.yaml",)


def test_every_committed_lima_compliance_event_carries_its_envelopes_locator() -> None:
    """Against the real corpus: each row's locator IS what its primary artifact declares.

    Read back from the committed YAML rather than from the models, so a builder that dropped or
    rewrote the locator cannot agree with itself. Covers both order envelopes (render receipt and
    declared manual read) and the two sibling genres that share the pattern.
    """
    settings = Settings(data_dir=REPO_ROOT / "data", site="lima")
    events = [
        e
        for e in build_timeline(settings=settings)
        if e.category in {"enforcement_order", "agency_inspection", "compliance_progress_report"}
    ]
    assert len(events) > 40
    for e in events:
        raw = safe_load((settings.extracted_dir / e.source).read_text(encoding="utf-8"))
        assert e.source_doc == raw["source_path"], e.source
        assert list(e.source_pages) == raw["pages_read"], e.source
    # The pageless case is real, not hypothetical: at least one committed order declares none.
    assert any(not e.source_pages for e in events if e.category == "enforcement_order")


def test_a_deed_and_a_permit_event_name_the_document_and_pages_read() -> None:
    """The envelope's locator rides every genre's row, and both dates off one permit share it."""
    rel_d, deed = _deed("recorder/1.deed.yaml", no="1", date="2025-08-13", grantor="A", grantee="B")
    deed.source_path = "data/documents/recorder/1.pdf"
    deed.pages_read = [0, 1, 2]
    rel_p, permit = _permit("oepa/p.npdes.yaml", no="2PX", pn="2025-01-02", end="2025-02-03")
    permit.source_path = "data/documents/oepa/p.pdf"
    permit.pages_read = [4]
    events = build_timeline(
        Corpus(deeds=[(rel_d, deed)], permits=[(rel_p, permit)]), include_curated=False
    )
    by_cat = {e.category: e for e in events}
    assert by_cat["deed_recorded"].source_doc == "data/documents/recorder/1.pdf"
    assert by_cat["deed_recorded"].source_pages == (0, 1, 2)
    for cat in ("npdes_public_notice", "npdes_comment_deadline"):
        assert by_cat[cat].source_doc == "data/documents/oepa/p.pdf"
        assert by_cat[cat].source_pages == (4,)


def test_a_transcribed_permit_names_its_instrument_and_never_a_page() -> None:
    """A hand transcription was never rendered: its envelope declares no pages, so none appear.

    And when it names its instrument only under `sources`, the event carries no document either
    — picking one of several sources as "the" document is a choice the artifact did not make.
    """
    permit = NpdesPermit(permit_no="2GX", facility_name="W", public_notice_date="2025-03-04")
    named = NpdesTranscription(
        source_path="data/documents/oepa/t.pdf",
        sources=[{"path": "data/documents/oepa/t.pdf"}],
        permit=permit,
    )
    unnamed = NpdesTranscription(
        sources=[{"path": "data/documents/oepa/u.pdf"}],
        permit=permit.model_copy(update={"permit_no": "2GY"}),
    )
    events = build_timeline(
        Corpus(permits=[("oepa/t.npdes.yaml", named), ("oepa/u.npdes.yaml", unnamed)]),
        include_curated=False,
    )
    by_ref = {e.ref: e for e in events}
    assert (by_ref["2GX"].source_doc, by_ref["2GX"].source_pages) == (
        "data/documents/oepa/t.pdf",
        (),
    )
    assert (by_ref["2GY"].source_doc, by_ref["2GY"].source_pages) == ("", ())


def test_every_committed_lima_deed_permit_action_and_plan_event_carries_its_locator() -> None:
    """Against the real corpus, read back from the committed YAML (as for the compliance genres).

    A hand-transcribed permit declares no `pages_read`, so an absent key must come through as no
    pages rather than be defaulted into one.
    """
    settings = Settings(data_dir=REPO_ROOT / "data", site="lima")
    cats = {
        "deed_recorded",
        "npdes_public_notice",
        "npdes_comment_deadline",
        "epa_permit_action",
        "site_plan",
    }
    events = [e for e in build_timeline(settings=settings) if e.category in cats]
    assert {e.category for e in events} == cats
    for e in events:
        raw = safe_load((settings.extracted_dir / e.source).read_text(encoding="utf-8"))
        assert e.source_doc == (raw.get("source_path") or ""), e.source
        assert list(e.source_pages) == (raw.get("pages_read") or []), e.source
    # The pageless render is real too: one committed EPA action is a native file with no pages.
    assert any(not e.source_pages for e in events if e.category == "epa_permit_action")


def test_undated_order_contributes_nothing() -> None:
    corpus = Corpus(orders=[_order("oepa/lima/x.order.yaml", instrument="DFFO")])
    assert not build_timeline(corpus, include_curated=False)


def test_progress_report_dates_on_the_filing_and_joins_on_the_docket() -> None:
    """Every committed Lima progress report leaves `permit_no` null and names the decree docket."""
    corpus = Corpus(
        progress_reports=[
            (
                "oepa/lima/p.progress-report.yaml",
                ProgressReportExtraction(
                    doc_id="p",
                    source_path="/x/p",
                    kind="progress-report",
                    dpi=200,
                    progress_report=ComplianceProgressReport(
                        instrument="Consent Decree",
                        case_no="3:14-CV-02551-JZ",
                        paragraph="33",
                        respondent="City of Lima, Ohio",
                        report_date="2017-07-31",
                        period_start="2017-01-01",
                        period_end="2017-06-30",
                    ),
                ),
            )
        ]
    )
    (event,) = build_timeline(corpus, include_curated=False)
    assert event.date == "2017-07-31"  # the filing, not the period it covers
    assert event.ref == "progress-3:14-CV-02551-JZ-2017-01-01"
    assert "period 2017-01-01 \u2192 2017-06-30" in event.detail


def test_a_request_letters_proposed_milestones_are_not_published_as_obligations() -> None:
    """A respondent's request is not an order, and its milestones were imposed by nobody.

    The county's 2011-12-09 extension letter reached the timeline with #2083. Its extraction
    labels all four milestones ``Proposed:``; the row must say so rather than "4 obligation(s)".
    An instrument that labels none is counted exactly as before.
    """
    events = build_timeline(settings=Settings(data_dir=REPO_ROOT / "data", site="lima"))
    orders = {e.date: e for e in events if e.category == "enforcement_order"}
    request = orders["2011-12-09"].detail
    assert request.startswith("4 proposed obligation(s), none imposed by this instrument")
    assert orders["2005-05-31"].detail.startswith("11 obligation(s);")


def test_the_committed_lima_enforcement_arc_reaches_the_timeline() -> None:
    """The four spot-checks of the 1994 -> 2043 arc, against the real committed corpus."""
    events = build_timeline(settings=Settings(data_dir=REPO_ROOT / "data", site="lima"))
    orders = {e.date: e for e in events if e.category == "enforcement_order"}
    assert "consent decree" in orders["2015-01-13"].title
    assert "3:14-CV-02551-JZ" in orders["2015-01-13"].title
    assert "DFFO" in orders["1994-02-25"].title
    assert "V-W-05-AO-08" in orders["2005-02-07"].title
    assert "NOV" in orders["2026-07-16"].title


def test_a_flagged_artifact_warning_reaches_the_row_it_dates() -> None:
    """`oepa/lima/edoc-3063821` is a MANSFIELD letter shelved under Lima's permit (custody, not
    attribution). The catalog raises the attribution as a follow-up rather than moving a source
    byte, so the chronology carries the artifact's own flag instead of asserting Lima context.
    """
    corpus = Corpus(
        orders=[
            _order(
                "oepa/lima/edoc-3063821.order.yaml",
                instrument="correspondence",
                issued_date="2020-03-04",
                warnings=[
                    "Permit number may be a placeholder; verify against permit records.",
                    "\u26a0\ufe0f MISFILED AT THE AGENCY — this document's subject is the "
                    "MANSFIELD WWTP in RICHLAND County, not Lima.",
                ],
            )
        ]
    )
    (event,) = build_timeline(corpus, include_curated=False)
    assert "MISFILED AT THE AGENCY" in event.detail
    # Only the FLAGGED warning; the routine OCR caveat stays on the artifact.
    assert "placeholder" not in event.detail


def test_every_twin_the_timeline_collapses_is_a_declared_document_cluster() -> None:
    """The two dedup mechanisms must agree about what is one document (#2081).

    `pipeline.timeline` collapses on the real-world EVENT (permit + date + instrument/type) and
    `site.docversions` collapses on the declared DOCUMENT cluster, and they are deliberately
    independent — the pipeline tier cannot import the site tier. Independent is not free to
    disagree: the 2022-06-27 hexavalent-chromium letter was served at two portal docids, the
    timeline collapsed it, and `document-versions.yaml` did not declare it, so the chronology
    showed one filing while the documents feed showed two.

    A failure here is a REVIEW, not a rename. Either a new twin needs declaring, or two genuinely
    distinct instruments are colliding on the event key and need a distinguishing field — and the
    manifest is a curated reading of committed evidence, so which one it is has to be read off
    the sources, never guessed from the collision.
    """
    settings = Settings(data_dir=REPO_ROOT / "data", site="lima")
    manifest = yaml.safe_load(
        (REPO_ROOT / "data" / "site" / "document-versions.yaml").read_text(encoding="utf-8")
    )
    declared = {
        frozenset(pair)
        for cluster in manifest["clusters"]
        for pair in combinations(sorted(m["rel"] for m in cluster["members"]), 2)
    }

    def source_of(rel: str) -> str:
        raw = yaml.safe_load((settings.extracted_dir / rel).read_text(encoding="utf-8"))
        return str(raw.get("source_path", "")).removeprefix("data/documents/")

    genres = {"enforcement_order", "agency_inspection", "compliance_progress_report"}
    undeclared = [
        (event.date, source_of(event.source), source_of(other))
        for event in build_timeline(settings=settings)
        if event.category in genres
        for other in event.also_sources
        if frozenset((source_of(event.source), source_of(other))) not in declared
    ]
    assert not undeclared, (
        "the timeline collapsed these captures as one event, but "
        "`data/site/document-versions.yaml` does not declare them as one document — so the "
        "chronology shows one filing and the documents feed shows two:\n"
        + "\n".join(f"  {d}  {a}  +  {b}" for d, a, b in undeclared)
    )
