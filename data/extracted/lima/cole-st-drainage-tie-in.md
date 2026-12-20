# Lima data-center campus — the Cole St. drainage question, tested with geometry

**Issue:** #2090 (sub-issue of #1261; bears on #1760 and lead `SSO-DESIGN-STORM`) · **As of:** 2026-12-20

**Outcome:** **negative, at `[inference]` strength.** No connection to the City of Lima's
collection system is drawn anywhere in the approved plan set `[verified]`. The one point of
connection it draws (structure 47) sits on an Allen County main in W Bluelick Rd. That point is
0.98 mi from the City's nearest overflow point (SSO 333, also its northernmost, which the tie-in
lies about 0.93 mi due north of), 3.1 mi from outfall 037, and 0.45 mi from the County's
American-Bath WWTP. Every primary record that names a receiving plant names American-Bath, so the
records support an American-Bath destination at `[inference]` strength. They do **not** exclude
City flow outright: whether the tie-in lies in the Cole St. basin, or upstream of outfall 037,
stays `[open]` until the route past structure 47 and the basin boundary are on the record (§5).
The Cole St. convergence is **retired as a drawn-pathway coincidence**: nothing drawn or
authorized connects the campus to it, and the street name was the only link.

It is not a `[verified]` negative, because two records that would make it one are missing (§5).
It also does **not** cover the separate "FM-2" pathway to the City. The County procured that pipe,
but no primary record draws or authorizes it, and the hydrology model now holds it out of the
balance as `planned` (§4).

The arithmetic is reproducible: `watermark.hydrology.tiein.screen_tie_in()` reads the committed
extractions below and returns every figure in this document. `tests/test_hydro_tiein.py` pins
them.

---

## 1. The question

The campus is at 4110 N Cole St. The 2015 federal consent decree (Case 3:14-CV-02551-JZ,
Appendix A Table A.1) schedules a **Cole St. SSO basin**. The City's 2022 NPDES renewal
application lists **CSO outfall 037, "North Sore [sic] @ Cole"**. The question was whether
campus wastewater drains to either.

The basin is SSO and outfall 037 is CSO. These are different things, and until now nothing tied
the campus to either. All that linked them was the name "Cole".

## 2. What the plan set draws `[verified]`

From the approved BOSC-1A plan set (Ohio EPA eDocs 4230061 and 4230062, DSW-7312, approved
2026-08-14; `data/extracted/permits/4230061.plan.yaml`, `4230062.plan.yaml`):

- 24" gravity sanitary from Building 1A runs to a **temporary** lift station at the Cole St / Beery
  Rd roundabout. A "FUTURE LIFT STATION (BY OTHERS)" is drawn beside it.
- A 6" force main runs about 3,166 ft south along Cole St and then southeast. A 12" gravity tail
  then runs south through structures 2C, 2B, 2A and 45 to **structure 47 on the existing 10" SAN
  in Bluelick Rd** (1A-C-5000, 1A-C-5121). Inverts at 47 are 816.08 (12" N, in) and 815.91 (10" E,
  out) (profile 1A-SSWR-0041).
- The note at 47 reads: "REMOVE THE EXISTING MANHOLE AND RECONNECT THE SANITARY MAIN. COORDINATE …
  WITH THE ALLEN COUNTY SANITARY ENGINEERING DEPARTMENT." The sewer-testing notes cite the County
  department's specification. No City point of connection is drawn anywhere in the set.

## 3. Where that is on the ground `[inference]`, ±100 ft

`data/extracted/permits/4230061.tie-in.yaml` georeferences structure 47 from the set's **own
survey control**. The title sheet prints Ohio State Plane North (NAD83(2011), US ft) coordinates
for control points #204, #205 and #206 on W Bluelick Rd, and plots them on its 1" = 300' index map.

| Check | Result |
|---|---|
| Similarity fit, 3 control points → State Plane | max residual **1.2 ft** |
| Fitted scale vs printed 1" = 300' at 200 DPI | **1.000** (1.50007 ft/px vs 1.5) |
| Fitted rotation | −0.015° (the sheet is north-up) |
| Structure 47 | E 1,519,040 · N 412,580 ftUS → **40.78764, −84.12326** |
| Control #206 sanity check | plots on Cole St, ~0.36 mi due north of American-Bath WWTP (ECHO) |

Structure 47 is not labelled on the index map. Its position was transferred from the 1" = 200'
overall sanitary plan, where it is labelled. The transfer is the weak step, so the tie-in is held
to ±100 ft even though the control fit closes to about a foot.

## 4. Measured against the City's overflow inventory

`data/extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml` transcribes every overflow point
the City filed with Ohio EPA in 2022 (Form 2A). That is 34 specifically-constructed SSO relief
points and 19 distinct CSO outfalls (CSO 003 is printed twice). Each row was checked against the
page image. The rows carry the City's own coordinates. `[verified]`

