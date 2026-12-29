import DeckGL from "@deck.gl/react";
import { LineLayer, ScatterplotLayer } from "@deck.gl/layers";
import { useEffect, useMemo, useState } from "react";
import { Map as MapView } from "react-map-gl/maplibre";
import { airSpecies, geographic, type Point } from "@watermark/core/airLayouts";
import {
  atStart,
  axisCards,
  axisDirect,
  axisEffectsList,
  axisPaths,
  axisKeys,
  axisPairs,
  axisEffects,
  isAxisEffect,
  type Study,
  comparePlacement,
  effects,
  effectPairs,
  experimentIndices,
  rowCases,
  isStep,
  rowEffects,
  stageNames,
  steps,
  paths,
  stepPair,
  required,
  type Center,
  type Profile,
  type RunKey,
  summarize,
  templates,
  templateName,
  type Effect,
} from "@watermark/core/airPlacement";
import {
  hourInput,
  hourLabel,
  metricLabels,
  readRuns,
  type WindowMetric,
  type WindowRuns,
} from "@watermark/core/airWindows";
import type { DispersionField, PlacementExperiment, WindowIndex } from "@watermark/core/feeds";
import { airBoundary } from "./airBoundary";
import { loadWindowBuffer } from "./loadWindowBuffer";
import { windText } from "./OutageDrivers";
import { rasterTileLayer } from "./rasterTile";
import PeakDrivers from "./PeakDrivers";
import "./PlacementStudy.css";

type Packed = Map<RunKey, WindowRuns>;
type Props = {
  study: Study;
  showPeaks: boolean;
  openPeaks: () => void;
  field: DispersionField;
  design: PlacementExperiment;
  src: string;
  metric: WindowMetric;
  start: number;
  full: number[];
  usable: boolean;
  cut: number;
  selected: number | null;
  select: (id: number | null) => void;
  share: URLSearchParams;
  inspect: (t: number) => void;
};
type Row = ReturnType<typeof comparePlacement>[number];
const num = (n: number) =>
  n.toLocaleString("en-US", { maximumFractionDigits: n !== 0 && Math.abs(n) < 0.01 ? 5 : 2 });
const sign = (n: number) => (n === 0 ? "0" : (n < 0 ? "−" : "+") + num(Math.abs(n)));
const mean = (rows: Row[], pick: (r: Row) => number) => rows.reduce((s, r) => s + pick(r), 0) / rows.length;
const split: Effect[] = ["northAverage", "spreadAverage", "east", "total"];
const direct: Effect[] = ["north", "spread", "interaction", "east", "total"];
const order: Effect[] = ["northAfterSpread", "spreadAfterNorth", "combined"];
const effectNote: Record<Effect, string> = {
  dominance:
    "Compare the absolute sizes of the two contributions at each home after splitting the interaction. Orange means east–west has the larger effect and blue means north–south does. The sign here indicates direction of separation, regardless of whether the concentration or frequency went up or down.",
  ewAverage: "Mean effect of separating rows east–west before and after north–south separation.",
  nsAverage: "Mean effect of separating rows north–south before and after east–west separation.",
  ewOnly: "Use the separated rows’ eastings and the compact rows’ northings.",
  nsOnly: "Use the compact rows’ eastings and the separated rows’ northings.",
  ewLast: "Add east–west separation to rows already separated north–south.",
  nsLast: "Add north–south separation to rows already separated east–west.",
  bothAxes: "Both directions together minus the compact rows, before turning the rows or moving the hub.",
  axisInteraction:
    "How much the joint change differs from the sum of the two isolated changes. Equivalent to east–west last minus east–west first.",
  formation:
    "Repack the compact grid into long east–west rows. This includes the change in spacing along each row.",
  spacing: "Separate the rows to the inferred hall centers. Row length, angle and the hub stay fixed.",
  orientation: "Turn each row around its own center to match the inferred angle. The hub stays fixed.",
  hub: "Move only the auxiliary generator from its grid slot to the inferred hub position.",
  allRows: "All four changes together at the chosen center. The final eastward translation is excluded.",
  northAverage: "Average of shifting the compact grid north and shifting the spread rows north.",
  spreadAverage: "Average of spreading at the original center and spreading after shifting north.",
  north: "Move the compact grid north without changing the spacing.",
  spread: "Rearrange the grid into rows while keeping the main generators centered on the grid.",
  interaction: "The extra change when shifting and spreading together, beyond adding their separate effects.",
  combined: "Shift north and spread together, before the eastward move.",
  northAfterSpread: "Shift the centered rows north without changing their spacing.",
  spreadAfterNorth: "Spread the north-shifted grid into rows around its new center.",
  east: "Move the northern rows east to their inferred positions.",
  total: "Inferred layout minus the original grid, including the eastward shift.",
};
const palette: Record<RunKey, [number, number, number]> = {
  ew: [0, 127, 125],
  ns: [170, 91, 0],
  "north-ew": [0, 127, 125],
  "north-ns": [170, 91, 0],
  compact: [0, 127, 125],
  apart: [170, 91, 0],
  turned: [119, 59, 173],
  "north-compact": [0, 127, 125],
  "north-apart": [170, 91, 0],
  "north-turned": [119, 59, 173],
  grid: [29, 40, 47],
  north: [0, 127, 125],
  spread: [147, 85, 0],
  "north-spread": [119, 59, 173],
  final: [171, 39, 104],
};

