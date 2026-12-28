# The BOSC network — Maumee watershed points as one connected basin

The platform onboards each watershed point independently, but the points are **not** parallel,
independent sites: every one drains to the **same Maumee → Lake Erie system** under the **same**
2023 Maumee Watershed Nutrient TMDL phosphorus cap. They are nested nodes on one basin — exactly
the Allen County two-river logic (Auglaize in, Ottawa out) scaled to the whole network. So a
data-center sanitary/nutrient load at *any* node accumulates downstream into one fully-allocated,
Lake-Erie-bound budget.

This page is authored from the output of `watermark basin-network` (computed by
[`watermark.network`](../src/watermark/network.py); `--write` persists the
[`basin-network.yaml`](../data/reference/network/basin-network.yaml) artifact, not this
doc) over the curated topology
([`data/reference/network/topology.yaml`](../data/reference/network/topology.yaml))
and each node's own committed economy / grid / toxics artifacts. The dilution screen is **one
dimension among several** — and half the nodes are honestly *unscreened* (see below).

## Basin topology — the loads converge downstream

```text
Lake Erie  ←  Toledo  ←─ Lower Maumee ──  Defiance ─┬─ Auglaize ←─ Lima · Van Wert · Findlay · Ottawa
            (tidal outlet)                (confluence)├─ Tiffin   ←─ Bryan
                                                      └─ Upper Maumee ←─ Fort Wayne
```

**Defiance sits at the Maumee/Auglaize/Tiffin confluence and Toledo at the tidal outlet — so they
are downstream of nearly everything.** A load at Lima, Van Wert, Findlay, Ottawa (Auglaize subtree),
Bryan (Tiffin), or Fort Wayne (upper Maumee) passes through Defiance → Toledo into Lake Erie.

## Cross-site scorecard

| Node | Subtree → down | Receiving-water regime | Low-flow screen | Serving utility (¢/kWh) | County jobs Δ | mfg / info LQ | RSEI | DC |
|---|---|---|---|---|---|---|---|---|
| **Lima** | Auglaize → Defiance | effluent-dominated tributary | **violation 0.01:1** | AEP Ohio (18.6¢) | −0.2% | 2.15 / withheld | 49 | **✔ disclosed** (275 MW) |
| Van Wert | Auglaize → Defiance | effluent-dominated tributary | **violation 0.03:1** | AEP Ohio (18.6¢) | +7.7% | 3.19 / 0.09 | 15 | **✔ disclosed** (500 MW) |
| Findlay | Auglaize → Defiance | gaged tributary river | **violation 0.009:1**³ | AEP Ohio (18.6¢) | +1.2% | 2.95 / 0.28 | 29 | **✔ disclosed** (150 MW) |
| Ottawa | Auglaize → Defiance | gaged tributary river | unscreened²’³ | AEP Ohio (18.6¢) | +9.4% | 3.91 / 0.20 | 15 | — |
| Bryan | Tiffin → Defiance | effluent-dominated tributary | **violation 0.035:1**⁵ | **City of Bryan (muni, 10.8¢)** | −2.5% | 4.47 / 0.17 | 40 | — |
| Fort Wayne | upper Maumee → Defiance | diluted mainstem | unscreened¹ | I&M / AEP (11.6¢) | +11.7% | 1.79 / 0.42 | 140 | **✔ disclosed** (445 MW⁶) |
| Defiance | Maumee mainstem → Toledo | diluted mainstem | ok 10.14:1⁴ | FirstEnergy / ATSI (16.8¢) | −3.2% | 2.41 / 0.58 | 19 | — |
| Toledo | Maumee mainstem → Lake Erie | tidal / lake outlet | unscreened² | FirstEnergy / ATSI (16.8¢) | −4.8% | 1.43 / 0.42 | 124 | — |

