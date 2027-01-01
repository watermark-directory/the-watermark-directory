# Findlay mining cooling · January 1, 2027

**Keep dry air as a reference scenario.** MARA’s Ohio statement about avoiding
freshwater cooling covers the mine described in June. It leaves the external
heat exchanger unidentified. It also predates a possible doubling of capacity.
The [facility record](../../extracted/findlay/data-centers.md) retains 150 MW
as the full-build gross scenario. No records requests were sent.

## Which installation was the witness describing?

The [reviewed hearing index](../../extracted/legal/select-committee-2026/hearings-audio/bosc-committee-hearing-2026-06-04-pm2.index.yaml)
and [approximate transcript](../../extracted/legal/select-committee-2026/hearings-audio/bosc-committee-hearing-2026-06-04-pm2.transcript.md)
allow the claims to be compared within the same witness’s testimony on June 4.

- **01:09–01:38** brings three Ohio counties into scope and describes air
  and immersion systems across the Ohio mines without freshwater cooling.
- **03:09 and 16:09–16:28** give the three locations and distinguish the
  30 MW operation from two roughly 100 MW operations. The transcript’s
  spelling “Finley” is approximate. [MARA’s announcement](https://ir.mara.com/news-events/press-releases/detail/1375/mara-adds-372-megawatts-of-capacity-in-ohio-with-152-megawatts-operational-and-220-megawatts-in-development)
  pairs Findlay with 30 MW and names both other sites, Hannibal and Hopedale.
  This supports including Findlay in the Ohio statement.
- **03:24 and 12:42–13:09** concern Hannibal, testing and the Long Ridge
  example. Neither a visitor’s observation there nor a comparison to pool
  volumes establishes the Findlay equipment or any daily flow.

[MARA’s environmental response](https://financialfilings.com/filings/mara-holdings-inc/environmental-social-information/2026/76080955/)
names the same three sites in §7.1.1.3. Section 3.6.1 covers server cooling.
Even a water-free server loop can transfer heat to a separate outdoor system.
The Ohio freshwater claim alone cannot rule out nonpotable makeup or establish
a measured zero for the entire facility.

## How much capacity does that evidence cover?

[MARA’s third-quarter 2026 filing](https://ir.mara.com/sec-filings/all-sec-filings/content/0001507605-26-000028/mara-20260930.htm)
reports that Central Ohio operational mining capacity doubled from 30 to 60 MW.
The starting capacity matches June, and the [2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000007/mara-20251231.htm)
shows a 150 MW regional total matching [Findlay’s gross capacity](https://www.mara.com/locations).
The city match remains an inference. Neither the added capacity nor its
cooling equipment is identified by city in the quarterly filing.

| Alternative at full utilization | Gross MW | IT range in MW | Central IT MW | All other loads at midpoint in MW |
| --- | ---: | ---: | ---: | ---: |
| June mine | 30 | 20–26.1 | 22.6 | 7.4 |
| Q3 if Central Ohio is Findlay | 60 | 40–52.2 | 45.3 | 14.7 |
| Full mining buildout | 150 | 100–130.4 | 113.2 | 36.8 |

These cases overlap. Divide gross MW by assumed PUE 1.15–1.50 (midpoint
1.325). Non-IT loads include electrical losses as well as cooling. The dry
model returns 0 MGD of operating cooling makeup and consumption in every row
by construction. It excludes domestic and construction use. No row estimates
actual utilization or the water needs of a potential AI conversion.

## Reproduce the sensitivity calculation

Run with `uv run python` from the repository root.

```python
from watermark.facility.screening import design_screen
from watermark.hydrology import cooling_models
from watermark.config import Settings
from watermark.sites import SITES

facility = SITES["findlay"].facility
model = cooling_models.get(facility.cooling_model)
for gross in (30, 60, 150):
    it = design_screen(gross, 1.15, 1.50)
    params = cooling_models.CoolingParams(it_load_mw=it.central)
    basis = model.derive(facility, params, Settings(site="findlay"))
    print(gross, it.low, it.central, it.high, round(gross - it.central, 1),
          basis.makeup_demand.value, basis.consumptive_high.value)
```

## Remaining evidence

A dated Findlay equipment schedule identifying the outdoor heat rejection
system or a site water balance separating cooling from domestic supply would
resolve the mechanism or bound makeup. Check the expansion separately.
The operator’s location card, the quarterly filing and the
[previous permit review](../campus-four-records-2027-01-01/findings.md)
supply neither. The location card describes AI/HPC as under consideration.