const isEffect = (key: string | null): key is Effect => key != null && Object.hasOwn(effects, key);
const colors = (v: number, cap: number): [number, number, number] => {
  const t = Math.sqrt(Math.min(1, Math.abs(v) / (cap || 1)));
  const target = v < 0 ? [15, 89, 161] : [185, 57, 11];
  const c = (i: number) => Math.round(238 + (target[i] - 238) * t);
  return [c(0), c(1), c(2)];
};

const centers: Record<Center, string> = {
  average: "Mean of both",
  original: "Original center",
  northern: "Northern center",
};
const allKeys = [...templates, ...rowCases];
const detailKeys: RunKey[] = [...paths.original, ...paths.northern];
const axisSequence: RunKey[] = [...axisKeys];
const axisLabels = ["Close rows", "East–west only", "North–south only", "Both directions"];
const axisColors = [palette.grid, palette.ew, palette.ns, palette.turned];
const stageColors: [number, number, number][] = [
  palette.grid,
  palette.compact,
  palette.apart,
  palette.turned,
  palette.final,
];

// Limit concurrent decompression to keep the 11-run comparison usable on small devices.
export default function PlacementStudy(props: Props) {
  const { field, src, study } = props;
  const indices = useMemo(() => experimentIndices(field, study), [field, study]);
  const [loaded, setLoaded] = useState<{ field: DispersionField; packed: Packed }>();
  const [retry, setRetry] = useState(0);
  const [failed, setFailed] = useState(false);
  const [done, setDone] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setDone(0);
    setLoaded(undefined);
    setFailed(false);
    if (indices) {
      const queue = [...indices.entries()];
      const packed: Packed = new Map();
      const fetchNext = async () => {
        while (queue.length && !controller.signal.aborted) {
          const entry = queue.shift();
          if (!entry) return;
          const [k, index] = entry;
          const data = await loadWindowBuffer(src, index, controller.signal);
          packed.set(k, readRuns(data, index));
          if (!controller.signal.aborted) setDone((n) => n + 1);
        }
      };
      Promise.all([fetchNext(), fetchNext()])
        .then(() => {
          if (!controller.signal.aborted) setLoaded({ field, packed });
        })
        .catch(() => {
          if (!controller.signal.aborted) {
            controller.abort();
            setFailed(true);
          }
        });
    }
    return () => controller.abort();
  }, [field, indices, src, retry]);
  if (!indices)
    return (
      <p role="alert" className="air-note">
        This comparison requires current runs with identical weather and receptors.
      </p>
    );
  if (failed)
    return (
      <p role="alert" className="air-note">
        Could not verify the placement runs.{" "}
        <button type="button" onClick={() => setRetry(retry + 1)}>
          Retry
        </button>
      </p>
    );
  if (loaded?.field !== field)
    return (
      <p className="deck-loading" role="status">
        Loading matched AERMOD runs · {done} of {indices.size}
      </p>
    );
  return <Analysis {...props} packed={loaded.packed} idx={required(indices, "grid")} />;
}

