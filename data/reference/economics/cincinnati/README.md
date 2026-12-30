# Hamilton County economic baseline

[The Cincinnati baseline](baseline.yaml) uses Hamilton County, Ohio (FIPS 39061).
The [BLS Quarterly Census of Employment and Wages](https://www.bls.gov/cew/)
covers 2014–2024. The 2024 annual average counts 515,652 covered jobs across the
county. A job count measures employment at workplaces and can include commuters.

The [Census ACS five-year estimates](https://api.census.gov/data/2023/acs/acs5.html)
supply population (B01003_001E) and median household income (B19013_001E).
The latest population and income estimates use the five years ending in 2023.
These county series give no estimate of jobs or income attributable to CIN2.

Regenerate with `uv run watermark --site cincinnati economics`.
