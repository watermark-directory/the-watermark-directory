# Hamilton County toxic release inventory

The Cincinnati [inventory](inventory.yaml) covers 291 Hamilton County facilities
(FIPS 39061) in [EPA's Risk-Screening Environmental Indicators public data](https://www.epa.gov/rsei/ways-get-rsei-results),
version 2.3.12. EPA modeled scores for 240 of them. A missing score does not imply
zero releases.

Pounds reflect reported releases. The score is a comparative screening measure.
It cannot establish exposure at CIN2 or a discharge to Mill Creek. The county
includes facilities in multiple watersheds.

Regenerate with `uv run watermark --site cincinnati rsei`.
