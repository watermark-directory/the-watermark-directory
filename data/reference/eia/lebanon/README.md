# Lebanon · Warren electricity and consumer energy

The [2024 EIA-861 archive](https://www.eia.gov/electricity/data/eia861/zip/f8612024.zip)
lists City of Lebanon, Ohio as municipal utility 10830 in `Utility_Data_2024.xlsx`.
Its observed bundled-sales row in `Sales_Ult_Cust_2024.xlsx` gives BA code PJM.
`Balancing_Authority_2024.xlsx` identifies PJM Interconnection for Ohio.

The grid profile pairs municipal retail sales with EIA-930 regional demand.
The consumer series cover Ohio. Service to CIN5 or CIN7 and any campus share of
electric demand remain open under [#2596](https://github.com/watermark-directory/the-watermark-directory/issues/2596).

## Regenerate

```sh
uv run watermark --site lebanon eia --write
uv run watermark --site lebanon grid --write
```