function Analysis({
  src,
  showPeaks,
  openPeaks,
  study,
  packed,
  idx,
  field,
  design,
  metric,
  start,
  full,
  usable,
  cut,
  selected,
  select,
  share,
  inspect,
}: Props & { packed: Packed; idx: WindowIndex }) {
  const params = new URLSearchParams(location.search);
  const key = params.get("effect");
  const axes = study === "axes",
    details = study !== "placement";
  const stages = axes ? axisSequence : detailKeys;
  const count = axes ? axisLabels.length : stageNames.length;
  const [effect, setEffect] = useState<Effect>(
    axes
      ? key && isAxisEffect(key)
        ? key
        : "ewAverage"
      : isEffect(key) && !isAxisEffect(key) && isStep(key) === details
        ? key
        : details
          ? "spacing"
          : "northAverage",
  );
  const initialCenter = params.get("center");
  const [mode, setMode] = useState<Center>(
    initialCenter === "original" || initialCenter === "northern" ? initialCenter : "average",
  );
  const geometry = details ? design.row_geometry : null;
  const separations = geometry?.centers_m
    .flatMap(([x, y], i, all) => all.slice(i + 1).map(([u, v]) => Math.round(Math.hypot(x - u, y - v))))
    .sort((a, b) => a - b);
  const sequence = useMemo<RunKey[]>(
    () => (!details ? [...templates] : mode === "average" ? stages : [...(axes ? axisPaths : paths)[mode]]),
    [details, mode, axes, stages],
  );
  const stageIndex = (k: RunKey) => stages.indexOf(k) % count;
  const label = (k: RunKey) => (details ? (axes ? axisLabels : stageNames)[stageIndex(k)] : templateName[k]);
  const color = (k: RunKey) => (details ? (axes ? axisColors : stageColors)[stageIndex(k)] : palette[k]);
  const pathCenter = (k: RunKey) => (stages.indexOf(k) < count ? "original" : "northern");
  const reference = (k: RunKey) => (axes ? axisPaths[pathCenter(k)][0] : stages[stages.indexOf(k) - 1]);
  const [tradeOnly, setTrade] = useState(params.get("homes") === "trade");
  const [search, setSearch] = useState("");
  const [aerial, setAerial] = useState(false);
  const [hover, setHover] = useState<number | null>(null);
  const [pins, setPins] = useState(true);
  const [preview, setPreview] = useState<RunKey | null>(null);
  const [page, setPage] = useState(0);
  const inventory = field.residential?.points ?? [];
  const specific = metric === "start";
  const quantiles = metric === "median" || metric === "p95";
  const profiles = useMemo(() => {
    const data = new Map<RunKey, Profile[]>();
    for (const [k, runs] of packed) data.set(k, summarize(runs, idx, full, cut, quantiles));
    return data;
  }, [packed, idx, full, cut, quantiles]);
  const rows = useMemo(
    () => comparePlacement(packed, profiles, metric, start, details ? mode : undefined, axes),
    [packed, profiles, metric, start, details, mode, axes],
  );
  const trade = useMemo(() => rows.filter((r) => r.trade), [rows]);
  const scope = tradeOnly ? trade : rows;
  const active = scope.find((r) => inventory[r.i][0] === selected);
  const group = active ? [active] : scope;
  const frequency = metric === "frequency";
  const scale = frequency ? 100 / full.length : 1 / idx.scale;
  const units = frequency ? "pp" : "µg/m³";
  const ranked = useMemo(
    () => [...scope].sort((a, b) => Math.abs(b.delta[effect]) - Math.abs(a.delta[effect]) || a.i - b.i),
    [scope, effect],
  );
  const matches = ranked.filter((r) => String(inventory[r.i][0]).includes(search.trim()));
  useEffect(() => {
    setPage(0);
    setHover(null);
  }, [ranked, search]);
  const higher = scope.filter((r) => r.delta[effect] > 0).length;
  const lower = scope.filter((r) => r.delta[effect] < 0).length;
  const cap = Math.abs(ranked[0]?.delta[effect] ?? 0);
  const n = design.north_m,
    e = design.east_m;
  const points = useMemo(() => {
    const points = new Map<RunKey, Point[]>();
    points.set("grid", field.sources_m ?? []);
    points.set("final", field.layouts?.find((l) => l.halls.length === design.halls)?.sources_m ?? []);
    for (const c of design.cases) points.set(c.case, c.sources_m);
    return points;
  }, [field, design]);
  const bounds = useMemo(() => {
    const nodes = sequence.flatMap((k) => required(points, k));
    const x = nodes.map((p) => p[0]),
      y = nodes.map((p) => -p[1]);
    const left = Math.min(...x) - 42,
      top = Math.min(...y) - 42;
    const width = Math.max(...x) - left + 42,
      height = Math.max(...y) - top + 42;
    return { viewBox: [left, top, width, height].join(" "), axes: `M${left} 0h${width} M0 ${top}v${height}` };
  }, [points, sequence]);
  const pair = effectPairs[effect];
  const visible = useMemo<RunKey[]>(() => {
    if (preview) return [preview];
    if (isAxisEffect(effect)) {
      const pairs =
        mode === "average"
          ? [...axisPairs(effect, "original"), ...axisPairs(effect, "northern")]
          : axisPairs(effect, mode);
      return [...new Set(pairs.flat())];
    }
    if (isStep(effect))
      return mode === "average"
        ? [...stepPair(effect, "original"), ...stepPair(effect, "northern")]
        : stepPair(effect, mode);
    return pair ?? ["grid", "north", "spread", "north-spread"];
  }, [preview, pair, effect, mode]);
  const center = field.geo_ref;
  const overview = {
    longitude: center.source_lon,
    latitude: center.source_lat,
    zoom: Math.min(12.3, Math.log2(Math.max(240, window.innerWidth - 65) / 0.09)),
    pitch: 0,
    bearing: 0,
  };
  const [camera, setCamera] = useState(() =>
    active
      ? { ...overview, longitude: inventory[active.i][1], latitude: inventory[active.i][2], zoom: 15 }
      : overview,
  );
  const locate = (r: Row) => {
    const [id, longitude, latitude] = inventory[r.i];
    select(id);
    setCamera({ ...overview, longitude, latitude, zoom: 15 });
  };
  const choose = (k: Effect) => {
    setEffect(k);
    setPreview(null);
    setPins(true);
  };
  // A 1° turn is almost invisible at the neighborhood scale. Preserve the
  // actual distances and let readers zoom to an end of the selected row.
  const moves = useMemo(() => {
    const lines: [Point, Point][] = [];
    if (!geometry || preview || !(isStep(effect) || isAxisEffect(effect))) return lines;
    for (const c of ["original", "northern"] as const) {
      if (mode !== "average" && mode !== c) continue;
      if (isAxisEffect(effect)) {
        for (const [start, end] of axisPairs(effect, c)) {
          for (let j = 0; j < design.halls; j++) {
            const mid = (k: RunKey): Point => {
              const row = required(points, k).slice(j * geometry.per_row, (j + 1) * geometry.per_row);
              return [
                row.reduce((s, p) => s + p[0], 0) / row.length,
                row.reduce((s, p) => s + p[1], 0) / row.length,
              ];
            };
            lines.push([mid(start), mid(end)]);
          }
        }
        continue;
      }
      const [a, b] = stepPair(effect, c).map((k) => required(points, k));
      if (effect === "hub") lines.push([a[design.main_units], b[design.main_units]]);
      for (let j = 0; j < design.halls; j++) {
        const start = j * geometry.per_row,
          end = start + geometry.per_row - 1;
        const mid = (p: Point[]): Point => [(p[start][0] + p[end][0]) / 2, (p[start][1] + p[end][1]) / 2];
        if (effect === "spacing") lines.push([mid(a), mid(b)]);
        if (effect === "orientation") for (let i = start; i <= end; i++) lines.push([a[i], b[i]]);
      }
    }
    return lines;
  }, [design, geometry, mode, effect, preview, points]);
  const zoomSources = () => {
    setPins(true);
    const nodes = visible.flatMap((k) => required(points, k));
    const xs = nodes.map((p) => p[0]),
      ys = nodes.map((p) => p[1]);
    const west = Math.min(...xs),
      east = Math.max(...xs),
      south = Math.min(...ys),
      north = Math.max(...ys);
    const [longitude, latitude] = geographic(field, [(west + east) / 2, (north + south) / 2]);
    const mpp = Math.max(
      (east - west) / Math.max(210, Math.min(window.innerWidth - 125, 720)),
      (north - south) / Math.max(200, Math.min(400, window.innerHeight * 0.37)),
    );
    setCamera({
      ...overview,
      longitude,
      latitude,
      zoom: Math.min(17, Math.log2((78271.5 * Math.cos((latitude * Math.PI) / 180)) / mpp)),
    });
  };
  const mapLayers = useMemo(
    () => [
      ...(aerial
        ? [
            rasterTileLayer(
              "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            ),
          ]
        : []),
      ...airBoundary(field),
      ...(pins && moves.length
        ? [
            new LineLayer<[Point, Point]>({
              id: "placement-moves",
              data: moves,
              getSourcePosition: (d) => geographic(field, d[0]),
              getTargetPosition: (d) => geographic(field, d[1]),
              getColor: [38, 59, 71, 180],
              getWidth: 1.25,
              widthUnits: "pixels",
            }),
          ]
        : []),
      ...(pins
        ? visible.map(
            (k) =>
              new ScatterplotLayer<Point>({
                id: `experiment-${k}`,
                data: required(points, k),
                getPosition: (p) => geographic(field, p),
                getFillColor: color(k),
                radiusUnits: "pixels",
                getRadius: (_, info) => (details && info.index === design.main_units ? 5 : 1.85),
                stroked: details,
                lineWidthUnits: "pixels",
                getLineWidth: (_, info) => (info.index === design.main_units ? 1 : 0.25),
                getLineColor: [255, 255, 255, 245],
              }),
          )
        : []),
      new ScatterplotLayer<Row>({
        id: "experiment-homes",
        data: [...ranked].reverse(),
        pickable: true,
        getPosition: (r) => [inventory[r.i][1], inventory[r.i][2]],
        radiusUnits: "pixels",
        getRadius: (r) => 2 + 3 * Math.sqrt(Math.abs(r.delta[effect]) / (cap || 1)),
        getFillColor: (r) => colors(r.delta[effect], cap),
        stroked: true,
        getLineColor: [35, 45, 50, 150],
        lineWidthUnits: "pixels",
        getLineWidth: 0.55,
        onHover: ({ object }) => setHover(object?.i ?? null),
        onClick: ({ object }) => {
          if (object) select(inventory[object.i][0]);
          return true;
        },
      }),
      ...(active
        ? [
            new ScatterplotLayer<Point>({
              id: "experiment-pin",
              data: [[inventory[active.i][1], inventory[active.i][2]]],
              getPosition: (p) => p,
              getRadius: 10,
              radiusUnits: "pixels",
              filled: false,
              stroked: true,
              getLineColor: [15, 28, 35],
              getLineWidth: 2,
              lineWidthUnits: "pixels",
            }),
          ]
        : []),
    ],
    [
      aerial,
      field,
      pins,
      visible,
      points,
      ranked,
      inventory,
      effect,
      cap,
      select,
      active,
      moves,
      details,
      design,
    ],
  );

  const links = new URLSearchParams(share);
  links.set("compare", study);
  if (details) links.set("center", mode);
  links.set("effect", effect);
  if (tradeOnly) links.set("homes", "trade");
  if (active) links.set("building", String(inventory[active.i][0]));
  links.delete("direction");
  const note = active ? `Building ${inventory[active.i][0]}` : `Mean across ${num(scope.length)} homes`;
  const dominance = effect === "dominance";
  const orderMode = axes
    ? (!dominance && !axisCards.some((k) => k === effect)) ||
      (effect === "bothAxes" && params.get("mode") === "direct")
    : !split.includes(effect) || (params.get("mode") === "direct" && ["total", "east"].includes(effect));
  const [directMode, setDirectMode] = useState(orderMode);
  if ((!details || axes) && directMode) links.set("mode", "direct");
  const chooseAxis = (k: Effect) => {
    choose(k);
    if (k !== "bothAxes") setDirectMode(k !== "dominance" && !axisCards.some((a) => a === k));
  };
  const cards: Effect[] = axes
    ? [...(directMode ? axisDirect : axisCards)]
    : details
      ? [...steps]
      : directMode
        ? direct
        : split;
  const read = (k: Effect) => mean(group, (r) => r.delta[k]) * scale;
  const strongerEW = axes ? scope.filter((r) => r.delta.dominance > 0).length : 0;
  const strongerNS = axes ? scope.filter((r) => r.delta.dominance < 0).length : 0;
  const shareOfChange =
    !axes && details && group.length && read("allRows") !== 0 ? read(effect) / read("allRows") : null;
  const strongest =
    !axes && details && effect !== "allRows"
      ? scope.filter(({ delta }) =>
          steps.every((k) => k === "allRows" || k === effect || Math.abs(delta[effect]) > Math.abs(delta[k])),
        ).length
      : 0;
  const card = (k: Effect) => (
    <button type="button" key={k} aria-pressed={effect === k} onClick={() => choose(k)}>
      <span>{effects[k]}</span>
      <b>
        {sign(read(k))} {units}
      </b>
    </button>
  );
  const probe = hover == null ? active : rows[hover];
  const focus = active ?? ranked[0];
  const at = (t: number) => hourLabel(idx.year, t);
  const download = () => {
    const keys = axes
      ? axisEffectsList
      : details
        ? steps
        : (Object.keys(effects) as Effect[]).filter((k) => !isStep(k) && !isAxisEffect(k));
    const exported = axes ? axisKeys : details ? allKeys : templates;
    const header = [
      "building_id",
      "longitude",
      "latitude",
      "pollutant",
      "statistic",
      "year",
      "month_0_all",
      "start_lst",
      "threshold_ug_m3",
      "complete_starts",
      "more_hits_lower_max",
      "raw_unit",
      "effect_unit",
      "center",
      ...exported,
      ...keys,
    ];
    const csv = [
      header.join(","),
      ...ranked.map((r) =>
        [
          ...inventory[r.i].slice(0, 3),
          airSpecies(field.pollutant),
          metric,
          idx.year,
          specific ? 0 : share.get("month"),
          specific ? hourInput(idx.year, start) : "",
          cut / idx.scale,
          full.length,
          r.trade,
          frequency ? "percent" : "ug/m3",
          frequency ? "pp" : "ug/m3",
          details ? mode : "",
          ...exported.map((k) => r.raw[k] * scale),
          ...keys.map((k) => r.delta[k] * scale),
        ].join(","),
      ),
    ];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv.join("\n")], { type: "text/csv;charset=utf-8" }));
    a.download = `${field.site}-${study}-${field.pollutant}-${metric}.csv`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  if (specific && !usable)
    return (
      <p className="air-note">
        This start has incomplete weather. Select a complete start to attribute the difference.
      </p>
    );
  if (!full.length) return <p className="air-note">No complete starts in this period.</p>;
  if (showPeaks && field.wind && field.residential)
    return (
      <PeakDrivers
        src={src}
        field={field}
        wind={field.wind}
        points={field.residential.points}
        idx={idx}
        packed={packed}
        profiles={profiles}
        rows={rows}
        full={full}
        mode={mode}
        setMode={setMode}
        tradeOnly={tradeOnly}
        setTrade={setTrade}
        selected={selected}
        select={select}
        share={share}
      />
    );
  return (
    <div className="placement">
      <p className="air-note">
        {axes && geometry ? (
          <>
            Start with {design.halls} east–west rows {geometry.compact_gap_m} m apart. Move each row to its
            inferred east–west position, its north–south position, or both. The fleet center stays fixed
            within each comparison. The rows do not rotate and {design.hub_id} stays in its grid slot.{" "}
          </>
        ) : geometry ? (
          <>
            The same {design.main_units} main generators form {design.halls} rows of {geometry.per_row}. Start
            with rows {geometry.compact_gap_m} m apart and generators {geometry.pitch_m} m apart along each
            row. Move the rows to the inferred hall positions, turn them {geometry.angle_deg}° from east, then
            move {design.hub_id} by {geometry.hub_move_m} m.
          </>
        ) : (
          <>
            Five configurations use the same {design.main_units + 1} generators. The center of the main
            generators moves {n} m north and {e} m east. Spreading includes the relative move of the hub
            generator ({design.hub_id}).
          </>
        )}{" "}
        <a href={axes ? "#axis-method" : "#placement-method"}>Method and run records</a>
      </p>
      <div className="win-metrics place-scope">
        <button
          type="button"
          aria-pressed={!tradeOnly}
          onClick={() => {
            setTrade(false);
            select(null);
          }}
        >
          All homes · {num(rows.length)}
        </button>
        <button
          type="button"
          aria-pressed={tradeOnly}
          onClick={() => {
            setTrade(true);
            select(null);
          }}
        >
          More hits, lower maximum · {num(trade.length)}
        </button>
        <a href={`?${links.toString()}#layout-model`}>Link to analysis</a>
      </div>
      <div className="air-note place-cohort">
        A hit means at least one hour reaches {num(cut / idx.scale)} µg/m³. The group compares the inferred
        layout with the grid across {num(full.length)} complete {specific ? "annual " : ""}starts.{" "}
        {frequency
          ? "Frequency is the share of starts with a hit. Changes are in percentage points (pp)."
          : "Peaks are modeled hourly contributions in µg/m³."}{" "}
        The threshold is an exploratory filter.
      </div>
      {!scope.length ? (
        <p className="air-note">No home meets both conditions. Select all homes or adjust the threshold.</p>
      ) : (
        <>
          <div className="place-heading">
            <strong>
              {note} · {metricLabels[metric]}
              {specific ? ` · ${at(start)}` : ""}
            </strong>
            {active && (
              <button type="button" onClick={() => select(null)}>
                Clear home
              </button>
            )}
            {details && (
              <label>
                Row centers
                <select
                  value={mode}
                  onChange={(ev) => {
                    setMode(ev.target.value as Center);
                    setPreview(null);
                  }}
                >
                  {(Object.keys(centers) as Center[]).map((k) => (
                    <option key={k} value={k}>
                      {centers[k]}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {(!details || axes) && (
              <label>
                Interaction{" "}
                <select
                  value={directMode ? "direct" : "split"}
                  onChange={(ev) => {
                    const direct = ev.target.value === "direct";
                    setDirectMode(direct);
                    choose(axes ? (direct ? "ewOnly" : "ewAverage") : direct ? "north" : "northAverage");
                  }}
                >
                  <option value="split">Split equally</option>
                  <option value="direct">Show separately</option>
                </select>
              </label>
            )}
          </div>
          <div className="place-cards">{cards.map(card)}</div>
          {axes && (
            <p className="air-note">
              {directMode
                ? "The two isolated effects plus their interaction add up to Hall spacing. Each isolated run starts from the close rows."
                : "The directional contributions average the two orders, splitting the interaction equally. Their sum is Hall spacing."}{" "}
              Values are calculated per home before averaging. Use Mapped effect to see either direction
              applied last.
            </p>
          )}
          {axes && (
            <div className="axis-balance">
              {field.wind && (
                <button type="button" onClick={openPeaks}>
                  Explain peak differences
                </button>
              )}
              <button type="button" aria-pressed={dominance} onClick={() => chooseAxis("dominance")}>
                Map the larger effect
              </button>
              <span>
                After splitting the interaction, east–west has the larger effect at <b>{num(strongerEW)}</b>{" "}
                homes and north–south at <b>{num(strongerNS)}</b>. Tied at{" "}
                {num(scope.length - strongerEW - strongerNS)}.
              </span>
            </div>
          )}
          {!axes && details && effect !== "allRows" && (
            <p className="air-note">
              {shareOfChange != null && shareOfChange > 0 && shareOfChange <= 1 && (
                <strong>
                  {effects[effect]} accounts for {num(100 * shareOfChange)}% of the net spreading change.{" "}
                </strong>
              )}
              {shareOfChange != null && shareOfChange < 0 && (
                <strong>This step offsets part of the change from the other steps. </strong>
              )}
              {shareOfChange != null && shareOfChange > 1 && (
                <strong>The other steps offset part of this change. </strong>
              )}
              {effects[effect]} has the largest absolute effect of the four steps at {num(strongest)} of{" "}
              {num(scope.length)} homes.
            </p>
          )}
          {!axes && (
            <p className="air-note">
              {details ? (
                <>
                  Each step starts from the previous one. Interactions count toward the later step.{" "}
                  {mode === "average"
                    ? "The mean of both centers adds up to Spreading in Shift vs spread."
                    : "The total is the change from the grid at this center."}
                </>
              ) : (
                <>
                  {directMode
                    ? "North only and spread only each start from the original grid. The interaction shows how much their combined change differs from their sum."
                    : "North and spreading each average the two orders of making those changes. Each gets half the interaction."}{" "}
                  The east shift comes last.
                </>
              )}
            </p>
          )}
          {axes && (
            <div className="row-breakdown">
              <table className="win-compare">
                <thead>
                  <tr>
                    <th>Effect ({units})</th>
                    <th>Original</th>
                    <th>North</th>
                    <th>Mean</th>
                  </tr>
                </thead>
                <tbody>
                  {axisEffectsList
                    .filter((k) => k !== "dominance")
                    .map((k) => (
                      <tr key={k} data-active={effect === k}>
                        <th>
                          <button
                            type="button"
                            aria-label={`Map ${effects[k]}`}
                            onClick={() => chooseAxis(k)}
                          >
                            {effects[k]}
                          </button>
                        </th>
                        {(["original", "northern", "average"] as const).map((c) => (
                          <td key={c} data-active={mode === c}>
                            {sign(mean(group, (r) => axisEffects((key) => r.raw[key], c)[k]) * scale)}
                          </td>
                        ))}
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          )}
          {details && !axes && (
            <div className="row-breakdown">
              <table className="win-compare">
                <thead>
                  <tr>
                    <th>Step ({units})</th>
                    <th>Original</th>
                    <th>North</th>
                    <th>Mean</th>
                  </tr>
                </thead>
                <tbody>
                  {steps.map((step) => (
                    <tr key={step} data-active={effect === step}>
                      <th>{effects[step]}</th>
                      {(["original", "northern", "average"] as const).map((c) => (
                        <td key={c} data-active={c === mode}>
                          {sign(mean(group, (r) => rowEffects((k) => r.raw[k], c)[step]) * scale)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className={axes ? "place-raw axis-raw" : "place-raw"}>
            {sequence.map((k) => (
              <button
                key={k}
                type="button"
                aria-pressed={preview === k}
                onClick={() => {
                  setPreview(preview === k ? null : k);
                  setPins(true);
                }}
              >
                {details && <span>{pathCenter(k) === "original" ? "Original" : "North"}</span>}
                <svg viewBox={bounds.viewBox} aria-hidden="true">
                  <path d={bounds.axes} stroke="#71827e" strokeWidth="6" opacity=".38" />
                  {required(points, k).map(([x, y], i) => (
                    <circle
                      key={`${x},${y}`}
                      cx={x}
                      cy={-y}
                      r={i === design.main_units ? 17 : 7}
                      fill={`rgb(${color(k).join(",")})`}
                    />
                  ))}
                </svg>
                <span>{label(k)}</span>
                <b>
                  {num(mean(group, (r) => r.raw[k]) * scale)} {frequency ? "%" : units}
                </b>
              </button>
            ))}
          </div>
          <small>
            Source positions at the same scale · north up. The large dot marks {design.hub_id}. Select an
            arrangement to isolate its markers.
          </small>
          <div className="place-heading">
            <strong>Map · {effects[effect]}</strong>
            <select
              aria-label="Mapped effect"
              value={effect}
              onChange={(ev) => {
                const k = ev.target.value as Effect;
                if (axes) return chooseAxis(k);
                choose(k);
                if (details) return;
                if (!split.includes(k)) setDirectMode(true);
                if (!direct.includes(k) && !order.includes(k)) setDirectMode(false);
              }}
            >
              {(axes
                ? axisEffectsList
                : details
                  ? cards
                  : [...new Set([...cards, ...split, ...direct, ...order])]
              ).map((k) => (
                <option key={k} value={k}>
                  {effects[k]}
                </option>
              ))}
            </select>
            <span>
              {dominance ? (
                <>
                  {num(higher)} east–west · {num(lower)} north–south · {num(scope.length - higher - lower)}{" "}
                  tied
                </>
              ) : (
                <>
                  {num(higher)} higher · {num(lower)} lower · {num(scope.length - higher - lower)} unchanged
                </>
              )}
            </span>
          </div>
          <p className="air-note">
            {effectNote[effect]}{" "}
            {effect === "spacing" && separations && (
              <>Distances between row centers are {separations.join(", ")} m. </>
            )}
            {effect === "orientation" && geometry && (
              <>
                The row ends move about{" "}
                {num(
                  (geometry.per_row - 1) *
                    geometry.pitch_m *
                    Math.sin((Math.abs(geometry.angle_deg) * Math.PI) / 360),
                )}{" "}
                m.{" "}
              </>
            )}
            {isAxisEffect(effect) && !dominance && (
              <b>
                {axisPairs(effect, "original")
                  .map(([a, b]) => `(${label(b)} − ${label(a)})`)
                  .reverse()
                  .join(effect === "axisInteraction" ? " − " : " and ")}{" "}
                · {centers[mode]}
              </b>
            )}
            {isStep(effect) && (
              <b>
                {stepPair(effect, "original").map(label).reverse().join(" − ")} · {centers[mode]}
              </b>
            )}
            {pair && (
              <b>
                {templateName[pair[1]]} − {templateName[pair[0]]}
              </b>
            )}
          </p>
          <div className="win-key">
            <div className="win-scale">
              <span>
                {dominance ? "North–south" : "Lower"} {sign(-cap * scale)}
              </span>
              <span>0</span>
              <span>
                {dominance ? "East–west" : "Higher"} {sign(cap * scale)} {units}
              </span>
            </div>
            <label>
              <input type="checkbox" checked={pins} onChange={(ev) => setPins(ev.target.checked)} /> Sources
            </label>
            <label>
              <input type="checkbox" checked={aerial} onChange={(ev) => setAerial(ev.target.checked)} />{" "}
              Aerial · Esri
            </label>
            <button type="button" onClick={zoomSources}>
              Zoom to sources
            </button>
            {geometry && effect === "orientation" && (
              <button
                type="button"
                onClick={() => {
                  setPins(true);
                  setPreview(null);
                  const k = mode === "northern" ? "north-apart" : "apart";
                  const [longitude, latitude] = geographic(field, required(points, k)[0]);
                  setCamera({ ...overview, longitude, latitude, zoom: 19.4 });
                }}
              >
                Inspect row angle
              </button>
            )}
            <button type="button" onClick={() => setCamera(overview)}>
              Reset
            </button>
          </div>
          {pins && (
            <div className="place-labels">
              {moves.length > 0 && (
                <span>
                  {axes || effect === "spacing"
                    ? "Lines join matching row centers"
                    : effect === "hub"
                      ? "Line joins hub positions"
                      : "Lines join matching engines"}
                </span>
              )}
              {visible.map((k) => (
                <span key={k}>
                  <i style={{ background: `rgb(${color(k).join(",")})` }} />
                  {details && `${pathCenter(k) === "original" ? "Original" : "North"} · `}
                  {label(k)}
                </span>
              ))}
            </div>
          )}
          <div className="deck-surface" role="figure" aria-label="Generator placement effects by dwelling">
            <DeckGL
              viewState={camera}
              layers={mapLayers}
              controller
              pickingRadius={3}
              onViewStateChange={(ev) => setCamera(ev.viewState as typeof camera)}
            >
              <MapView mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
            </DeckGL>
            <div className="deck-probe">
              {probe
                ? `Building ${inventory[probe.i][0]} · ${effects[effect]} ${sign(probe.delta[effect] * scale)} ${units}`
                : "Select a home to compare runs"}
            </div>
          </div>
          <div className="win-summary">
            {focus && (
              <div>
                <strong>
                  {active ? "Selected" : "Largest absolute change"} · {inventory[focus.i][0]}
                </strong>{" "}
                <button type="button" onClick={() => locate(focus)}>
                  Locate
                </button>
                <table className="win-compare">
                  <thead>
                    <tr>
                      <th>Configuration</th>
                      <th>{frequency ? "Hits" : "µg/m³"}</th>
                      <th>
                        {axes ? "vs close rows" : details ? "vs previous" : "vs grid"} ({units})
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {sequence.map((k) => (
                      <tr key={k}>
                        <th>
                          {details && `${pathCenter(k) === "original" ? "Original" : "North"} · `}
                          {label(k)}
                        </th>
                        <td>{num(focus.raw[k] * (frequency ? 1 : scale))}</td>
                        <td>
                          {details
                            ? stageIndex(k) === 0
                              ? "—"
                              : sign((focus.raw[k] - focus.raw[reference(k)]) * scale)
                            : sign((focus.raw[k] - focus.raw.grid) * scale)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p>
                  {details ? (
                    <>
                      {effects[effect]} · {centers[mode]} {sign(focus.delta[effect] * scale)} {units}
                    </>
                  ) : (
                    <>
                      North only {sign(focus.delta.north * scale)} · spread only{" "}
                      {sign(focus.delta.spread * scale)} · interaction {sign(focus.delta.interaction * scale)}{" "}
                      · east {sign(focus.delta.east * scale)} {units}
                    </>
                  )}
                </p>
                <details open={specific || metric === "maximum"}>
                  <summary>
                    {specific ? "Peak hour in this window" : "Highest hours across complete starts"}
                  </summary>
                  {sequence.map((k) => {
                    const profile = required(profiles, k)[focus.i];
                    const t = specific ? start : profile.firstMax;
                    const h = specific ? atStart(required(packed, k), focus.i, t).peakHour : profile.peakHour;
                    return (
                      <div key={k} className="driver-peak">
                        <b>
                          {details && `${pathCenter(k) === "original" ? "Original" : "North"} · `}
                          {label(k)} · {num((specific ? focus.raw[k] : profile.maximum) / idx.scale)} µg/m³
                        </b>
                        <div>
                          {h < 0
                            ? "No positive peak"
                            : `${at(h)} · wind from ${windText(field.wind?.[h] ?? null)}`}
                        </div>
                        {!specific && t >= 0 && (
                          <button
                            type="button"
                            onClick={() => {
                              select(inventory[focus.i][0]);
                              inspect(t);
                            }}
                          >
                            Inspect start · {at(t)} →
                          </button>
                        )}
                      </div>
                    );
                  })}
                </details>
              </div>
            )}
            <div>
              <div className="win-heading">
                <strong>{effects[effect]} · largest changes</strong>
                <button type="button" onClick={download}>
                  Export CSV
                </button>
              </div>
              <input
                type="search"
                value={search}
                placeholder="Building ID"
                aria-label="Find a building ID"
                onChange={(ev) => setSearch(ev.target.value)}
              />
              {matches.slice(page * 7, page * 7 + 7).map((r) => {
                const delta = r.delta[effect];
                return (
                  <button
                    type="button"
                    className="win-row"
                    key={r.i}
                    aria-pressed={r === active}
                    onClick={() => locate(r)}
                  >
                    <span>{inventory[r.i][0]}</span>
                    <span className="win-bar win-split">
                      <i
                        style={{
                          width: `${(50 * Math.abs(delta)) / (cap || 1)}%`,
                          marginLeft: `${50 + (Math.min(0, delta) * 50) / (cap || 1)}%`,
                          backgroundColor: `rgb(${colors(delta, cap).join(",")})`,
                        }}
                      />
                    </span>
                    <b>
                      {sign(delta * scale)} {units}
                    </b>
                  </button>
                );
              })}
              {matches.length ? (
                <div className="air-pages">
                  <button type="button" disabled={!page} onClick={() => setPage(page - 1)}>
                    Previous
                  </button>
                  {page + 1} / {Math.ceil(matches.length / 7)}
                  <button
                    type="button"
                    disabled={(page + 1) * 7 >= matches.length}
                    onClick={() => setPage(page + 1)}
                  >
                    Next
                  </button>
                </div>
              ) : (
                <p>No matching building.</p>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