¹ ungaged tributary / ECHO lists an outfall ditch as the primary receiver → no matchable 7Q10.
² no receiving water in the ECHO record.
³ **Blanchard River — the low flow at every gage below Findlay is REGULATED, not natural** (#1458).
Findlay screens against Ohio EPA's own at-outfall design 7Q10 (0.21 cfs at RM 56.42, fact sheet
2PD00008\*UD Table 12), not the derived 8.67 cfs at USGS 04189000: that gage is downstream of the
plant's own outfall and downstream of the Findlay Reservoir low-flow augmentation return. Where the
Blanchard is unregulated, USGS publishes a 7Q10 of 0-0.03 cfs. See
`data/reference/network/findlay-ottawa-comparison.yaml`.
*County jobs Δ = change in total covered employment, 2014 → 2024 (BLS QCEW). LQ = location quotient
(county sector share ÷ national), 2024; >1 = over-represented; "withheld" = BLS suppressed the cell to
protect an employer, which is not a zero (#2250). RSEI = TRI/RSEI
reporting facilities in the county, **EPA RSEI v2.3.12 (TRI reporting years 1988–2022)** — one
vintage network-wide, so the counts are cross-site comparable (#436). ¢/kWh = EIA-861 bundled
SSO-cohort price. Dilution ratios are screening-grade; every screened node runs on its permit's own cited design low flow — Findlay's and Defiance's are Ohio EPA's at-outfall values, not gage proxies (see ³, ⁴). DC MW is disclosed IT load.*
⁴ **Defiance** screens on the 94.1 cfs 7Q10 its fact sheet states at RM 62.05, over the permit's
6.0 MGD design flow. ECHO carries 12.0 MGD, which matches none of the permit's figures, so the
inventory corrects it by a cited curation overlay (#2371). It read "tight 6.15:1" before.
⁵ **Bryan** screens on the 0.17 cfs 7Q10 its fact sheet (Table 11, printed p. 31) states for Prairie
Creek at RM 11.01, transferred from USGS 04185000 (Tiffin River at Stryker), over the 3.1 MGD design
flow (#408). It was unscreened before, and its effluent-dominated label was an inference.
⁶ **Fort Wayne's** 445 MW is inferred, not disclosed. It is worked out from the 174 backup generators its
operating air permit covers and describes the full permitted campus. The 34 generators approved in 2024
account for about 87 MW of it, and how many of the rest are built is not on the record (#1450).

## What the network shows

1. **Receiving-water *choice* is the variable, not plant size.** Four of the five screenable
   nodes compute a **violation**: Lima **0.01:1** (18.5 MGD into an Ottawa River 7Q10 of 0.20 cfs),
   Van Wert **0.03:1** (4.0 MGD into Town Creek's 0.16 cfs), Findlay **0.009:1** (15.0 MGD into the
   0.21 cfs Ohio EPA states at its outfall), Bryan **0.035:1** (3.1 MGD into Prairie Creek's 0.17 cfs). Set against **Defiance's 10.14:1** — a 6.0 MGD plant that clears,
   because it discharges to the Maumee mainstem, where Ohio EPA states a 94.1 cfs 7Q10 at its
   outfall — the ranking is by receiver, not by plant:
   Van Wert's 4 MGD violates where Defiance's 6 MGD does not. Size is not the variable; the water
   is.

   The basin's two **largest** dischargers are **unscreened**, not passing. Toledo Bay View
   (130 MGD, a separate plant from the 22.5 MGD Lucas County WRRF this network's Toledo node
   screens) is sized by Ohio EPA on a mixing-zone study at the lake-affected river mouth, not a
   stream low flow (#2371). For Fort Wayne (74 MGD), ECHO carries no receiving water. Neither can
   be read either way. That is a gap in the record, not a clean result.

2. **Only 5 of 8 nodes are cleanly low-flow-screenable** — the rest discharge to ungaged
   tributaries or carry no receiving water in ECHO. The data gap is itself a finding: the basin is
   under-monitored, and a defensible basin-wide answer needs each tributary's own cited/gaged 7Q10
   (tracked in the per-site onboarding sub-issues).

3. **The sector mix is shared, not a Lima quirk; the direction of employment is not shared.** Every
   node is a **manufacturing-concentrated** county (mfg LQ 1.4–4.5), and the seven whose information
   sector BLS publishes are all **under-represented** in it (info LQ 0.09–0.58; Lima's is withheld).
   But total jobs from 2014 to 2024 fell in four counties (Lima, Bryan, Defiance, Toledo) and rose in
   four (Van Wert, Findlay, Ottawa, Fort Wayne). So a "shrinking" base is not a network-wide finding,
   and these baselines carry no manufacturing trend that would show one county by county.

4. **The grid is where the nodes genuinely differ:** AEP Ohio's bundled SSO (~18.6¢) vs Indiana &
   Michigan Power (~11.6¢) vs FirstEnergy/ATSI (~16.8¢) vs Bryan's **municipal** system (~10.8¢, the
   network's only non-IOU). The energy-cost structure a data center would face is node-specific.

5. **One shared sink, one shared cap.** All eight drain to Lake Erie under one TMDL phosphorus
   budget (future-growth reserve ~1.4–1.5 mt P/spring). A new sanitary load anywhere upstream
   accumulates through Defiance → Toledo into the *same* fully-allocated basin — the connectivity is
   the point.

See also [the bigger picture](bigger-picture.md) (where Lima is typical vs the outlier) and the
committed comparison artifact [`data/reference/network/basin-network.yaml`](../data/reference/network/basin-network.yaml).
