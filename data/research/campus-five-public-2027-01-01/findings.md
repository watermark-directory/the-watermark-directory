# Coshocton power and four cooling models

January 1, 2027 · Public sources only. No requests sent.

[The initial audit](../primary-campus-audit-2027-01-01/findings.md) counted 15 cooling
models with project-specific primary support. **New Albany brings that count to 16 of 19**
for planned designs. Four of those have regulatory or engineering documentation.
The other twelve rely on project statements or proceedings. All five site profiles
retain their previous numerical estimates and cooling categories.

## Coshocton has two plausible power interpretations

The [Port Authority director’s statement reported by the Athens County Independent](https://athensindependent.com/data-centers-across-appalachian-ohio/)
describes 340 MW at buildout. [Frontier’s electrical options](https://frontier-companies.com/property/cip-parcel-a/?es_category%5B0%5D=225)
include 340 MW through an existing private substation, plus a separate new-service
option. The listing identifies neither the contracted customer nor the IT share.
[Ohio EPA’s construction coverage](../../extracted/coshocton/data-centers.md)
matches the CMH-02 address. Its disturbance acreage cannot establish floor area.

| Meaning of the reported 340 MW | Implied IT power | Treatment |
| --- | ---: | --- |
| Whole facility | 226.7–295.7 MW | 256.6 MW at assumed PUE 1.325 |
| Already IT | 340 MW | Upper scenario retained in the profile |

Neither interpretation has a customer-specific primary power record. Count 18 of
19 estimates with primary inputs as before. Only Piketon explicitly states IT capacity.

## Cooling evidence by project

### [New Albany](../../extracted/new-albany/data-centers.md)

[QTS assigns Freedom to the New Albany development](https://q.com/resources/qts-expands-development-into-ohio/).
Its [standard design description](https://q.com/why-qts/innovation-in-action/)
identifies a closed loop and its [2022 report p. 34](https://q.com/wp-content/uploads/2024/07/25-0252_SUS_2022Sustainability-Report_v10.pdf#page=34)
describes outside-air heat rejection using pumped refrigerant. Apply this to the
planned NAL1 pair with reference confidence. The announcement covers 93 acres.
Keep its 222 MW separate from the NAL1-only generator estimate. Equipment
submittals or operating records would establish what was installed.

### [Sandusky](../../extracted/sandusky/data-centers.md)

The [Perkins Township public forum, p. 4](https://perkinstownship.com/wp-content/uploads/2026/05/March-24-2026-Regular-Session-Minutes.pdf#page=4)
confirms a project-specific statement about recirculation and trucked water.
[Aligned’s case study](https://aligneddc.com/case-studies/brownfield-redevelopment-perkins-township-ohio/)
compares the project with the former industrial use. Neither provides measured
makeup or identifies the outdoor equipment. Air-cooled chillers remain attributed
through Spectrum News. The December construction list shows 124 disturbed
acres under `2GC07739*FG`. The earlier `*AG` notice described 44.75. Keep the
versions separate and avoid extrapolating the first phase across four halls.

### [Canton](../../extracted/canton/data-centers.md)

[The developer FAQ](https://www.mdgcanton.com/) gives a campus estimate of
0.40 MGD. It does not call this a peak or separate cooling from other uses.
[The modeled annual average](../../reference/oepa/cooling-reconciliation.yaml)
is 0.96 MGD for cooling makeup alone. That is **2.4 times** the campus projection.
A common phase, averaging period and supply boundary would make the two
inconsistent. Leave the measured and contractual fields empty. Resolving this
requires the assist schedule and design water balance. Outside air is supported.
Evaporative assistance is still attributed to press reporting.

Holding water use effectiveness and concentration cycles fixed, even the low IT
case exceeds the FAQ figure over the modeled five-month window. If 0.40 MGD
were an annual average and entirely available for cooling, the central case
could support about **63 equivalent full-assist days** per year. Any domestic
share reduces that allowance. If the figure is a peak, compare it with the
full-assist rate instead. These are sensitivity tests of the model assumptions.

| Assumed IT MW | Five-month model, annual average MGD | Full-assist MGD | Equivalent days at a 0.40 MGD annual budget |
| ---: | ---: | ---: | ---: |
| 74.7 | 0.44 | 1.07 | 137 |
| 161.8 | 0.96 | 2.31 | 63 |
| 248.9 | 1.48 | 3.55 | 41 |

### [Findlay](../../extracted/findlay/data-centers.md)

[MARA’s recap](https://www.mara.com/posts/mara-insights-2024-series-recap)
places Findlay in the Ohio expansion. The immersion percentage covers company
operations. The Ohio testimony supports low freshwater demand for mining,
but the external cooling circuit at Findlay remains unknown. The Ohio EPA
construction entry under One Energy at Township Road 215 names a wind campus.
Keep the dry mining scenario separate from any later AI facility.

## Reproduce the two comparisons

From the repository root run this with `uv run python`. Both calculations are
conditional. The 340 MW and 0.40 MGD inputs come from the public statements above.

```python
from pathlib import Path
import yaml
from watermark.facility.screening import design_screen

root = Path("data/reference")
bands = yaml.safe_load((root / "compute/rack-density.yaml").read_text())
pue = bands["pue_band_by_cooling_model"]["closed_loop_dry"]
gross = design_screen(340, *pue)
print("CMH-02 if gross, MW IT", gross.low, gross.central, gross.high)
reconciliation = yaml.safe_load((root / "oepa/cooling-reconciliation.yaml").read_text())
[canton] = [row for row in reconciliation["candidates"] if row["site"] == "canton"]
intake = canton["account"]["predicted_makeup"]
assert intake["unit"] == "MGD"
print("Canton modeled makeup / campus projection", intake["value"] / 0.4)

from watermark.config import Settings
from watermark.hydrology import cooling_models
from watermark.sites import SITES

campus = next(f for f in SITES["canton"].facilities if f.key == "midwest-digital-gateway")
model = cooling_models.get(campus.cooling_model)
for mw in (campus.it_load_low_mw, campus.it_load_mw, campus.it_load_high_mw):
    params = cooling_models.CoolingParams(it_load_mw=mw)
    basis = model.derive(campus, params, Settings(site="canton"))
    wet = mw * 24000 * basis.wue.value / 3785411.784 / basis.consumptive_fraction.value
    print(mw, basis.makeup_demand.value, round(wet, 2), round(365 * 0.4 / wet))
```
