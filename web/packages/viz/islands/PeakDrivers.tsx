import type { Layer } from "@deck.gl/core";
import DeckGL from "@deck.gl/react";
import { ScatterplotLayer } from "@deck.gl/layers";
import { Map as MapView } from "react-map-gl/maplibre";
import { useMemo, useState } from "react";
import { airSpecies, geographic, type Point } from "@watermark/core/airLayouts";
import {
  axisPaths,
  atStart,
  required,
  type Center,
  type ComparisonRow,
  type Profile,
  type RunKey,
} from "@watermark/core/airPlacement";
import { hourInput, hourLabel, type WindowRuns } from "@watermark/core/airWindows";
import { directions, bands, blocks, type Wind } from "@watermark/core/outageDrivers";
import {
  clearFilters,
  cohorts,
  dimensions,
  explainPeaks,
  gap,
  peakEvents,
  peakGroups,
  type Bin,
  type Cohort,
  type Dimension,
  type PeakFilters,
} from "@watermark/core/peakDrivers";
import type { DispersionField, WindowIndex } from "@watermark/core/feeds";
import PlumeReplay from "./PlumeReplay";
import { airBoundary } from "./airBoundary";
import { windText } from "./OutageDrivers";
import "./PeakDrivers.css";

type Props = {
  src: string;
  field: DispersionField;
  points: NonNullable<DispersionField["residential"]>["points"];
  wind: Wind[];
  idx: WindowIndex;
  packed: Map<RunKey, WindowRuns>;
  profiles: Map<RunKey, Profile[]>;
  rows: ComparisonRow[];
  full: number[];
  mode: Center;
  setMode: (c: Center) => void;
  tradeOnly: boolean;
  setTrade: (v: boolean) => void;
  selected: number | null;
  select: (id: number | null) => void;
  share: URLSearchParams;
};
const num = (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: Math.abs(v) < 0.1 ? 5 : 2 });
const sign = (v: number) => (v > 0 ? "+" : "") + num(v);
const centers: Record<Center, string> = {
  original: "Original",
  northern: "Northern",
  average: "Mean of both",
};
const fmt = (v: number) => (Math.abs(v) < 1e-8 ? "0" : sign(v));
const tint = (v: number, max: number): [number, number, number] => {
  if (!v) return [156, 162, 166];
  const t = Math.sqrt(Math.abs(v) / (max || 1));
  const rgb = v < 0 ? [9, 95, 147] : [188, 57, 10];
  return rgb.map((n) => Math.round(218 + (n - 218) * t)) as [number, number, number];
};
function readFilters(params: URLSearchParams, idx: WindowIndex) {
  const f = { ...clearFilters };
  const limits = {
    dir: 8,
    speed: 4,
    block: 8,
    day: Math.ceil(idx.starts / 24),
    hour: idx.hours,
    start: idx.starts,
  };
  for (const k of dimensions) {
    const raw = params.get(`peak_${k}`);
    const v = Number(raw);
    if (raw && Number.isInteger(v) && v >= 0 && v < limits[k]) f[k] = v;
  }
  return f;
}
type Key = "dir" | "block" | "speed";
function Bars({
  title,
  labels,
  bins,
  scale,
  selected,
  change,
}: {
  title: string;
  labels: string[];
  bins: Map<number, Bin>;
  scale: number;
  selected: number;
  change: (i: number) => void;
}) {
  const cap = Math.max(1, ...[...bins.values()].flatMap((b) => [b.ew, b.ns]));
  return (
    <div className="peak-bars">
      <strong>{title}</strong>
      {labels.map((label, i) => {
        const b = bins.get(i);
        const ew = b?.ew ?? 0,
          ns = b?.ns ?? 0;
        return (
          <button
            key={label}
            type="button"
            aria-pressed={i === selected}
            onClick={() => change(i)}
            title={`${label} · East–west lower by ${num(ew / scale)} · North–south lower by ${num(ns / scale)} µg/m³`}
          >
            <span>{label}</span>
            <span className="peak-track">
              <i style={{ width: `${(50 * ew) / cap}%` }} />
              <i style={{ width: `${(50 * ns) / cap}%` }} />
            </span>
            <b>{fmt((ns - ew) / scale)}</b>
          </button>
        );
      })}
    </div>
  );
}

