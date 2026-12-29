import { hasAxes, type Study } from "@watermark/core/airPlacement";
import PlacementStudy from "./PlacementStudy";
import { loadWindowBuffer } from "./loadWindowBuffer";
import OutageDrivers, { windText } from "./OutageDrivers";
import { airBoundary } from "./airBoundary";
import DeckGL from "@deck.gl/react";
import { ScatterplotLayer } from "@deck.gl/layers";
import type { Layer } from "@deck.gl/core";
import { useEffect, useMemo, useState } from "react";
import { Map as MapView } from "react-map-gl/maplibre";
import { airSpecies, compareLayouts, geographic, type Point } from "@watermark/core/airLayouts";
import {
  coverage,
  expandSeries,
  homeStats,
  hourInput,
  hourLabel,
  alignedWindows,
  windowChange,
  metricLabels,
  metricValue,
  startGroups,
  type WindowMetric,
  type HomeStats,
} from "@watermark/core/airWindows";
import type { DispersionField, WindowIndex } from "@watermark/core/feeds";
import { rasterTileLayer } from "./rasterTile";
import "./OutageFrequency.css";

const num = (n: number) => n.toLocaleString("en-US");
const concentration = (x: number) =>
  Number.isFinite(x) ? x.toLocaleString("en-US", { maximumFractionDigits: x < 1 ? 5 : 2 }) : "—";
const pct = (n: number, total: number) => (total ? `${((100 * n) / total).toFixed(2)}%` : "—");
const months = Array.from({ length: 12 }, (_, i) =>
  new Date(Date.UTC(2000, i, 1)).toLocaleString("en-US", { month: "long", timeZone: "UTC" }),
);
const imagery =
  "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}";
const ramp: [number, number, number][] = [
  [57, 91, 133],
  [40, 149, 152],
  [254, 214, 101],
  [241, 124, 52],
  [170, 36, 61],
];
const tint = (value: number, max: number): [number, number, number] => {
  if (!Number.isFinite(value)) return [170, 170, 170];
  const v = Math.min(4, (4 * value) / (max || 1));
  const i = Math.min(3, Math.floor(v));
  const channel = (c: number) => Math.round(ramp[i][c] + (ramp[i + 1][c] - ramp[i][c]) * (v - i));
  return [channel(0), channel(1), channel(2)];
};
type Row = {
  id: number;
  point: Point;
  kind: string;
  year: number;
  index: number;
  stats: HomeStats;
  baseline?: HomeStats;
  before: number;
  after: number;
  value: number;
};
type Props = {
  fields: DispersionField[];
  src: string;
  initialLayout: number;
  initialPollutant: number;
  initialHome: number | null;
};

const signed = (value: number, unit: string) =>
  Number.isFinite(value)
    ? `${value > 0 ? "+" : value < 0 ? "−" : ""}${concentration(Math.abs(value))} ${unit}`
    : "—";
function deltaColor(v: number, max: number): [number, number, number] {
  const t = Math.sqrt(Math.min(1, Math.abs(v) / max));
  const base = v < 0 ? [16, 92, 161] : [189, 62, 9];
  const mix = (i: number) => Math.round(246 + (base[i] - 246) * t);
  return [mix(0), mix(1), mix(2)];
}

function useSeries(src: string, idx: WindowIndex | undefined, retry: number) {
  const [loaded, setLoaded] = useState<{ index: WindowIndex; values: Uint32Array; delays: Uint8Array }>();
  const [error, setError] = useState(false);
  useEffect(() => {
    const control = new AbortController();
    setLoaded(undefined);
    setError(false);
    if (idx)
      loadWindowBuffer(src, idx, control.signal)
        .then((bytes) => expandSeries(bytes, idx))
        .then((values) => {
          if (!control.signal.aborted) setLoaded({ index: idx, ...values });
        })
        .catch(() => {
          if (!control.signal.aborted) setError(true);
        });
    return () => control.abort();
  }, [src, idx, retry]);
  return {
    delays: loaded?.index === idx ? loaded?.delays : undefined,
    values: loaded?.index === idx ? loaded?.values : undefined,
    error,
  };
}