| From structure 47 to … | Distance | Source of the far point |
|---|---|---|
| Nearest City overflow point: SSO **333** "Lewis Ave. & Burch Ave." | **0.98 mi** (5,180 ft) | 2022 application, p. 7 |
| CSO outfall **037** "North Sore @ Cole" | **3.10 mi** (16,360 ft) | 2022 application, p. 11 |
| American-Bath WWTP (County, NPDES OH0023841) | **0.45 mi** (2,365 ft) | ECHO |
| City of Lima WWTP (OH0026069) | **4.47 mi** (23,619 ft) | ECHO |

SSO 333 is also the **northernmost** point in the City's whole inventory. Measured due north
rather than in a straight line, the tie-in sits about 4,916 ft (0.93 mi) north of it, roughly
fifty times the tie-in's tolerance. `[inference]` from the
measurements above.

**What the distances do and do not show.** Distance is not drainage. A sewer can carry flow a long
way. What the geometry establishes is that the tie-in is on a County main, well outside the
footprint of every overflow point the City has declared, and a few blocks from the County plant.
Flow from it could reach the City's Cole St. basin or outfall 037 only if the County main
discharged **into** the City's collection system downstream of structure 47. Nothing in the corpus
says it does. Three records point the other way:

- `[verified]` The **Allen County Sanitary Engineer** wrote on 2025-12-03 authorizing "the Allen
  County – American-Bath POTW" to receive the campus's industrial or non-domestic wastewater "into
  our sanitary sewer system" (eDoc 4116228;
  `data/extracted/oepa/lima/2dp00130-conveyance-and-authorization.yaml`). This is the receiving
  utility speaking, not the applicant.
- `[verified]` The applicant's flow schematic routes cooling-tower blowdown **and** sanitary flow
  into one lift station and then "TO SANITARY SEWER" (eDoc 4116227). So the non-domestic stream is
  on this same drawn pathway.
- `[verified]` The PTI application (eDoc 4230068) names American/Bath WWTP as the receiving plant
  and answers **NO** to overflows or bypasses both upstream and downstream of the point of
  connection. This is a self-report and carries no weight on its own. It agrees with the two
  records above; it does not upgrade them.

### The hydrology model's FM-2 is a different, undrawn pathway

When this finding was written, `data/reference/hydrology/network.yaml` (`bosc-fm2-return`) and
`routing.yaml` routed a **2.5 MGD industrial discharge** from the campus by a 16" force main "FM-2"
to the City's 78" sewer at Woodward Ave & Grand Ave, and on to the Lima WWTP. Both marked that
route `confirmed`. Its only cited source was the Periplus frozen import
`data/reference/periplus/watch-items.geojson` (`bosc-fm2`, `watch-lima-fm2-terminus`), and **that
source marks both features `status: planned`**.

One primary record does describe the pipe. The County's RFQ for a construction manager at risk on
the BOSC Pump Station & Forcemain (Res #137-26, 2026-02-26; `bosc-prr-production-2026-06-12`
pp. 87-95) procures a 16-inch, ~17,900 LF forcemain from the BOSC pump station to the City's 78-inch
gravity sewer at Woodward & Grand `[verified]`. That is a procurement, not a connection. No approved
plan draws an FM-2, and the approved plan set here draws no line labelled FM-2. No permit or
authorization covers discharge through it: the one non-domestic discharge authorization on record
goes to American-Bath, not the City. And the 2.5 MGD is the pump station's firm capacity at full
build-out, shared with the 10-inch main to American Bath. It is not a flow through FM-2. If an FM-2
to the City is built and used, it would reopen a City-system question, and nothing here rules that
out.

**The model has since been re-graded** (#2090 follow-up). `routing.yaml` now grades FM-2 `planned`:
procured on a primary record, but not drawn on an approved plan, not authorized, and carrying no
documented flow. Like the theorized FM-3, it is held out of the balance. The 2.5 MGD what-if
survives as the off-by-default theory `fm2-city-forcemain` (`theories.yaml`), which adds the pump
station's whole capacity as an upper bound.

## 5. What stays open

- **The route past structure 47** `[open]`. The set draws the 10" Bluelick main leaving 47 eastward
  (the 10" E invert) and stops. The Allen County Sanitary Engineering collection-system map, or the
  American-Bath sub-district record, would close this. It is the one record between "drawn to a
  County main next to the County plant" and a `[verified]` negative.
- **The Cole St. basin boundary** `[open]`. No sewershed polygon for any of the consent decree's
  basins is in the corpus. The 2022 application lists overflow **points** and never says which
  basin each relieves. So this screen tests distance to points, not containment in the basin. The
  City's SSO basin sewershed maps or Long-Term Control Plan would close it.
- **The permanent pump station** `[open]`. It is named at 2,700 GPM (4230062, 1A-C-5900) but not
  drawn, and its force main and receiving point are not on the record. The temporary station
  carries "Phase Day 1" flows only. A later permit could connect elsewhere. This finding is about
  the pathway that is drawn and approved, not every pathway the campus could ever have.
- **FM-2** `[open]`. Procured, not drawn or authorized; held out of the model. See §4.

## 6. Re-run triggers

Re-run `screen_tie_in()` and revisit this finding if any of these happens:

- A sewer PTI or IDP for the permanent pump station is filed.
- The County collection-system map or the City's basin maps are produced.
- Any record surfaces that draws or permits an FM-2.
