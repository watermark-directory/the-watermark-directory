# Lordstown / Trumbull Co., OH — Data-Center Activity Register

Discover-and-pin register for the Lordstown watershed point (upper **Mahoning** River). Status
**as of 2026-12-19** (#1291). Tags are BOSC evidentiary discipline: `[verified]` = cited
primary/government source, `[reference]` = secondary source (leads only, never a finding),
`[inference]` = arithmetic or pattern from cited inputs, `[open]` = not found in any public source
yet. The Village's data-center ordinances, the Supreme Court opinion and the Council / Board of
Public Affairs minutes cited below are **shelved in the corpus** under `data/documents/lordstown/`
(`village/`, `council/`, `bpa/`, `court/`), each with a `filename-map.yaml` recording its URL,
sha256 and content-verified date; what is still only cited by URL says so. Every figure is cited
or marked `[open]`. Do not bridge the Lima/Allen County graph onto Trumbull County; there is no
evidentiary link.

## Disambiguation guardrail — run first, always

- **The Village of Lordstown, Trumbull County, Ohio** is the scope. The Lordstown entries below are
  in the Village; Howland Twp and Hubbard (also Trumbull County) are context only.
  Hubbard's "Project Milo" is carried in `data/extracted/youngstown/data-centers.md`, next to the
  city it borders.
- **Two projects, not one.** The Bristolville 25 Developer data center (§1) and the SoftBank /
  Crescent Dune work at the former GM/Foxconn plant, 2300 Hallock Young Road (§2; "Stargate" in the
  trackers), are different sites and different developers. Do not merge their figures.

## 1 — Bristolville 25 Developer, L.L.C. / BHGH Properties parcel

- **Developer and parcel:** Bristolville 25 Developer, L.L.C. agreed in February 2025 to buy from
  BHGH Properties, L.L.C. a Lordstown parcel "zoned for industrial use", on which it seeks to build
  a data center `[verified]`. Source: *State ex rel. Bristolville 25 Developer, L.L.C. v.
  Lordstown*, Slip Opinion No. 2026-Ohio-4073, ¶ 3.
- **Size and cost:** four three-story buildings on about **133 acres**, about **$3.6 billion**
  `[reference]` (Business Journal Daily; WKBN). Neither figure appears in the opinion. The parcel
  number and deed are `[open]`.
- **MW, water draw, operator/tenant:** `[open]`.

### 1.1 — The Village's instruments

All `[verified]`. The chronology is the opinion's (2026-Ohio-4073, ¶¶ 11–17, 35,
`court/2026-Ohio-4073.pdf`); each ordinance is also read from its own signed copy in
`data/documents/lordstown/village/`; where the two differ, the entry below says so.

- **2025-10-20:** Bristolville hand-delivered step-one site-plan materials. The next day the
  planning-and-zoning administrator replied that the office "would not be able to proceed" until
  Council decided on a recommended data-center ban, then at second reading.
- **2025-11-03:** Council passed **Ord. No. 57-2025** as an emergency measure, prohibiting any data
  center within the Village (§2), with a fine of up to $1,000 a day (§3b). First reading was
  2025-10-06 and second 2025-10-20. §8 exempts any facility "already existing, or under
  construction" on the effective date, which the opinion puts at 2025-12-03 under R.C. 731.29 (¶ 13)
  (`village/57-2025.pdf`).
- **Before 2025-12-03:** Council **repealed** 57-2025 before it took effect (¶ 16). The repealing
  instrument is not among the Village's posted files `[open]`.
