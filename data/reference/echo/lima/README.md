---
scope: site:lima
---

# Lima WWTP discharge monitoring rows

The December 29, 2026 snapshot of EPA ECHO eff_rest_services.get_effluent_chart
contains 58,778 rows spanning 217 month ends from October 2008 through October
2026. The request bounds include months with no rows. Regenerate with

```sh
uv run watermark dmr-rows OH0026069 --start 2007-01-01 --end 2026-11-30 --out data/reference/echo/lima/OH0026069.csv
```

Add `--offline` to replay cached requests. Refreshing can change row order or
values. Check the digest and update line references in
`data/extracted/oepa/lima/2PE00000.reconciliation.yaml` together.

Read identifiers as strings. Keep outfall, monitoring location, parameter,
statistic and limit type together. Multiple rows may describe the same event.
Blank values, NODI codes and measured zeros differ. The violations field is a
JSON list per row. Count distinct events only after checking the source reports.
The reported unit may be blank. Preserve both reported and standardized values,
check units against the permit, and avoid standardized overflow volumes for
74063 because of the conversion issue tracked in #1860. This export covers
the chart service and does not replace signed monthly forms.
