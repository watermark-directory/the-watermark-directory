# Violet Township · Fairfield (violet-township) — subdivision meeting-records registry

## Source and gaps

Onboarding creates an empty registry from the site profile. It contains no roster or publication findings. An empty registry says nothing about which bodies publish minutes and does not make the record domain live.

## Reproduce the empty registry

Run from the repository root with a fresh data directory. Onboarding preserves existing registries and READMEs.

```sh
out="$(mktemp -d)"
WATERMARK_DATA_DIR="$out" uv run watermark onboard violet-township --offline
ls "$out/reference/subdivisions/violet-township"
```

A populated registry needs a committed roster, publication evidence and a reproducible build from those sources. `watermark --site violet-township subdivisions discover` is read-only.