function exportCsv(
  rows: Row[],
  idx: WindowIndex,
  field: DispersionField,
  halls: number,
  month: number,
  threshold: number,
  full: number,
  total: number,
  metric: WindowMetric,
  start: number,
  observed: Uint8Array,
) {
  const output = [
    [
      "building_id",
      "longitude",
      "latitude",
      "imagery_year",
      "species",
      "halls_0_is_uniform",
      "weather_year",
      "start_month_0_is_all",
      "threshold_ug_m3",
      "complete_windows",
      "complete_hits",
      "starts",
      "minimum_hits",
      "maximum_hits",
      "median_ug_m3",
      "p95_ug_m3",
      "max_ug_m3",
      "earliest_max_start_lst",
      "selected_start_lst",
      "usable_hours",
      "available_peak_ug_m3",
      ...(rows[0]?.baseline
        ? [
            "grid_hits",
            "change_pp",
            "grid_median_ug_m3",
            "median_change_ug_m3",
            "grid_p95_ug_m3",
            "p95_change_ug_m3",
            "grid_max_ug_m3",
            "max_change_ug_m3",
            "grid_selected_peak_ug_m3",
            "selected_change_ug_m3",
          ]
        : []),
    ].join(","),
  ];
  for (const h of rows) {
    const s = h.stats;
    output.push(
      [
        h.id,
        ...h.point,
        h.year,
        airSpecies(field.pollutant),
        halls,
        idx.year,
        month,
        threshold,
        full,
        s.hits,
        total,
        s.confirmed,
        s.possible,
        ...[s.median, s.p95, s.maximum].map((v) => (Number.isFinite(v) ? v / idx.scale : "")),
        s.firstMax < 0 ? "" : hourInput(idx.year, s.firstMax),
        ...(metric === "start"
          ? [hourInput(idx.year, start), observed[start], Number.isFinite(h.after) ? h.after : ""]
          : ["", "", ""]),
        ...(h.baseline
          ? [
              h.baseline.hits,
              (100 * (s.hits - h.baseline.hits)) / full,
              ...(["median", "p95", "maximum"] as const).flatMap((k) => {
                const base = h.baseline?.[k] ?? Number.NaN;
                return [base / idx.scale, (s[k] - base) / idx.scale];
              }),
              metric === "start" && Number.isFinite(h.before) ? h.before : "",
              metric === "start" && Number.isFinite(h.value) ? h.value : "",
            ]
          : []),
      ].join(","),
    );
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([output.join("\n")], { type: "text/csv;charset=utf-8" }));
  a.download = `${field.site}-windows-${field.pollutant}-${halls}-${idx.year}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export default function OutageFrequency({
  fields,
  src,
  initialLayout,
  initialPollutant,
  initialHome,
}: Props) {
  const params = new URLSearchParams(location.search);
  const [pol, setPol] = useState(initialPollutant);
  const [layout, setLayout] = useState(initialLayout);
  const [peakMode, setPeakMode] = useState(params.get("drivers") === "peaks");
  const [metric, setMetric] = useState<WindowMetric>(() =>
    peakMode
      ? "maximum"
      : ((Object.keys(metricLabels) as WindowMetric[]).find((m) => m === params.get("metric")) ??
        "frequency"),
  );
  const [threshold, setThreshold] = useState(() =>
    Number.isFinite(Number(params.get("threshold"))) && Number(params.get("threshold")) > 0
      ? Number(params.get("threshold"))
      : 100,
  );
  const [month, setMonth] = useState(() =>
    Math.min(12, Math.max(0, Math.floor(Number(params.get("month")) || 0))),
  );
  const [start, setStart] = useState(Math.max(0, Math.floor(Number(params.get("start")) || 0)));
  const [selected, setSelected] = useState(initialHome);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [aerial, setAerial] = useState(false);
  const [hover, setHover] = useState<number | null>(null);
  const [back, setBack] = useState("");
  const comparison = params.get("compare");
  const [study, setStudy] = useState<Study | null>(
    comparison === "placement" || comparison === "spacing" || comparison === "axes" ? comparison : null,
  );
  const [drivers, setDrivers] = useState(params.get("drivers") === "1");
  const [difference, setDifference] = useState(params.get("compare") === "grid");
  const [direction, setDirection] = useState(
    ["up", "down", "same"].includes(params.get("direction") ?? "") ? String(params.get("direction")) : "all",
  );
  const [retry, setRetry] = useState(0);
  const field = fields[pol];
  const experiment = study && (study !== "axes" || hasAxes(field.placement)) ? field.placement : null;
  const inventory = field.residential;
  const current = field.windows?.filter(
    (r) => r.run.state === "current" && r.index.receptors === inventory?.points.length,
  );
  const entry = current?.find((w) => w.halls === (experiment?.halls ?? layout)) ?? current?.at(-1);
  const idx = entry?.index;
  const halls = entry?.halls ?? 0;
  const layouts = useMemo(() => compareLayouts(field, "1"), [field]);
  const reference = current?.find((w) => w.halls === 0)?.index;
  const comparing = !!experiment || (difference && halls > 0);
  const primary = useSeries(src, experiment ? undefined : idx, retry);
  const grid = useSeries(src, comparing && !experiment ? reference : undefined, retry);
  const invalid = comparing && (!idx || !reference || !alignedWindows(idx, reference));
  const error = primary.error || grid.error;
  const values = comparing && (!grid.values || invalid) ? undefined : primary.values;
  const baseline = grid.values;
  const center = field.geo_ref;
  const initialPoint = inventory?.points.find((p) => p[0] === initialHome);
  const overviewZoom = Math.min(
    12.2,
    Math.log2(Math.min(0.55 * window.innerHeight, window.innerWidth - 64, 600) / 0.09),
  );
  const [view, setView] = useState(() => ({
    longitude: initialPoint?.[1] ?? center.source_lon,
    latitude: initialPoint?.[2] ?? center.source_lat,
    zoom: initialPoint ? 15 : overviewZoom,
    pitch: 0,
    bearing: 0,
  }));
  const observed = useMemo(() => (idx ? coverage(idx) : new Uint8Array()), [idx]);
  const showDrivers = !experiment && drivers && comparing && !!field.wind?.length;
  const showPeaks =
    !!experiment && study === "axes" && metric === "maximum" && peakMode && !!field.wind?.length;
  const specific = !showDrivers && metric === "start";
  const offset = Math.min(start, observed.length - 1);
  const periodMonth = specific ? 0 : month;
  const groups = useMemo(
    () => (idx ? startGroups(idx, observed, periodMonth) : null),
    [idx, observed, periodMonth],
  );
  const cut = Math.max(1, Math.ceil(threshold * (idx?.scale ?? 1) - 1e-8));
  const stats = useMemo(() => {
    if (!values || !idx || !groups || !inventory) return [];
    const temp = new Uint32Array(groups.full.length);
    return inventory.points.map((_, i) => {
      const measure = (source: Uint32Array) =>
        homeStats(source.subarray(i * idx.starts, (i + 1) * idx.starts), groups, cut, temp);
      return { stats: measure(values), baseline: baseline ? measure(baseline) : undefined };
    });
  }, [values, baseline, idx, groups, inventory, cut]);
  const rows = useMemo<Row[]>(() => {
    if (!values || !idx || !groups || !inventory) return [];
    return inventory.points
      .map(([id, lon, lat, kind, year], i): Row => {
        const { stats: result, baseline: base } = stats[i];
        const j = i * idx.starts + offset;
        const full = groups.full.length;
        const after = metricValue(metric, result, full, idx.scale, observed[offset] ? values[j] : null);
        const before =
          base && baseline
            ? metricValue(metric, base, full, idx.scale, observed[offset] ? baseline[j] : null)
            : Number.NaN;
        const value =
          base && baseline
            ? windowChange(
                metric,
                result,
                base,
                full,
                idx.scale,
                values[j],
                baseline[j],
                observed[offset] === idx.width,
              )
            : after;
        return {
          id,
          point: [lon, lat],
          kind,
          year,
          index: i,
          stats: result,
          baseline: base,
          before,
          after,
          value,
        };
      })
      .sort((a, b) => Math.abs(b.value) - Math.abs(a.value) || a.id - b.id);
  }, [idx, stats, groups, values, baseline, metric, offset, observed, inventory]);
  const peak = Math.abs(rows[0]?.value);
  const filtered = useMemo(
    () =>
      !comparing || direction === "all"
        ? rows
        : rows.filter((r) =>
            direction === "up" ? r.value > 0 : direction === "down" ? r.value < 0 : r.value === 0,
          ),
    [comparing, direction, rows],
  );
  const home = rows.find((h) => h.id === selected);
  const focus = home ?? filtered[0] ?? (specific && !Number.isFinite(peak) ? rows[0] : undefined);
  const focusIndex = focus?.index;
  const seasonal = useMemo(() => {
    if (!values || !idx || focusIndex == null) return [];
    return months.map((name, m) => {
      const first = (Date.UTC(idx.year, m, 1) - Date.UTC(idx.year, 0, 1)) / 3600000;
      const last = Math.min(idx.starts, (Date.UTC(idx.year, m + 1, 1) - Date.UTC(idx.year, 0, 1)) / 3600000);
      let hits = 0,
        gridHits = 0,
        count = 0;
      for (let t = first; t < last; t++) {
        if (observed[t] !== idx.width) continue;
        count++;
        if (values[focusIndex * idx.starts + t] >= cut) hits++;
        if (baseline && baseline[focusIndex * idx.starts + t] >= cut) gridHits++;
      }
      return { name, hits, count, gridHits };
    });
  }, [focusIndex, values, baseline, idx, observed, cut]);
  const probe = rows.find((h) => h.id === hover);
  const matches = search ? filtered.filter((h) => String(h.id).includes(search.trim())) : filtered;
  const frequency = metric === "frequency";
  const format = (value: number) =>
    comparing
      ? signed(value, frequency ? "pp" : "µg/m³")
      : !Number.isFinite(value)
        ? "—"
        : frequency
          ? `${value.toFixed(2)}%`
          : `${concentration(value)} µg/m³`;
  const maximum = frequency && !comparing ? 100 : peak || 1;
  const paint = comparing ? deltaColor : tint;
  useEffect(() => {
    setPage(0);
    setHover(null);
  }, [filtered, search]);
  function locate(h: Row) {
    setSelected(h.id);
    setView({ ...view, longitude: h.point[0], latitude: h.point[1], zoom: 15.5 });
  }
  const layers = useMemo(() => {
    const output: Layer[] = [];
    if (aerial) output.push(rasterTileLayer(imagery));
    output.push(...airBoundary(field));
    const generators = layouts[halls]?.points.map((p) => geographic(field, p)) ?? [];
    output.push(
      new ScatterplotLayer<Point>({
        id: "outage-generators",
        data: generators,
        getPosition: (p) => p,
        getRadius: 5,
        radiusMinPixels: 1.05,
        radiusMaxPixels: 2.4,
        getFillColor: [78, 52, 150],
      }),
    );
    if (rows.length && Number.isFinite(peak))
      output.push(
        new ScatterplotLayer<Row>({
          id: "window-homes",
          data: [...filtered].reverse(),
          getPosition: (r) => r.point,
          pickable: true,
          stroked: true,
          getLineColor: comparing ? [37, 51, 60, 165] : [255, 255, 255],
          getLineWidth: 0.55,
          lineWidthUnits: "pixels",
          radiusMinPixels: 2,
          radiusMaxPixels: 5.5,
          getRadius: (r) => 5 + 14 * Math.sqrt(Math.abs(r.value) / maximum),
          getFillColor: (r) => paint(r.value, maximum),
          updateTriggers: { getRadius: [maximum], getFillColor: [maximum] },
          onClick: ({ object }) => {
            if (object) setSelected(object.id);
            return true;
          },
          onHover: ({ object }) => setHover(object?.id ?? null),
        }),
      );
    if (home)
      output.push(
        new ScatterplotLayer<Point>({
          id: "window-pin",
          data: [home.point],
          getPosition: (p) => p,
          radiusUnits: "pixels",
          getRadius: 13,
          filled: false,
          stroked: true,
          lineWidthUnits: "pixels",
          getLineWidth: 3,
          getLineColor: [31, 23, 40],
        }),
      );
    return output;
  }, [layouts, halls, field, rows, filtered, paint, peak, maximum, home, aerial, comparing]);
  if (!entry || !inventory || !idx || !groups)
    return <p className="air-note">Residential series unavailable for this pollutant.</p>;
  const total = groups.total,
    full = groups.full.length;

  const at = (hour: number) => hourLabel(idx.year, hour);
  const unavailable = specific && (!observed[offset] || (comparing && observed[offset] < idx.width));
  const periodIncomplete = specific && observed[offset] < idx.width;
  const share = new URLSearchParams({
    view: "frequency",
    pollutant: field.pollutant,
    halls: String(halls),
    metric,
    threshold: String(threshold),
    month: String(month),
    start: String(offset),
  });
  if (comparing) {
    share.set("compare", "grid");
    share.set("direction", direction);
  }
  if (home) share.set("building", String(home.id));
  return (
    <div className="win">
      <div className="air-toolbar">
        <label>
          Pollutant
          <select value={pol} onChange={(e) => setPol(Number(e.target.value))}>
            {fields.map((f, i) => (
              <option key={f.pollutant} disabled={!f.windows?.length} value={i}>
                {airSpecies(f.pollutant)}
              </option>
            ))}
          </select>
        </label>
        {experiment ? (
          <span>Full fleet · {experiment.main_units + 1} generators</span>
        ) : (
          <label>
            Layout
            <select
              value={halls}
              onChange={(e) => {
                setLayout(Number(e.target.value));
                if (e.target.value === "0") setDifference(false);
              }}
            >
              {layouts.map((l, i) => (
                <option key={l.name} value={i} disabled={!current?.some((r) => r.halls === i)}>
                  {l.name} · {l.points.length} units
                </option>
              ))}
            </select>
          </label>
        )}
        {!specific && (
          <label>
            Starts
            <select value={month} onChange={(e) => setMonth(Number(e.target.value))}>
              <option value={0}>All {idx.year}</option>
              {months.map((m, i) => (
                <option key={m} value={i + 1}>
                  {m}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div className="win-metrics win-mode" role="group" aria-label="Outage comparison">
        <strong>Compare layouts</strong>
        <button
          type="button"
          aria-pressed={!comparing}
          onClick={() => {
            setStudy(null);
            setDifference(false);
          }}
        >
          Layout values
        </button>
        <button
          type="button"
          aria-pressed={comparing && !experiment}
          disabled={!reference || !current?.some((w) => w.halls > 0)}
          onClick={() => {
            setStudy(null);
            if (halls === 0) setLayout(current?.findLast((w) => w.halls > 0)?.halls ?? 0);
            setDifference(true);
          }}
        >
          Difference from uniform grid
        </button>
        {field.placement &&
          (["placement", "spacing", "axes"] as const).map((kind) => {
            const p = field.placement;
            if (!p || (kind === "spacing" && !p.row_geometry) || (kind === "axes" && !hasAxes(p)))
              return null;
            return (
              <button
                type="button"
                key={kind}
                aria-pressed={study === kind}
                onClick={() => {
                  setStudy(kind);
                  setLayout(p.halls);
                  setDrivers(false);
                }}
              >
                {kind === "placement"
                  ? "Shift vs spread"
                  : kind === "spacing"
                    ? "Hall spacing, rows & hub"
                    : "East–west vs north–south"}
              </button>
            );
          })}
      </div>
      <div className="win-metrics win-measure" role="group" aria-label="Window metric">
        <strong>Measure</strong>
        {(Object.keys(metricLabels) as WindowMetric[]).map((k) => (
          <button
            key={k}
            type="button"
            aria-pressed={!showDrivers && !showPeaks && metric === k}
            onClick={() => {
              setDrivers(false);
              setPeakMode(false);
              setMetric(k);
            }}
          >
            {metricLabels[k]}
          </button>
        ))}
        {experiment && study === "axes" && !!field.wind?.length && (
          <button
            type="button"
            aria-pressed={showPeaks}
            onClick={() => {
              setMetric("maximum");
              setPeakMode(true);
            }}
          >
            Peak winds &amp; timing
          </button>
        )}
        {!experiment && comparing && !!field.wind?.length && (
          <button type="button" aria-pressed={showDrivers} onClick={() => setDrivers(true)}>
            Wind &amp; timing
          </button>
        )}
      </div>
      {!experiment && specific && back && (
        <p className="air-note">
          <a href={`?${back}#layout-model`}>← Return to these winds, homes and threshold</a>
        </p>
      )}
      {specific ? (
        <div className="win-filter">
          <button type="button" disabled={offset === 0} onClick={() => setStart(offset - 1)}>
            −1 h
          </button>
          <label>
            Start
            <input
              aria-label="Outage start"
              type="datetime-local"
              step={3600}
              min={hourInput(idx.year, 0)}
              max={hourInput(idx.year, idx.starts - 1)}
              value={hourInput(idx.year, offset)}
              onChange={(e) => {
                const t = (e.target.valueAsNumber - Date.UTC(idx.year, 0, 1)) / 3600000;
                if (Number.isInteger(t) && t >= 0 && t < idx.starts) setStart(t);
              }}
            />
          </label>
          <button type="button" disabled={offset === idx.starts - 1} onClick={() => setStart(offset + 1)}>
            +1 h
          </button>
          <span>Ends {at(offset + idx.width)} · local standard time</span>
          <input
            type="range"
            aria-label="Start hour in year"
            value={offset}
            min={0}
            max={idx.starts - 1}
            onChange={(e) => setStart(Number(e.target.value))}
          />
          <strong>
            {observed[offset]} of {idx.width} hours usable
            {comparing && unavailable
              ? " · Incomplete weather, change unavailable"
              : unavailable
                ? " · No peak available"
                : periodIncomplete
                  ? " · Lower bounds only"
                  : ""}
          </strong>
        </div>
      ) : (
        <div className="win-filter">
          <form
            key={threshold}
            onSubmit={(e) => {
              e.preventDefault();
              const n = Number(new FormData(e.currentTarget).get("cut"));
              if (n > 0 && Number.isFinite(n)) setThreshold(n);
            }}
          >
            <label>
              <span>Hourly peak ≥</span>
              <input
                name="cut"
                required
                type="number"
                aria-label="Concentration threshold"
                min="0.00001"
                step="0.00001"
                defaultValue={threshold}
              />{" "}
              µg/m³
            </label>
            <button type="submit">Apply</button>
          </form>
          <span>
            {num(full)} / {num(total)} starts with complete weather
          </span>
        </div>
      )}
      {!experiment && !showDrivers && (
        <p className="air-note">
          {frequency
            ? `Share of complete ${idx.width}-hour windows reaching ${threshold} µg/m³ at least once. The threshold is an exploratory filter, not a health or regulatory limit.`
            : specific
              ? "Highest available hourly concentration during this outage."
              : "Distribution of hourly peaks, one maximum per complete outage window. The threshold affects frequency only."}{" "}
          {comparing && (
            <>
              <strong>{layouts[halls].name} minus uniform grid.</strong>{" "}
              {frequency
                ? "One percentage point (pp) is a change from 50% to 51%, for example."
                : specific
                  ? "Changes require all 18 hours."
                  : "Each statistic is calculated separately over the same starts, then subtracted."}{" "}
              {halls < 3
                ? "Both the fleet size and locations change."
                : "Both layouts use the same fleet."}{" "}
            </>
          )}
          <a href="#window-method">Method and coverage</a>
        </p>
      )}
      {experiment ? (
        <PlacementStudy
          key={study}
          study={study ?? "placement"}
          showPeaks={showPeaks}
          openPeaks={() => {
            setMetric("maximum");
            setPeakMode(true);
          }}
          field={field}
          design={experiment}
          src={src}
          metric={metric}
          start={offset}
          full={groups.full}
          usable={observed[offset] === idx.width}
          cut={cut}
          selected={selected}
          select={setSelected}
          share={share}
          inspect={(t) => {
            setStart(t);
            setMetric("start");
          }}
        />
      ) : invalid ? (
        <p role="alert">
          Comparison unavailable. The grid and layout must have matching weather, hours and receptors.
        </p>
      ) : error ? (
        <p role="alert">
          Could not load this series.{" "}
          <button type="button" onClick={() => setRetry(retry + 1)}>
            Retry
          </button>
        </p>
      ) : !values ? (
        <p className="deck-loading">Loading hourly windows for {layouts[halls]?.name.toLowerCase()}…</p>
      ) : showDrivers && field.wind && baseline && primary.delays && grid.delays ? (
        <OutageDrivers
          field={field}
          idx={idx}
          layouts={layouts}
          halls={halls}
          wind={field.wind}
          layout={{ values, delays: primary.delays }}
          grid={{ values: baseline, delays: grid.delays }}
          pairs={stats}
          complete={groups.full}
          cut={cut}
          selected={selected}
          select={setSelected}
          inspect={(t, factor, link) => {
            setBack(link);
            setThreshold((cut * factor) / idx.scale);
            setStart(t);
            setDrivers(false);
            setDirection("all");
            setMetric("start");
          }}
          share={share}
        />
      ) : (
        <>
          {comparing && !unavailable && (
            <div className="win-metrics win-counts" role="group" aria-label="Filter homes by change">
              {(["all", "up", "down", "same"] as const).map((d, i) => {
                const count = rows.filter(
                  (r) =>
                    d === "all" || (d === "up" ? r.value > 0 : d === "down" ? r.value < 0 : r.value === 0),
                ).length;
                return (
                  <button
                    type="button"
                    key={d}
                    aria-pressed={direction === d}
                    onClick={() => {
                      setDirection(d);
                      setSelected(null);
                    }}
                  >
                    {["All", "Higher", "Lower", "Unchanged"][i]} · {num(count)}
                  </button>
                );
              })}
            </div>
          )}
          <div className="win-key">
            {unavailable ? (
              <span>Insufficient weather coverage</span>
            ) : comparing && peak === 0 ? (
              <span>All homes unchanged</span>
            ) : comparing ? (
              <div className="win-scale">
                <span>Lower {format(-maximum)}</span>
                <span>0</span>
                <span>Higher {format(maximum)}</span>
              </div>
            ) : (
              <>
                <span>0</span>
                <i />
                <span>{format(maximum)}</span>
              </>
            )}
            <span className="win-unit">Assumed generators</span>
            <span className="win-border">Parcel</span>
            <label>
              <input type="checkbox" checked={aerial} onChange={(e) => setAerial(e.target.checked)} /> Aerial
              · Esri
            </label>
            <button
              type="button"
              onClick={() =>
                setView({
                  ...view,
                  longitude: center.source_lon,
                  latitude: center.source_lat,
                  zoom: overviewZoom,
                })
              }
            >
              Reset view
            </button>
          </div>
          <div className="deck-surface" role="figure" aria-label="Residential outage frequency and severity">
            <DeckGL
              viewState={view}
              controller
              pickingRadius={3}
              onViewStateChange={(e) => setView(e.viewState as typeof view)}
              layers={layers}
            >
              <MapView mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
            </DeckGL>
            <div className="deck-probe">
              {unavailable
                ? "Insufficient weather coverage"
                : probe
                  ? `Dwelling ${probe.id} · ${format(probe.value)}`
                  : home
                    ? `Selected ${home.id} · ${format(home.value)}`
                    : "Select a dwelling to inspect its windows"}
            </div>
          </div>
          <div className="win-summary">
            {focus && (
              <div aria-live="polite">
                <small>
                  {home
                    ? "Selected dwelling"
                    : unavailable
                      ? "Annual context"
                      : comparing
                        ? "Largest change by magnitude"
                        : "Highest ranked dwelling"}{" "}
                  · {focus.kind} · {focus.year} imagery
                </small>
                <h3>
                  Building {focus.id}{" "}
                  <button type="button" onClick={() => locate(focus)}>
                    Locate
                  </button>{" "}
                  {home && (
                    <button type="button" onClick={() => setSelected(null)}>
                      Clear
                    </button>
                  )}
                </h3>
                {focus.baseline && (
                  <>
                    <div className="win-pair">
                      <span>
                        Uniform grid
                        <b>{frequency ? pct(focus.baseline.hits, full) : concentration(focus.before)}</b>
                      </span>
                      <span>
                        {layouts[halls].name}
                        <b>{frequency ? pct(focus.stats.hits, full) : concentration(focus.after)}</b>
                      </span>
                      <span>
                        Change<b>{format(focus.value)}</b>
                      </span>
                    </div>
                    {specific && periodIncomplete && (
                      <p>
                        Available peaks are lower bounds in µg/m³. Missing hours could change the difference.
                      </p>
                    )}
                    <table className="win-compare">
                      <thead>
                        <tr>
                          <th>Complete starts</th>
                          <th>Grid</th>
                          <th>Layout</th>
                          <th>Change</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <th>Hits ≥ {threshold}</th>
                          <td>{num(focus.baseline.hits)}</td>
                          <td>{num(focus.stats.hits)}</td>
                          <td>{signed(focus.stats.hits - focus.baseline.hits, "")}</td>
                        </tr>
                        {(["median", "p95", "maximum"] as const).map((k) => {
                          const before = focus.baseline?.[k] ?? Number.NaN;
                          return (
                            <tr key={k}>
                              <th>{metricLabels[k]}</th>
                              <td>{concentration(before / idx.scale)}</td>
                              <td>{concentration(focus.stats[k] / idx.scale)}</td>
                              <td>{signed((focus.stats[k] - before) / idx.scale, "")}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                    <p>Peak statistics in µg/m³ · {num(full)} complete starts</p>
                  </>
                )}
                {specific && field.wind && (
                  <div className="driver-peak">
                    {[
                      ...(comparing ? [{ name: "Grid", data: grid }] : []),
                      { name: layouts[halls].name, data: primary },
                    ].map(({ name, data }) => {
                      const delay = data.delays?.[focus.index * idx.starts + offset] ?? 255;
                      const h = offset + delay;
                      return (
                        <div key={name}>
                          <b>{name} peak</b> ·{" "}
                          {delay === 255
                            ? "No positive peak"
                            : `${at(h)} · wind from ${windText(field.wind?.[h] ?? null)}`}
                        </div>
                      );
                    })}
                  </div>
                )}
                {specific && (
                  <p>
                    {at(offset)} · {unavailable ? "Unavailable" : format(focus.value)}
                    {periodIncomplete && !unavailable ? " or more" : ""}
                  </p>
                )}
                <strong>
                  {comparing ? `${layouts[halls].name} · ` : ""}
                  {pct(focus.stats.hits, full)} · {num(focus.stats.hits)} of {num(full)} complete starts
                  reached {threshold} µg/m³
                </strong>
                <p>
                  Across all {num(total)} starts in {periodMonth ? months[periodMonth - 1] : idx.year}, the
                  share is between{" "}
                  <b>
                    {pct(focus.stats.confirmed, total)} and {pct(focus.stats.possible, total)}
                  </b>{" "}
                  when incomplete windows are included.
                </p>
                <small>
                  {comparing ? "Monthly change in frequency (pp)" : "Monthly frequency"} ≥ {threshold} µg/m³ ·
                  complete starts
                </small>
                <div className="win-months">
                  {seasonal.map(({ name, hits, count, gridHits }, i) => {
                    const n = comparing ? hits - gridHits : hits;
                    const label = comparing
                      ? `${name} · ${gridHits} → ${hits} of ${count} complete starts · ${signed((100 * n) / count, "pp")}`
                      : `${name} · ${hits} of ${count} complete starts · ${pct(hits, count)}`;
                    return (
                      <button
                        key={name}
                        type="button"
                        title={label}
                        aria-label={label}
                        aria-pressed={periodMonth === i + 1}
                        onClick={() => {
                          setSelected(focus.id);
                          setMonth(periodMonth === i + 1 ? 0 : i + 1);
                          setMetric("frequency");
                        }}
                      >
                        <span>
                          {count
                            ? comparing
                              ? signed(Math.round((n / count) * 100), "")
                              : `${Math.round((hits / count) * 100)}%`
                            : "—"}
                        </span>
                        <i
                          style={{
                            height: `${count ? (Math.abs(n) / count) * 3 : 0}rem`,
                            backgroundColor: `rgb(${paint(n, count).join(",")})`,
                          }}
                        />
                        {name.slice(0, 3)}
                      </button>
                    );
                  })}
                </div>
                {!comparing && (
                  <>
                    <div className="win-stats">
                      {(["median", "p95", "maximum"] as const).map((k) => (
                        <span key={k}>
                          {metricLabels[k]}
                          <b>{concentration(focus.stats[k] / idx.scale)}</b>
                        </span>
                      ))}
                    </div>
                    <p>Peak concentrations in µg/m³ · complete windows only</p>
                  </>
                )}
                {focus.stats.firstMax >= 0 && (
                  <button
                    type="button"
                    className="win-peak"
                    onClick={() => {
                      setSelected(focus.id);
                      setStart(focus.stats.firstMax);
                      setMetric("start");
                    }}
                  >
                    Inspect earliest layout maximum · {at(focus.stats.firstMax)} →
                  </button>
                )}
                <p>
                  <a href={`?${share.toString()}#layout-model`}>Link to this view</a> ·{" "}
                  <a
                    href={`https://www.openstreetmap.org/?mlat=${focus.point[1]}&mlon=${focus.point[0]}#map=18/${focus.point[1]}/${focus.point[0]}`}
                  >
                    OpenStreetMap ↗
                  </a>
                </p>
              </div>
            )}
            <div>
              <div className="win-heading">
                <strong>{num(inventory.points.length)} dwelling receptors</strong>
                <button
                  type="button"
                  onClick={() =>
                    exportCsv(
                      rows,
                      idx,
                      field,
                      halls,
                      periodMonth,
                      threshold,
                      full,
                      total,
                      metric,
                      offset,
                      observed,
                    )
                  }
                >
                  Export all CSV
                </button>
              </div>
              <input
                type="search"
                placeholder="Find a building ID"
                aria-label="Find a building ID"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <p>
                {comparing ? "Largest changes first · " : ""}
                {metricLabels[metric]} · {frequency ? `≥ ${threshold} µg/m³` : "µg/m³"}
                {periodIncomplete ? " · incomplete" : ""}
              </p>
              {!matches.length ? (
                <p>No matching building</p>
              ) : unavailable ? (
                <p>Insufficient weather coverage to rank.</p>
              ) : (
                <>
                  {matches.slice(page * 6, page * 6 + 6).map((h) => (
                    <button
                      type="button"
                      className="win-row"
                      aria-pressed={h.id === selected}
                      key={h.id}
                      onClick={() => locate(h)}
                    >
                      <span>{h.id}</span>
                      <span className={comparing ? "win-bar win-split" : "win-bar"}>
                        <i
                          style={{
                            width: `${((comparing ? 50 : 100) * Math.abs(h.value)) / maximum}%`,
                            marginLeft: comparing ? `${50 + (Math.min(0, h.value) * 50) / maximum}%` : 0,
                            backgroundColor: `rgb(${paint(h.value, maximum).join(",")})`,
                          }}
                        />
                      </span>
                      <b>{format(h.value)}</b>
                    </button>
                  ))}
                  <div className="air-pages">
                    <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>
                      Previous
                    </button>
                    {page + 1} / {Math.ceil(matches.length / 6)}
                    <button
                      type="button"
                      disabled={(page + 1) * 6 >= matches.length}
                      onClick={() => setPage(page + 1)}
                    >
                      Next
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