export default function PeakDrivers({
  src,
  field,
  wind,
  points,
  idx,
  packed,
  profiles,
  rows,
  full,
  mode,
  setMode,
  tradeOnly,
  setTrade,
  selected,
  select,
  share,
}: Props) {
  const params = new URLSearchParams(location.search);
  const initial = params.get("cohort");
  const [chosen, setCohort] = useState<Cohort | "west">(
    initial === "west" ? "west" : initial && Object.hasOwn(cohorts, initial) ? (initial as Cohort) : "all",
  );
  const [filters, setFilters] = useState<PeakFilters>(() => readFilters(params, idx));
  const [hover, setHover] = useState<number | null>(null);
  const [showSources, setSources] = useState(true);
  const [query, setQuery] = useState("");
  const scope = useMemo(() => (tradeOnly ? rows.filter((r) => r.trade) : rows), [tradeOnly, rows]);
  const { groups, without, ties } = useMemo(() => peakGroups(scope), [scope]);
  const western = useMemo(
    () => groups.tail.filter((r) => points[r.i][1] < field.geo_ref.source_lon),
    [groups, points, field],
  );
  const canReplay =
    mode === "average" && !tradeOnly && full.length === idx.complete && !!field.placement?.plume_sha256;
  const cohort = chosen === "west" && (!canReplay || !western.length) ? "tail" : chosen;
  const group = cohort === "west" ? western : groups[cohort];
  const active = group.find((r) => points[r.i][0] === selected)?.i ?? null;
  const events = useMemo(() => peakEvents(rows, packed, full, wind, mode), [rows, packed, full, wind, mode]);
  const result = useMemo(
    () => explainPeaks(events, group, filters, active),
    [events, group, filters, active],
  );
  const { scale, year } = idx;
  const mean = (rs: ComparisonRow[], fn: (r: ComparisonRow) => number) =>
    rs.length ? rs.reduce((s, r) => s + fn(r), 0) / rs.length / scale : 0;
  const at = (t: number) => hourLabel(year, t);
  const day = (d: number) => hourInput(year, 24 * d).slice(5, 10);
  const total = mean(scope, gap);
  const ew = mean(scope, (r) => r.delta.ewAverage),
    ns = mean(scope, (r) => r.delta.nsAverage);
  const home = (i: number): Point => [points[i][1], points[i][2]];
  const overview = {
    longitude: field.geo_ref.source_lon,
    latitude: field.geo_ref.source_lat,
    zoom: Math.min(12.3, Math.log2(Math.max(240, window.innerWidth - 65) / 0.09)),
    pitch: 0,
    bearing: 0,
  };
  const [camera, setCamera] = useState(() =>
    active == null
      ? overview
      : { ...overview, longitude: home(active)[0], latitude: home(active)[1], zoom: 15 },
  );
  const locate = (i: number) => {
    select(points[i][0]);
    setCamera({ ...overview, longitude: home(i)[0], latitude: home(i)[1], zoom: 15 });
  };
  const resetHome = () => {
    select(null);
    setHover(null);
    setCamera(overview);
    setQuery("");
  };
  const set = (k: Dimension, v: number) => setFilters((old) => ({ ...old, [k]: old[k] === v ? -1 : v }));
  const linked = new URLSearchParams(share);
  linked.set("compare", "axes");
  linked.set("metric", "maximum");
  linked.set("drivers", "peaks");
  linked.set("center", mode);
  linked.set("cohort", cohort);
  linked.delete("direction");
  linked.delete("building");
  if (tradeOnly) linked.set("homes", "trade");
  if (active !== null) linked.set("building", String(points[active][0]));
  for (const k of dimensions) if (filters[k] >= 0) linked.set(`peak_${k}`, String(filters[k]));
  const inspect = (t: number, i: number, c: Center) => {
    const url = new URLSearchParams(share);
    url.set("compare", "axes");
    url.set("effect", "bothAxes");
    url.set("center", c);
    url.set("metric", "start");
    url.set("start", String(t));
    url.set("building", String(points[i][0]));
    url.delete("direction");
    return `?${url}#layout-model`;
  };
  const cap = Math.max(0, ...result.ranked.map((b) => Math.abs(b.net)));
  const focus = active ?? result.ranked[0]?.key;
  const probe = hover ?? active;
  const layers = useMemo(() => {
    const layers: Layer[] = [...airBoundary(field)];
    if (showSources)
      for (const c of ["original", "northern"] as const) {
        if (mode !== "average" && mode !== c) continue;
        for (const k of axisPaths[c].slice(1, 3)) {
          layers.push(
            new ScatterplotLayer<Point>({
              id: `peak-${k}`,
              data: field.placement?.cases.find((p) => p.case === k)?.sources_m ?? [],
              getPosition: (p) => geographic(field, p),
              radiusUnits: "pixels",
              getRadius: 1.65,
              getFillColor: k.endsWith("ew") ? [15, 122, 115] : [110, 64, 158],
            }),
          );
        }
      }
    layers.push(
      new ScatterplotLayer<Bin>({
        id: "peak-advantage",
        data: [...result.ranked].reverse(),
        pickable: true,
        getPosition: (b) => [points[b.key][1], points[b.key][2]],
        radiusUnits: "pixels",
        getRadius: (b) => (b.net ? 2.6 + 3.8 * Math.sqrt(Math.abs(b.net) / (cap || 1)) : 1.65),
        getFillColor: (b) => tint(b.net, cap),
        stroked: true,
        getLineColor: [32, 46, 60, 150],
        getLineWidth: 0.5,
        lineWidthUnits: "pixels",
        onHover: ({ object }) => setHover(object?.key ?? null),
        onClick: ({ object }) => {
          if (object) select(points[object.key][0]);
          return true;
        },
      }),
    );
    if (active !== null)
      layers.push(
        new ScatterplotLayer<Point>({
          id: "peak-selected",
          data: [[points[active][1], points[active][2]]],
          getPosition: (p) => p,
          radiusUnits: "pixels",
          getRadius: 10,
          stroked: true,
          filled: false,
          getLineWidth: 2,
          lineWidthUnits: "pixels",
          getLineColor: [23, 30, 40],
        }),
      );
    return layers;
  }, [field, mode, showSources, result, points, select, active, cap]);
  const dimensionNames: Record<Dimension, string> = {
    dir: "Wind from",
    speed: "Speed",
    block: "Start time",
    day: "Start day",
    hour: "Peak hour",
    start: "Exact start",
  };
  const valueName = (k: Dimension, v: number) =>
    k === "dir"
      ? directions[v]
      : k === "speed"
        ? `${bands[v]} m/s`
        : k === "block"
          ? blocks[v]
          : k === "day"
            ? day(v)
            : at(v);
  const filtersOn = dimensions.filter((k) => filters[k] >= 0);
  const charts = (key: Key, title: string, labels: string[]) => (
    <Bars
      title={title}
      labels={labels}
      bins={result.bins[key]}
      selected={filters[key]}
      change={(v) => set(key, v)}
      scale={scale}
    />
  );
  const list = (k: "hour" | "day" | "start") => {
    const best = result.rank(k);
    return (
      <div className="peak-list">
        <strong>{dimensionNames[k]}</strong>
        {best.slice(0, 5).map((b) => (
          <button type="button" key={b.key} onClick={() => set(k, b.key)} aria-pressed={filters[k] === b.key}>
            <span>
              {valueName(k, b.key)}
              {k === "hour" && <small>{windText(wind[b.key])}</small>}
            </span>
            <b>{fmt(b.net / scale)}</b>
          </button>
        ))}
        <select
          aria-label={`Filter by ${dimensionNames[k]}`}
          value={filters[k]}
          onChange={(e) => set(k, Number(e.target.value))}
        >
          <option value={-1}>All · {best.length}</option>
          {filters[k] >= 0 && !result.bins[k].has(filters[k]) && (
            <option value={filters[k]}>{valueName(k, filters[k])}</option>
          )}
          {[...best]
            .sort((a, b) => a.key - b.key)
            .map((b) => (
              <option key={b.key} value={b.key}>
                {valueName(k, b.key)} · {fmt(b.net / scale)}
              </option>
            ))}
        </select>
      </div>
    );
  };
  const download = () => {
    const csv = [
      "building_id,center,pollutant,start_lst,higher_peak_hour_lst,wind_from_deg,speed_m_s,ew_max_ug_m3,ns_max_ug_m3,tied_starts,weighted_gap_ug_m3",
      ...result.matches.map((e) => {
        const [, x, y] = axisPaths[e.center];
        const w = wind[e.hour];
        return [
          points[e.i][0],
          e.center,
          airSpecies(field.pollutant),
          hourInput(year, e.start),
          hourInput(year, e.hour),
          w?.[0],
          w?.[1],
          rows[e.i].raw[x] / scale,
          rows[e.i].raw[y] / scale,
          e.ties,
          e.amount / scale,
        ].join(",");
      }),
    ];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv.join("\n")], { type: "text/csv" }));
    a.download = `${field.site}-peak-winds-${field.pollutant}.csv`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  const filteredHomes = result.ranked.filter((r) => String(points[r.key][0]).includes(query.trim()));
  const eventList = result.matches.filter((e) => e.i === focus).sort((a, b) => a.start - b.start);
  return (
    <div className="peak-study">
      <div className="peak-tools">
        <label>
          Fleet center{" "}
          <select
            value={mode}
            onChange={(e) => {
              setMode(e.target.value as Center);
              resetHome();
            }}
          >
            {(["average", "original", "northern"] as const).map((k) => (
              <option key={k} value={k}>
                {centers[k]}
              </option>
            ))}
          </select>
        </label>
        <label>
          <input
            type="checkbox"
            checked={tradeOnly}
            onChange={(e) => {
              setTrade(e.target.checked);
              setCohort("all");
              resetHome();
            }}
          />{" "}
          More hits, lower maximum · {rows.filter((r) => r.trade).length}
        </label>
        <a href={`?${linked}#layout-model`}>Link to analysis</a>
        <a href="#peak-wind-method">Method</a>
      </div>
      {!scope.length ? (
        <p>No homes match this group for the current threshold and month.</p>
      ) : (
        <>
          <h3>Which direction lowers the average peak more?</h3>
          <p>
            Across {num(scope.length)} homes, east–west separation changes the mean maximum by{" "}
            <b>{fmt(ew)}</b> and north–south by <b>{fmt(ns)} µg/m³</b>.{" "}
            {total === 0 ? (
              "The changes are equal."
            ) : (
              <>
                <b>{total > 0 ? "North–south" : "East–west"}</b> leaves a {num(Math.abs(total))} µg/m³ lower
                peak on average.
              </>
            )}
          </p>
          <p>
            Group homes by the larger absolute effect after splitting the interaction. The signed gap compares
            the two isolated maxima. Positive means north–south leaves a lower peak. Negative means east–west
            does.
          </p>
          <div className="peak-scroll">
            <table className="win-compare">
              <thead>
                <tr>
                  <th>Larger effect</th>
                  <th>Homes</th>
                  <th>East–west Δ</th>
                  <th>North–south Δ</th>
                  <th>Mean gap</th>
                  <th>Share of total gap¹</th>
                </tr>
              </thead>
              <tbody>
                {(["ew", "ns", "all"] as const).map((k) => {
                  const rs = groups[k];
                  return (
                    <tr key={k} data-active={cohort === k}>
                      <th>
                        <button
                          type="button"
                          aria-pressed={cohort === k}
                          onClick={() => {
                            setCohort(k);
                            resetHome();
                          }}
                        >
                          {k === "ew" ? "East–west" : k === "ns" ? "North–south" : "All homes"}
                        </button>
                      </th>
                      <td>{num(rs.length)}</td>
                      {[
                        mean(rs, (r) => r.delta.ewAverage),
                        mean(rs, (r) => r.delta.nsAverage),
                        mean(rs, gap),
                        (mean(rs, gap) * rs.length) / scope.length,
                      ].map((v, i) => (
                        <td key={["ew", "ns", "gap", "weighted"][i]}>{rs.length ? fmt(v) : "—"}</td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <small>
            ¹ Mean gap weighted by the group’s share of homes. All changes in µg/m³. Tied effects at {ties}{" "}
            homes are included in All homes. The threshold only affects the optional group comparing the
            inferred layout with the grid.
          </small>
          {without != null && groups.tail.length > 0 && (
            <div className="peak-tail">
              <span>
                Without the {groups.tail.length} largest north–south advantages, the mean gap would be{" "}
                <b>{fmt(without)} µg/m³</b>. This sensitivity check keeps the full sample above.
              </span>
              <button
                type="button"
                aria-pressed={cohort === "tail"}
                onClick={() => {
                  setCohort(cohort === "tail" ? "all" : "tail");
                  resetHome();
                }}
              >
                Map top {groups.tail.length}
              </button>
            </div>
          )}
          {canReplay && western.length > 0 && (
            <div className="peak-tools">
              <button
                type="button"
                aria-pressed={cohort === "west"}
                onClick={() => {
                  setCohort("west");
                  resetHome();
                  setFilters({ ...clearFilters, dir: 2 });
                }}
              >
                Explore {western.length} western homes · easterly winds
              </button>
            </div>
          )}
          {cohort === "west" && (
            <div className="peak-tools">
              {(
                [
                  ["All winds", -1, -1],
                  ["East", 2, -1],
                  ["East ≥6 m/s", 2, 3],
                  ["Northeast", 1, -1],
                  ["Southeast", 3, -1],
                ] as const
              ).map(([label, dir, speed]) => (
                <button
                  key={label}
                  type="button"
                  aria-pressed={filters.dir === dir && filters.speed === speed}
                  onClick={() => {
                    setFilters({ ...clearFilters, dir, speed });
                    resetHome();
                  }}
                >
                  {label}
                </button>
              ))}
              {active !== null && (
                <button type="button" onClick={resetHome}>
                  Return to {western.length} homes
                </button>
              )}
              <a href={`?${linked}#layout-model`}>Link to filtered map</a>
            </div>
          )}
          {(cohort === "tail" || cohort === "west") &&
            field.placement?.plume_sha256 &&
            (mode === "average" && !tradeOnly && full.length === idx.complete ? (
              <PlumeReplay
                key={field.placement.plume_sha256 + cohort}
                westOnly={cohort === "west"}
                groupEvents={cohort === "west" ? events.filter((e) => western.some((r) => r.i === e.i)) : []}
                filters={filters}
                change={set}
                src={src}
                hash={field.placement.plume_sha256}
                field={field}
                wind={wind}
                year={year}
                active={active}
                matches={result.matches}
                filtered={filtersOn.length > 0}
                select={select}
                linked={linked}
              />
            ) : (
              <p>
                Row plume replays cover the annual top 25 across both centers.{" "}
                <a
                  href={`?view=frequency&compare=axes&metric=maximum&drivers=peaks&cohort=tail&pollutant=${field.pollutant}#layout-model`}
                >
                  Open that group
                </a>
              </p>
            ))}
          <h3>Which peaks account for the gap?</h3>
          <div className="peak-tools">
            <strong>
              {cohort === "west" ? "Western buildings among the annual top 25" : cohorts[cohort]} ·{" "}
              {num(group.length)} homes
            </strong>
            {cohort !== "all" && (
              <button
                type="button"
                onClick={() => {
                  setCohort("all");
                  resetHome();
                }}
              >
                Show all homes
              </button>
            )}
            {active !== null && (
              <button type="button" onClick={resetHome}>
                Clear building {points[active][0]}
              </button>
            )}
            <button type="button" onClick={() => setFilters(clearFilters)}>
              Reset filters
            </button>
            <button type="button" onClick={download} disabled={!result.matches.length}>
              Export events
            </button>
          </div>
          <p>
            Use the wind at the higher of the two isolated peaks. Each complete start sharing that peak gets
            an equal fraction of the difference. Filters isolate contributions to the original gap, keeping
            the denominator fixed. Times are local standard time.
          </p>
          <div className="peak-tools">
            {filtersOn.map((k) => (
              <button type="button" key={k} onClick={() => set(k, filters[k])}>
                {dimensionNames[k]} · {valueName(k, filters[k])} ×
              </button>
            ))}
          </div>
          <div className="peak-stat" aria-live="polite">
            <strong>
              {active !== null ? `Building ${points[active][0]}` : "Group mean"} ·{" "}
              {fmt(result.total.net / scale)} µg/m³
            </strong>
            <span>
              {num(result.hours)} peak {result.hours === 1 ? "hour" : "hours"} · {num(result.starts)}{" "}
              contributing {result.starts === 1 ? "start" : "starts"}
            </span>
          </div>
          <div className="peak-key">
            <span>← East–west lower · {num(result.total.ew / scale)}</span>
            <span>North–south lower · {num(result.total.ns / scale)} →</span>
          </div>
          {!result.matches.length && (
            <p>No peak differences match. Clear a filter or select a different group.</p>
          )}
          <div className="peak-charts">
            {charts("dir", "Wind from", directions)}
            {charts("speed", "Wind speed · m/s", bands)}
            {charts("block", "Outage start · hour", blocks)}
          </div>
          <small>
            Bars show opposing contributions with a separate scale for each chart. Numbers show the net in
            µg/m³. Each chart keeps its own alternatives visible. Select a bar to filter the other charts and
            map.
          </small>
          <div className="peak-tools">
            <strong>Gap by home · µg/m³</strong>
            <button type="button" onClick={() => setCamera(overview)}>
              Reset map
            </button>
            <label>
              <input type="checkbox" checked={showSources} onChange={(e) => setSources(e.target.checked)} />{" "}
              Source rows · teal E–W / purple N–S
            </label>
          </div>
          <div className="peak-key">
            <span>East–west {fmt(-cap / scale)}</span>
            <span>0</span>
            <span>North–south {fmt(cap / scale)}</span>
          </div>
          <div
            className="deck-surface"
            role="figure"
            aria-label="Peak gap by dwelling for selected winds and starts"
          >
            <DeckGL
              viewState={camera}
              controller
              layers={layers}
              pickingRadius={3}
              onViewStateChange={(e) => setCamera(e.viewState as typeof camera)}
            >
              <MapView mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
            </DeckGL>
            <div className="deck-probe">
              {probe !== null && result.points.has(probe)
                ? `Building ${points[probe][0]} · ${fmt((result.points.get(probe)?.net ?? 0) / scale)} µg/m³`
                : "Select a home to filter the charts · gray means zero contribution"}
            </div>
          </div>
          <h3>Peak hours and 18-hour outage starts</h3>
          <p>
            Largest absolute net contributions in µg/m³. Starts overlap and can share one peak. A start time
            here identifies a window containing the peak. It does not predict when an outage will happen.
          </p>
          <div className="peak-charts">
            {list("day")}
            {list("start")}
            {list("hour")}
          </div>
          <div className="win-summary">
            <div>
              <strong>
                {active !== null ? "Selected home" : "Largest absolute contribution"} ·{" "}
                {focus != null ? points[focus][0] : "—"}
              </strong>
              {focus != null && (
                <>
                  <p>
                    Full gap {fmt(gap(rows[focus]) / scale)} · selected conditions{" "}
                    {fmt((result.points.get(focus)?.net ?? 0) / scale)} µg/m³
                  </p>
                  {(["original", "northern"] as const)
                    .filter((c) => mode === "average" || mode === c)
                    .map((c) => (
                      <div className="peak-home" key={c}>
                        <strong>{centers[c]} center</strong>
                        {axisPaths[c].slice(1, 3).map((k) => {
                          const p = required(profiles, k)[focus];
                          return (
                            <div key={k}>
                              {k.endsWith("ew") ? "East–west" : "North–south"} only · {num(p.maximum / scale)}{" "}
                              µg/m³
                              <br />
                              {p.peakHour >= 0
                                ? `${at(p.peakHour)} · wind from ${windText(wind[p.peakHour])}`
                                : "No positive peak"}
                            </div>
                          );
                        })}
                      </div>
                    ))}
                  <details open={!!eventList.length}>
                    <summary>Matching starts · {eventList.length} center and start pairs</summary>
                    <div className="peak-events">
                      {eventList.map((e) => {
                        const [, x, y] = axisPaths[e.center];
                        return (
                          <div key={`${e.center}-${e.start}`}>
                            <a href={inspect(e.start, e.i, e.center)}>
                              {at(e.start)} · {centers[e.center]} center →
                            </a>
                            <small>
                              Peak {at(e.hour)} · from {windText(wind[e.hour])}
                              <br />
                              Same window E–W {num(atStart(required(packed, x), e.i, e.start).value / scale)}{" "}
                              / N–S {num(atStart(required(packed, y), e.i, e.start).value / scale)} µg/m³
                            </small>
                          </div>
                        );
                      })}
                    </div>
                  </details>
                </>
              )}
            </div>
            <div>
              <strong>Homes by absolute contribution</strong>
              <input
                type="search"
                placeholder="Building ID"
                aria-label="Find peak contributor"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <div className="peak-events">
                {filteredHomes.slice(0, 30).map((r) => (
                  <button
                    className="win-row"
                    type="button"
                    key={r.key}
                    aria-pressed={active === r.key}
                    onClick={() => locate(r.key)}
                  >
                    <span>{points[r.key][0]}</span>
                    <span />
                    <b style={{ color: r.net > 0 ? "#a53b13" : "#135c89" }}>{fmt(r.net / scale)}</b>
                  </button>
                ))}
              </div>
              <small>
                Showing {Math.min(30, filteredHomes.length)} of {filteredHomes.length}. Search by ID to locate
                any home in the group.
              </small>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
