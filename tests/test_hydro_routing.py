"""Data-driven discharge routing: the committed table loads, and Shawnee II's BOSC
route is theorized (held out of the balance) while the American/Lima routes are
confirmed — encoding 'BOSC output to Lima + American only; Shawnee II unrouted'.
"""

from __future__ import annotations

from watermark.config import Settings
from watermark.hydrology.balance import build_water_balance
from watermark.hydrology.routing import load_routing


def test_routing_table_loads(hydro_settings: Settings) -> None:
    routing = load_routing(settings=hydro_settings)
    assert routing is not None, "committed routing.yaml should load"
    # WWTP -> stream routes match the cited fact sheets.
    assert routing.receiving_for("watch-american-ii-wwtp")[0] == "Dug Run"
    assert routing.receiving_for("watch-shawnee-ii-wwtp")[0] == "Ottawa River"
    # Unknown node -> no route, never invented.
    assert routing.receiving_for("nope") == (None, "")


def test_routing_table_carries_structured_design_flows(hydro_settings: Settings) -> None:
    """WS-22 (issue 1622): design flows are a structured, document-cited field on the routing
    table — the analog of the ECHO design_flow_mgd column — not a first-match regex over prose."""
    routing = load_routing(settings=hydro_settings)
    assert routing is not None
    # Each accessor returns (design flow MGD, its authoritative NPDES citation) so the value's
    # real source travels with it into the evidence record, not a generic watch-item id.
    assert routing.design_flow_for("watch-american-ii-wwtp") == (
        1.2,
        "Ohio EPA fact sheet 2PH00006 (American II WWTP)",
    )
    mgd, cite = routing.design_flow_for("watch-american-bath-wwtp")
    assert mgd == 1.5 and "2PH00007" in (cite or "")
    # Shawnee II's summary states an expansion (2.0 -> 3.0 MGD); the structured value pins the
    # post-expansion design flow rather than depending on which prose token the regex catches.
    mgd, cite = routing.design_flow_for("watch-shawnee-ii-wwtp")
    assert mgd == 3.0 and "2PK00002" in (cite or "")
    mgd, cite = routing.design_flow_for("watch-lima-wwtp")
    assert mgd == 18.5 and "2PE00000" in (cite or "")
    # FM-2 is PLANNED (#2090 follow-up): no flow is curated on it, and none would be served.
    assert routing.forcemain_design_flow("bosc-fm2") == (None, None)
    # Unknown ids -> no invented flow, and no dangling citation.
    assert routing.design_flow_for("nope") == (None, None)
    assert routing.forcemain_design_flow("bosc-fm1") == (None, None)  # no flow curated for FM-1


def test_bosc_routing_confirmed_planned_theorized(hydro_settings: Settings) -> None:
    routing = load_routing(settings=hydro_settings)
    assert routing is not None
    confirmed_targets = {t for r in routing.confirmed_bosc_routes() for t in r.to}
    planned_targets = {t for r in routing.planned_bosc_routes() for t in r.to}
    theorized_targets = {t for r in routing.theorized_bosc_routes() for t in r.to}
    # BOSC output is confirmed to the American plants (FM-1) only.
    assert "watch-american-ii-wwtp" in confirmed_targets
    assert "watch-american-bath-wwtp" in confirmed_targets
    # FM-2 to the City is PLANNED: procured (County CMAR RFQ) but never drawn on an approved plan
    # or authorized, so the City terminus is not a confirmed receiver (#2090 follow-up).
    assert "watch-lima-fm2-terminus" in planned_targets
    assert "watch-lima-fm2-terminus" not in confirmed_targets
    fm2 = routing.route("bosc-fm2")
    assert fm2 is not None and fm2.design_flow_mgd is None
    assert "137-26" in (fm2.citation or "")  # the procurement record that makes it "planned"
    # Shawnee II is theorized only — not a confirmed BOSC receiver.
    assert "watch-shawnee-ii-wwtp" in theorized_targets
    assert "watch-shawnee-ii-wwtp" not in confirmed_targets


def test_campus_receivers_maps_node_to_forcemain(hydro_settings: Settings) -> None:
    routing = load_routing(settings=hydro_settings)
    assert routing is not None
    receivers = routing.campus_receivers()
    # FM-1 -> American Bath + American II; Lima (FM-2, planned) and Shawnee II (FM-3,
    # theorized) are not receivers.
    assert "watch-lima-fm2-terminus" not in receivers
    assert receivers["watch-american-ii-wwtp"] == "bosc-fm1"
    assert receivers["watch-american-bath-wwtp"] == "bosc-fm1"
    assert "watch-shawnee-ii-wwtp" not in receivers


def test_balance_surfaces_theorized_shawnee_routing(hydro_settings: Settings) -> None:
    """The balance must flag Shawnee II's theorized and FM-2's planned routing as excluded."""
    balance = build_water_balance(settings=hydro_settings, live=False)
    joined = " ".join(balance.warnings).lower()
    assert "theorized" in joined and "shawnee" in joined
    assert "bosc-fm2" in joined and "planned" in joined
    # The WWTP receiving-water routing still resolves (no regression).
    receiving = {
        n.node.name: n.node.receiving_water for n in balance.nodes if n.node.role == "wwtp"
    }
    assert any(v == "Ottawa River" for v in receiving.values())


def test_a_flow_on_an_unconfirmed_route_is_never_served(hydro_settings: Settings) -> None:
    """Even a curated magnitude on a planned/theorized route yields no flow (#2090 follow-up)."""
    routing = load_routing(settings=hydro_settings)
    assert routing is not None
    patched = routing.model_copy(
        update={
            "bosc_routing": [
                r.model_copy(update={"design_flow_mgd": 2.5}) if r.via == "bosc-fm2" else r
                for r in routing.bosc_routing
            ]
        }
    )
    assert patched.forcemain_design_flow("bosc-fm2") == (None, None)
    promoted = patched.model_copy(
        update={
            "bosc_routing": [
                r.model_copy(update={"status": "confirmed"}) if r.via == "bosc-fm2" else r
                for r in patched.bosc_routing
            ]
        }
    )
    assert promoted.forcemain_design_flow("bosc-fm2")[0] == 2.5