- **2026-01-05:** Council passed **Ord. No. 1-2026** as an emergency measure: a temporary moratorium,
  not to exceed 180 days, on issuing new permits and on receiving and processing permit applications
  for data centers (`village/1-2026.pdf`, passage line; the opinion's ¶ 35 gives the same date).
  §3 suspends and tolls every site-plan and permit time period while it is in effect. The opinion
  puts its expiry at 2026-07-04 (¶ 16), which is 180 days from passage. ⚠️ This register previously
  dated 1-2026 "before 2025-12-03", which ran the repeal and the moratorium together. The repeal
  came first; the moratorium is dated 2026-01-05.
- **2026-06-15:** Council passed **Ord. No. 29-2026** as an emergency measure, extending the
  moratorium (`village/29-2026-1.pdf`, passage line). Its new term is "not to exceed
  one-hundred-and-eighty (180) days from the passage of this Ordinance" (recital) or "from the
  effective date of this Ordinance" (§7). Both run from 29-2026 itself, **not** from 1-2026's
  2026-07-04 expiry. It recites a moratorium committee and a zoning consultant.
- `[inference]` **When the extension ends.** Counted from passage, as the opinion counted 1-2026,
  it ends **2026-12-12**. Counted from a 30-day effective date, as the opinion dated 57-2025, it
  ends **2027-01-11**. The relators' motion described 29-2026 as extending the moratorium "through
  2026" (¶ 24, the relators' characterization, not a finding). ⚠️ The date this register carried
  until now, 2026-12-31, was computed from the wrong base. Which date governs, and whether Council
  extended the moratorium again, is `[open]`: no ordinance after 29-2026 among the posted 30-2026 to
  58-2026 touches it (`council/filename-map.yaml`, searched 2026-12-19), and Council minutes after
  2026-10-05 are not posted.
- **2026 (day and month illegible):** Council passed **Ord. No. 16-2026**, a consulting agreement
  with Brian M. Frantz, AICP, of up to $7,625 plus $260 in reimbursables (`village/16-2026.pdf`).
  His proposal, dated 2026-04-12 and titled "Zoning Code Amendment — Data Center Project", plans a
  new conditional-use chapter with data-center regulations. The opinion took judicial notice of it
  (¶¶ 24, 26). Whether a code amendment has been adopted is `[open]`.
- **Context:** Council also placed moratoria on small modular reactors (**Ord. 37-2026**) and
  battery energy storage systems (**Ord. 38-2026**). Both were listed with the data-center
  extension on the 2026-06-15 agenda (`council/Council-Agenda-6-15-2026.pdf`) and adopted 6–0 on
  2026-07-06 (Council minutes of that date; the minutes and both ordinances are hashed in
  `council/filename-map.yaml`).

### 1.2 — The mandamus case (decided 2026-10-20)

- `[verified]` *State ex rel. Bristolville 25 Developer, L.L.C. v. Lordstown*, No. 2025-1497,
  submitted 2026-08-04, **decided 2026-10-20**, 2026-Ohio-4073. It is a per curiam opinion joined
  by all seven justices. **Writ denied.**
- `[verified]` The holding (¶ 48): "Under the moratorium, the village is under no legal duty to
  proceed with a site-plan review of Bristolville's project under Lordstown Cod.Ord. 1115.04 and
  relators have not shown a clear legal right to have Bristolville's site plan reviewed under the
  premoratorium zoning ordinance." The Court did not reach the Village's adequate-remedy argument.
- `[verified]` On vested rights (¶ 46), the Court distinguished *Gibson v. Oberlin* and *Fairmount
  Ctr. Co. v. Arnold*: those owners had met the legislative requirements for a permit, and
  Bristolville had not. That is the reason the claimed vested right fails. It is not a separate
  holding about "prerequisites", which is how some press framed the decision.
- **Consequence:** while the moratorium stands, the site plan does not move. Whether it still
  stands is the `[open]` question in §1.1. The developer's route after it lapses is `[open]`.

### 1.3 — Water / hydrology hook

- **Max withdrawal, consumption, water source, wastewater, stormwater:** all `[open]`. No figure is
  disclosed in any source found.

### 1.4 — Hydrology screen

- `[open]`. No water draw is disclosed, so no screen is run.

## 2 — SoftBank / Crescent Dune at the former GM / Foxconn plant, 2300 Hallock Young Road

- **Trackers:** "Stargate" activity at the plant is described as mainly server manufacturing, with a
  data center as "a small part" `[reference]` (epoch.ai tracker). Trackers list about **300 MW** and
  **2027** `[reference]`. The satellite tracker (2026-07-15) saw no visible exterior construction
  `[reference]`. None of these figures appears in a Village record.
- **Ownership, as stated in Council:** the mayor asked and SoftBank Group's representative agreed
  that Crescent Dune owns the property and SoftBank owns Crescent Dune. SoftBank acquired the site
  "for Foxconn" `[verified]` as statements recorded in the minutes
  (`council/September-21-2026-1.pdf`, Council of 2026-09-21). The deed is `[open]`.
- **The "POC," as presented in Council on 2026-09-21** `[verified]` as statements recorded in the
  minutes. These are the company's own representations, not permit terms. A representative of
  SoftBank portfolio company SkyVault described:
  - a proof-of-concept of factory-built containerized data centers for "the R&D division of a large
    semi-conductor company", which he called "a data center type facility" but not a commercial
    internet data center;
  - a zoning permit for a modular data center received "back in September of last year" (2025),
    with the remaining permits from Trumbull County, and delivery planned before the end of 2026;
  - "a 42-megawatt facility" within "the original power footprint" that uses the site's power;
  - closed-loop cooling using about **5,000 gal/day**, mainly domestic and humidity control, on the
    existing water line;
  - he denied any initiative to put a data center inside the factory.

  At a 2026-07-07 Board of Public Affairs meeting, the Village solicitor referred separately to "what
  was approved in September of last year at site plan review" (`bpa/July-7-2026-Minutes.pdf`). The
  September 2025 zoning permit and site-plan approval themselves are `[open]`.
- **Village instrument: Ord. No. 57-2026** (passed 2026-10-05 as an emergency measure, on BPA
  Resolution 2026-25 of 2026-09-30) `[verified]` (`village/57-2026.pdf`). It authorizes a *Master
  Agreement for Funding of Legal, Engineering and Construction Costs* with Crescent Dune LLC for the
  Hallock-Young Connector Waterline Project. Agreement §k says it is not an approval of "any data
  center use" at 2300 Hallock Young Road, written "to address concerns and rumors" about one. Crescent
  Dune acknowledges that the property and its tenants are subject to Ords. 1-2026 and 29-2026 "as
  those moratoriums may be extended from time to time". The BPA built that clause in after a building
  represented at Planning Commission as needing only fire suppression and domestic water raised a
  concern about increased use (`bpa/May-19-2026-Minutes.pdf`, the solicitor's report).

### 2.1 — Water / hydrology hook

- **Supplier and cap:** `[verified]` from the agreement attached to Ord. 57-2026 as Exhibit A
  (`village/57-2026.pdf`, PDF p. 8, §3(b), read by eye). Once the Hallock-Young Connector Waterline
  is complete, Crescent Dune may use water "exclusively from the Village and in an amount not to
  exceed **142,080 gallons per day**". If the Village cannot or will not supply more than that, the
  excess may come "from other sources", but Crescent Dune must "at all times" remain the Village's
  customer and buy that water through the Village. This settles the hauled-water question the
  solicitor raised on 2026-09-21 (`council/September-21-2026-1.pdf`). The posted copy is the form
  Council authorized. The executed copy is `[open]`.
- **Demand, as stated:** about **5,000 gal/day** for the POC "in perpetuity" (SkyVault). The Village
  engineer put the site's earlier request at **142,080 gal/day**, "most all" domestic, later raised
  to **200,000** in correspondence `[verified]` as statements in the minutes. The 142,080 figure is
  the one the agreement adopted as its cap. Metered use is `[open]`.
- `[inference]` In flow terms: 5,000 gal/day ≈ 0.008 cfs; 142,080 gal/day ≈ 0.142 MGD ≈ 0.22 cfs;
  200,000 gal/day = 0.2 MGD ≈ 0.31 cfs (÷ 7.48052 gal/ft³ ÷ 86,400 s/day). The Village's raw-water
  source and the receiving reach for wastewater are `[open]`, so these are not yet screened against
  any gage.
- **Neighbour demand:** the Village engineer said Ultium has "just stated" it will need more water
  `[verified]` as a statement in the minutes. No figure was given.

## 3 — Elsewhere in Trumbull County (context, not entries)

- **Howland Twp** passed a data-center moratorium in June 2026 `[reference]` (Tribune Chronicle).
- **Hubbard** (Project Milo, moratorium, 2026-11-03 ban initiative) is in the Youngstown register.
- The Youngstown/Warren Regional Chamber is coordinating data-center discussions for Lordstown,
  McDonald and Youngstown `[reference]` (Business Journal Daily; WFMJ).

## Instruments to pull (priority order)

1. **Any ordinance after 29-2026 on data centers**, and Council minutes after 2026-10-05, to settle
   whether the moratorium ended on 2026-12-12 / 2027-01-11 or was extended or replaced by a
   conditional-use code (16-2026's consultant). Not posted as of 2026-12-19, so this needs a records
   request to the clerk.
2. **The 2026-Ohio-4073 merit record**: the relators' exhibits and the Village's evidence, which
   carry the site plan and its stated scale.
3. **Trumbull County Auditor/Recorder:** the BHGH Properties parcel and any transfer to
   Bristolville 25 Developer. This would verify the 133 acres.
4. **Ohio SOS:** Bristolville 25 Developer, L.L.C. (formation, agent).
5. **Ohio EPA:** any air PTI for emergency generators at either Lordstown site.
6. **The plant POC's September 2025 zoning permit and site-plan approval**, and the executed
   Crescent Dune master funding agreement, to confirm the authorized form's 142,080 gal/day
   cap survived signing.
7. **Trumbull County Recorder:** the deed into Crescent Dune LLC for 2300 Hallock Young Road.

## Sources

- <https://www.supremecourt.ohio.gov/rod/docs/pdf/0/2026/2026-Ohio-4073.pdf>: the slip opinion,
  read 2026-11-02, shelved 2026-12-19 as `court/2026-Ohio-4073.pdf` `[verified]`
- Village ordinances 57-2025, 1-2026, 29-2026, 16-2026 and 57-2026, and the 2026-06-15 hearing
  agenda: the signed copies posted at `https://www.lordstown.com/wp-content/uploads/`, shelved and
  read 2026-12-19 under `village/` `[verified]`
- Council minutes and agenda (2026-09-21, 2026-06-15) and Board of Public Affairs minutes
  (2026-05-19, 2026-07-07) from <https://www.lordstown.com/agendas/>, shelved under `council/` and
  `bpa/`. All 62 posted 2025–2026 items were searched; the rest are hashed in
  `council/filename-map.yaml` `[verified]`
- <https://www.wkbn.com/news/local-news/lordstown-news/supco-lordstown-can-reject-data-center-proposed-before-moratorium/amp/>
  `[reference]`
- <https://businessjournaldaily.com/developers-petition-ohio-supreme-court-in-lordstown-data-center-project/>
  `[reference]`
- <https://businessjournaldaily.com/chamber-seeks-to-facilitate-discussions-on-lordstown-data-center/>
  `[reference]`
- <https://epoch.ai/data/ai-data-centers/directory/openai-stargate-lordstown> `[reference]`
- <https://www.tribtoday.com/news/local-news/2026/06/howland-oks-data-center-moratorium/>
  `[reference]`

## Trumbull Energy Center and local land holdings

[verified] [Ohio EPA 3IN00398*BD](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/3IN00398.pdf#page=1)
(OH0148474, April 10, 2026), PDF page 1, authorizes Clean Energy Future -
Trumbull LLC to discharge from Trumbull Energy Center, 7733 Tod Avenue SW,
to Mud Creek at river mile 7.0. The fact sheet on PDF page 28 describes
combined-cycle generation with combustion and steam turbines. The projected
start date leaves commercial operation [open]. The authorization establishes
neither a data center nor a customer for the power.

[verified] [Village Council minutes, December 15, 2025, pp. 10–11](https://www.lordstown.com/wp-content/uploads/December-15-2025-1.pdf#page=10)
name Clean Energy Future-Trumbull LLC and parcels 45-141130 and 45-025651
in the rezoning discussion concerning 14.8146 acres. The
[Trumbull County tax layer](https://webgis.co.trumbull.oh.us/gisserver/rest/services/Maps/TaxParcels/MapServer/0)
abbreviates the owner to CLEAN ENERGY FUTURE LLC on both. The map shows
these parent holdings on Henn Parkway and State Route 45. [open] The precise
subdivision, the plant footprint and a numbered Tod Avenue parcel match.

Permit SHA-256 `dfc1635ef011c62a9f7acf8990f7683bb4662284583be07c6918b2cfc1602f7b`.
