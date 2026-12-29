import { useState, useMemo, useEffect } from "react";
import DeckGL from "@deck.gl/react";
import { BitmapLayer, ScatterplotLayer } from "@deck.gl/layers";
import { Map as MapView } from "react-map-gl/maplibre";
import type { DispersionField, AxisCase } from "@watermark/core/feeds";
import { hourLabel } from "@watermark/core/airWindows";
import { sector, type Wind } from "@watermark/core/outageDrivers";
import type { PeakEvent, PeakFilters, Dimension } from "@watermark/core/peakDrivers";
import { geographic, airSpecies, type Point } from "@watermark/core/airLayouts";
import {
  raster,
  rowGaps,
  colors,
  overlapColors,
  contributions,
  type Replay,
  type Frame,
} from "@watermark/core/airPlumes";
import { windText } from "./OutageDrivers";
import { loadWindowBuffer } from "./loadWindowBuffer";
import { airBoundary } from "./airBoundary";

type Props = {
  src: string;
  hash: string;
  field: DispersionField;
  wind: Wind[];
  year: number;
  active: number | null;
  matches: PeakEvent[];
  groupEvents: PeakEvent[];
  westOnly: boolean;
  filters: PeakFilters;
  change: (k: Dimension, v: number) => void;
  filtered: boolean;
  select: (id: number) => void;
  linked: URLSearchParams;
};
const fmt = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 2 });
const rgb = (v: number[]) => `rgb(${v.join(",")})`;
const names = ["Row 1", "Row 2", "Row 3", "Hub"];
const layouts = ["East–west", "North–south"];
const pair = (north: boolean): AxisCase[] => (north ? ["north-ew", "north-ns"] : ["ew", "ns"]);

export default function PlumeReplay(props: Props) {
  const { src, hash } = props;
  const [solo, setSolo] = useState(() =>
    names.indexOf(new URLSearchParams(location.search).get("row") ?? ""),
  );
  const [data, setData] = useState<Replay>();
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const c = new AbortController();
    setFailed(false);
    loadWindowBuffer(src, { series_sha256: hash }, c.signal)
      .then((bytes) => setData(JSON.parse(new TextDecoder().decode(bytes))))
      .catch(() => {
        if (!c.signal.aborted) setFailed(true);
      });
    return () => c.abort();
  }, [src, hash, retry]);
  if (failed)
    return (
      <p role="alert">
        Could not verify the plume replays.{" "}
        <button type="button" onClick={() => setRetry(retry + 1)}>
          Retry
        </button>
      </p>
    );
  if (!data) return <p role="status">Loading row contributions…</p>;
  if (props.filtered && !props.matches.length) return <p>No plume episodes match the filters below.</p>;
  const match = props.filtered
    ? props.matches.reduce((a, b) => (Math.abs(a.amount * a.ties) >= Math.abs(b.amount * b.ties) ? a : b))
    : undefined;
  return (
    <Viewer
      {...props}
      solo={solo}
      setSolo={setSolo}
      data={data}
      key={match ? `${match.center}-${match.hour}-${match.i}` : "annual"}
      initial={match}
    />
  );
}

function Viewer({
  field,
  data,
  wind,
  year,
  active,
  select,
  linked,
  initial,
  solo,
  setSolo,
  westOnly,
  groupEvents,
  matches,
  filters,
  change,
  hash,
  src,
}: Props & { data: Replay; initial?: PeakEvent; solo: number; setSolo: (v: number) => void }) {
  const points = field.residential!.points;
  const design = field.placement!;
  const params = new URLSearchParams(location.search);
  const east = data.xy.flatMap(([x], j) => (x > 0 ? [j] : []));
  const west = data.xy.flatMap(([x], j) => (x < 0 ? [j] : []));
  const [north, setNorth] = useState(
    initial
      ? initial.center === "northern"
      : params.has("replay")
        ? params.get("replay") === "northern"
        : !westOnly,
  );
  const [layout, setLayout] = useState(params.get("plume") === "ns" ? 1 : 0);

  const [pinned, pin] = useState<number | null>(initial?.hour ?? null);
  const keys = pair(north);
  const j =
    active === null
      ? initial
        ? data.indices.indexOf(initial.i)
        : ((westOnly ? west : east)[0] ?? 0)
      : data.indices.indexOf(active);
  const id = (i: number) => points[data.indices[i]][0];
  const frame = (key: AxisCase, t: number) => data.frames.find((f) => f.case === key && f.hour === t)!;
  const peaks = keys.map((k) => data.hours[k][j][0]);
  const hour = pinned ?? peaks[params.get("peakOf") === "ns" ? 1 : 0];
  const frames = keys.map((k) => frame(k, hour));
  const shown = frames[layout];
  const parts = frames.map((f) => f.homes[j]);
  const totals = parts.map(contributions);
  const maxima = keys.map((k, i) => contributions(frame(k, peaks[i]).homes[j]).total);
  const at = (t: number) => hourLabel(year, t);
  const sum = (f: Frame, i: number) => contributions(f.homes[i]).total;
  const cut = useMemo(
    () => Math.max(...data.frames.flatMap((f) => f.homes.map((a) => contributions(a).total))) / 10,
    [data],
  );
  const strong = (i: number, includeSW = false) =>
    pair(true)
      .concat(pair(false))
      .filter((k) => k.endsWith("ew"))
      .every((k) => {
        const w = wind[data.hours[k][i][0]];
        return w && (sector(w[0]) === 6 || (includeSW && sector(w[0]) === 5)) && w[1] >= 6;
      });
  const westWind = east.filter((i) => strong(i, true));
  const samples = westWind.flatMap((i) =>
    [false, true].map((c) => {
      const [a, b] = pair(c),
        t = data.hours[a][i][0];
      return [
        sum(frame(a, t), i),
        sum(frame(b, t), i),
        frame(a, t).homes[i][2],
        frame(b, t).homes[i][2],
        sum(frame(b, data.hours[b][i][0]), i),
      ];
    }),
  );
  const mean = (k: number) => samples.reduce((s, r) => s + r[k], 0) / samples.length;
  const [x, y, n, m, step] = data.grid;
  const [lon, lat] = geographic(field, [x + ((n - 1) * step) / 2, y + ((m - 1) * step) / 2]);
  const overview = {
    longitude: lon,
    latitude: lat,
    zoom: Math.min(
      14,
      Math.log2(
        (Math.max(220, Math.min(950, window.innerWidth - 100)) * 78271 * Math.cos((lat * Math.PI) / 180)) /
          (n * step),
      ),
    ),
    pitch: 0,
    bearing: 0,
  };
  const [camera, setCamera] = useState(overview);
  const image = useMemo(() => {
    const canvas = document.createElement("canvas");
    const zoom = 5;
    canvas.width = n * zoom;
    canvas.height = m * zoom;
    const ctx = canvas.getContext("2d")!;
    const pixels = ctx.createImageData(canvas.width, canvas.height);
    pixels.data.set(raster(shown, n, m, solo, cut, zoom));
    ctx.putImageData(pixels, 0, 0);
    return canvas;
  }, [n, m, shown, solo, cut]);
  const sources = design.cases.find((c) => c.case === shown.case)!.sources_m;
  const groups = sources.map((_, i) => Math.floor(i / (design.main_units / 3)));
  const visible = data.indices.map((_, i) => i).filter((i) => !westOnly || west.includes(i));
  const matching = new Set(
    matches.filter((e) => e.hour === hour && e.center === (north ? "northern" : "original")).map((e) => e.i),
  );
  const layers = [
    new BitmapLayer({
      id: "row-overlap",
      image,
      bounds: [
        ...geographic(field, [x - step / 2, y - step / 2]),
        ...geographic(field, [x + (n - 0.5) * step, y + (m - 0.5) * step]),
      ] as [number, number, number, number],
    }),
    ...airBoundary(field),
    new ScatterplotLayer<Point>({
      id: "row-points",
      data: sources,
      getPosition: (p) => geographic(field, p),
      radiusUnits: "pixels",
      getRadius: 2.7,
      getFillColor: (_, o) =>
        [...colors[groups[o.index]], solo < 0 || solo === groups[o.index] ? 255 : 45] as [
          number,
          number,
          number,
          number,
        ],
      updateTriggers: { getFillColor: [solo] },
    }),
    new ScatterplotLayer<number>({
      id: "replay-homes",
      data: visible.filter((i) => i !== j).concat(j),
      pickable: true,
      getPosition: (i) => geographic(field, data.xy[i]),
      radiusUnits: "pixels",
      getRadius: (i) => (i === j ? 9 : westOnly && matching.has(data.indices[i]) ? 6 : 4),
      getFillColor: (i) =>
        i === j ? [17, 33, 42] : westOnly && matching.has(data.indices[i]) ? [255, 228, 70] : [255, 255, 255],
      stroked: true,
      lineWidthUnits: "pixels",
      getLineWidth: 2,
      getLineColor: (i) => (i === j ? [255, 255, 255] : [17, 33, 42]),
      onClick: ({ object }) => {
        if (object != null) {
          pin(null);
          select(id(object));
        }
        return true;
      },
    }),
  ];
  const link = new URLSearchParams(linked);
  for (const k of [...link.keys()]) if (k.startsWith("peak_")) link.delete(k);
  if (solo >= 0) link.set("row", names[solo]);
  else link.delete("row");
  link.set("building", String(id(j)));
  link.set("replay", north ? "northern" : "original");
  link.set("plume", layout ? "ns" : "ew");
  link.set("peakOf", hour === peaks[1] ? "ns" : "ew");
  const source = new URL(`${hash}.bin`, new URL(src, location.href));
  const westCount = west.filter((i) => {
    const w = wind[data.hours.ew[i][0]];
    return w && sector(w[0]) === 2;
  }).length;
  const eastDistances = westWind.map((i) => data.xy[i][0]);
  const ys = sources.slice(0, -1).map((p) => p[1]);
  const weather = wind[hour];
  const main = sources.slice(0, design.main_units);
  const dx = data.xy[j][0] - main.reduce((v, s) => v + s[0], 0) / main.length;
  const dy = data.xy[j][1] - main.reduce((v, s) => v + s[1], 0) / main.length;
  const bearing = ((Math.atan2(dx, dy) * 180) / Math.PI + 360) % 360;
  const offset = weather ? Math.abs(((weather[0] + 360 - bearing) % 360) - 180) : null;
  const major = totals[0].total - totals[1].total;
  return (
    <section className="plume">
      {westOnly ? (
        <WestStudy
          data={data}
          field={field}
          events={groupEvents}
          matches={matches}
          filters={filters}
          change={change}
          count={west.length}
          year={year}
          wind={wind}
          active={active}
          solo={solo}
          setSolo={setSolo}
        />
      ) : (
        <>
          <h3>Where the generator plumes overlap</h3>
          <p>
            {east.length} buildings lie east of the model origin and {west.length} west. At both fleet
            centers, {westWind.length} eastern buildings reach their east–west peak in winds from the west or
            southwest at ≥6 m/s. Of these, {east.filter((i) => strong(i)).length} peak in the west sector at
            both centers. At the original center, {westCount} western buildings peak in winds from the east.
          </p>
          {samples.length > 0 && (
            <p>
              The {westWind.length} eastern buildings sit {fmt(Math.round(Math.min(...eastDistances)))}–
              {fmt(Math.round(Math.max(...eastDistances)))} m east of the origin, downwind of all three rows.
              Across both centers, the mean at those same hours falls from <b>{fmt(mean(0))}</b> to{" "}
              <b>{fmt(mean(1))} µg/m³</b> with north–south spacing. Row 3 alone falls from {fmt(mean(2))} to{" "}
              {fmt(mean(3))} µg/m³. The other two rows stay close together. Allowing the north–south peak to
              occur at a different hour brings its mean back to {fmt(mean(4))} µg/m³.
            </p>
          )}
        </>
      )}
      <div className="peak-tools">
        <label>
          Building{" "}
          <select
            value={j}
            onChange={(e) => {
              pin(null);
              select(id(Number(e.target.value)));
            }}
          >
            {data.indices.map(
              (i, r) =>
                visible.includes(r) && (
                  <option value={r} key={i}>
                    #{r + 1} · {id(r)} · {data.xy[r][0] > 0 ? "East" : "West"}
                  </option>
                ),
            )}
          </select>
        </label>
        <label>
          Replay center{" "}
          <select
            value={Number(north)}
            onChange={(e) => {
              pin(null);
              setNorth(e.target.value === "1");
            }}
          >
            <option value={1}>Northern</option>
            <option value={0}>Original</option>
          </select>
        </label>
        <a href={`?${link}#layout-model`}>Link to replay</a>
      </div>
      <div className="peak-tools">
        <strong>Hold weather fixed at</strong>
        {peaks.map((t, k) => (
          <button key={keys[k]} type="button" aria-pressed={hour === t} onClick={() => pin(t)}>
            {layouts[k]} peak · {at(t)}
          </button>
        ))}
      </div>
      <div className="peak-stat">
        <strong>
          {at(hour)} · wind from {windText(wind[hour])}
        </strong>
        <span>{year} · local standard time</span>
        {offset !== null && (
          <span>
            Building {id(j)} is {fmt(Math.round(Math.hypot(dx, dy)))} m from the main fleet center at{" "}
            {fmt(bearing)}° · {fmt(offset)}° off the downwind direction
          </span>
        )}
      </div>
      <div className="peak-tools">
        <strong>Map spacing</strong>
        {layouts.map((v, k) => (
          <button key={v} type="button" onClick={() => setLayout(k)} aria-pressed={layout === k}>
            {v}
          </button>
        ))}
        <button type="button" onClick={() => setCamera(overview)}>
          Reset view
        </button>
      </div>
      <div className="peak-tools">
        <button type="button" aria-pressed={solo === -1} onClick={() => setSolo(-1)}>
          Row overlap
        </button>
        {names.map((v, i) => (
          <button
            key={v}
            type="button"
            aria-pressed={solo === i}
            onClick={() => setSolo(i === solo ? -1 : i)}
          >
            <i style={{ background: rgb(colors[i]) }} />
            {v}
          </button>
        ))}
      </div>
      <div
        className="deck-surface"
        role="figure"
        aria-label={`${layouts[layout]} generator row plume contributions`}
      >
        <DeckGL
          controller
          viewState={camera}
          onViewStateChange={(e) => setCamera(e.viewState as typeof camera)}
          layers={layers}
          pickingRadius={3}
        >
          <MapView mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
        </DeckGL>
        {weather && (
          <div className="plume-vector">
            <b style={{ transform: `rotate(${weather[0] + 180 - camera.bearing}deg)` }}>↑</b> Wind travel ·{" "}
            {weather[1]} m/s
          </div>
        )}
      </div>
      <div className="peak-stat" aria-live="polite">
        Building {id(j)} · {fmt(totals[layout].total)} µg/m³ total · {fmt(Math.max(...ys) - Math.min(...ys))}{" "}
        m between outer rows
      </div>
      {westOnly && (
        <small>
          Black marks the displayed home. Yellow marks other matching homes with this peak hour at this
          center. White marks the remaining western homes. Select a home to focus the analysis.
        </small>
      )}
      <div className="peak-tools">
        {solo < 0 ? (
          <>
            {overlapColors.map((v, i) => (
              <span key={rgb(v)}>
                <i style={{ background: rgb(v) }} />
                {i + 1} {i ? "rows" : "row"}
              </span>
            ))}{" "}
            each ≥{fmt(cut)} µg/m³
          </>
        ) : (
          <span>
            {names[solo]} · darker shading means a larger contribution. Shading saturates at{" "}
            {fmt((225 / 110) ** 2 * cut)} µg/m³.
          </span>
        )}
      </div>
      <small>
        Select a building to jump to its peak. The overlap cutoff is 10% of the highest replayed building
        total, for display only. Unshaded areas can have lower contributions or lie outside the {step} m grid.
        The hub is excluded from the row count.
      </small>
      <h4>
        Building {id(j)} · {airSpecies(field.pollutant)} at {at(hour)} (µg/m³)
      </h4>
      <table className="win-compare">
        <thead>
          <tr>
            <th>Source</th>
            {layouts.map((l) => (
              <th key={l}>{l}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {names.map((v, i) => (
            <tr key={v}>
              <th>
                <i style={{ background: rgb(colors[i]) }} />
                {v}
                <small>{data.groups[i]}</small>
              </th>
              {parts.map((a, k) => (
                <td key={keys[k]}>
                  {fmt(a[i])}
                  <div
                    style={{
                      background: rgb(colors[i]),
                      width: `${(100 * a[i]) / Math.max(...maxima)}%`,
                      height: 5,
                    }}
                  />
                </td>
              ))}
            </tr>
          ))}
          <tr>
            <th>Same-hour total</th>
            {totals.map((a, i) => (
              <td key={keys[i]}>
                <b>{fmt(a.total)}</b>
              </td>
            ))}
          </tr>
          <tr>
            <th>Other two rows¹</th>
            {totals.map((a, i) => (
              <td key={keys[i]}>{fmt(a.other)}</td>
            ))}
          </tr>
          <tr>
            <th>Annual peak</th>
            {maxima.map((v, i) => (
              <td key={keys[i]}>
                {fmt(v)}
                <small>{at(peaks[i])}</small>
              </td>
            ))}
          </tr>
        </tbody>
      </table>
      <p>
        North–south spacing gives a {fmt(Math.abs(major))} µg/m³ {major >= 0 ? "lower" : "higher"} total this
        hour. Comparing each layout’s own peak, the difference is {fmt(Math.abs(maxima[0] - maxima[1]))} µg/m³{" "}
        {maxima[0] >= maxima[1] ? "lower" : "higher"}.
      </p>
      <small>
        ¹ Sum of the two smaller main rows at this hour. The table uses discrete AERMOD building results. Map
        colors interpolate a separate grid. These are inferred layouts with all units running and no
        background. The replay opens on a matching peak when filtered. Its controls explore both layouts
        independently of the charts below. <a href="#row-plume-method">Method</a> ·{" "}
        <a href={source.href} download>
          Download replay data (deflated JSON)
        </a>
      </small>
    </section>
  );
}

const totalOf = (a: number[]) => a.reduce((s, v) => s + v, 0);
const signed = (n: number) => (n > 0 ? "+" : "") + fmt(n);
function WestStudy({
  field,
  data,
  events,
  matches,
  filters,
  change,
  count,
  year,
  wind,
  active,
  solo,
  setSolo,
}: Pick<Props, "field" | "matches" | "filters" | "change" | "year" | "wind" | "active"> & {
  data: Replay;
  events: PeakEvent[];
  count: number;
  solo: number;
  setSolo: (v: number) => void;
}) {
  const east = events.filter((e) => e.dir === 2);
  const centers = ["ew", "north-ew"].map((k) => {
    const main = field.placement!.cases.find((c) => c.case === k)!.sources_m.slice(0, -1);
    return [0, 1].map((a) => main.reduce((s, p) => s + p[a], 0) / main.length);
  });
  const bearings = new Map<string, number>();
  for (const e of east) {
    const [x, y] = data.xy[data.indices.indexOf(e.i)];
    const [cx, cy] = centers[e.center === "original" ? 0 : 1];
    const bearing = (Math.atan2(x - cx, y - cy) * 180) / Math.PI;
    bearings.set(`${e.i}/${e.center}/${e.hour}`, Math.abs(((wind[e.hour]![0] + 360 - bearing) % 360) - 180));
  }
  const eastRows = rowGaps(data, east, count).peak;
  const sum = (a: PeakEvent[]) => a.reduce((s, e) => s + e.amount, 0);
  const pct = (v: number) => (Number.isFinite(v) ? `${fmt(100 * v)}%` : "unavailable");
  const report = rowGaps(data, matches, active === null ? count : 1);
  const net = totalOf(report.peak);
  const at = (t: number) => hourLabel(year, t);
  const hours = new Map<
    number,
    { homes: Set<number>; starts: Set<number>; net: number; centers: Set<string> }
  >();
  for (const ep of report.episodes) {
    const h = ep.event.hour;
    const group = hours.get(h) ?? {
      centers: new Set<string>(),
      homes: new Set<number>(),
      starts: new Set<number>(),
      net: 0,
    };
    for (const i of ep.homes) group.homes.add(i);
    for (const t of ep.starts) group.starts.add(t);
    group.centers.add(ep.event.center);
    group.net += ep.net;
    hours.set(h, group);
  }
  const ranked = [...hours].sort((a, b) => Math.abs(b[1].net) - Math.abs(a[1].net));
  const selected = new Set(matches.map((e) => e.i));
  const day = (d: number) => at(d * 24).split(",")[0];
  const best = report.starts.filter(([, v]) => Math.abs(v - report.starts[0][1]) < 1e-6);
  const top = best.map(([t]) => t).sort((a, b) => a - b);
  return (
    <div className="west-study">
      <h3>Why the western homes peak in easterly winds</h3>
      <p>
        Across all {count} western homes, winds from the east (67.5° to under 112.5°) account for{" "}
        <b>{pct(sum(east) / sum(events))}</b> of the annual peak gap. Of that contribution,{" "}
        {pct(sum(east.filter((e) => e.speed === 3)) / sum(east))} comes from winds of at least 6 m/s. The
        original fleet center accounts for {pct(sum(east.filter((e) => e.center === "original")) / sum(east))}{" "}
        of the easterly contribution.
      </p>
      <p>
        {bearings.size > 0 && (
          <>
            In the {bearings.size} easterly building and center comparisons, the largest angle between wind
            travel and the line from the fleet center to the home was {fmt(Math.max(...bearings.values()))}°.
            Row 3 accounts for <b>{pct(eastRows[2] / totalOf(eastRows))}</b> of the easterly gap.{" "}
          </>
        )}
        East winds carry the three closely spaced plumes west along the rows. North–south separation moves Row
        3 south of the other two. A different wind can bring it back over a building later. Select a row below
        to see its plume.
      </p>
      <div className="peak-stat">
        <b>
          {selected.size} matching {selected.size === 1 ? "home" : "homes"} · {hours.size} peak{" "}
          {hours.size === 1 ? "hour" : "hours"} · {report.starts.length}{" "}
          {report.starts.length === 1 ? "start" : "starts"}
        </b>
        <strong>
          {signed(net)} µg/m³ {active === null ? "group mean" : "at selected home"}
        </strong>
      </div>
      <table className="win-compare">
        <thead>
          <tr>
            <th>Map a source</th>
            <th>Same hour</th>
            <th>Separate peaks</th>
          </tr>
        </thead>
        <tbody>
          {names.map((v, i) => (
            <tr key={v}>
              <th>
                <button type="button" aria-pressed={solo === i} onClick={() => setSolo(solo === i ? -1 : i)}>
                  <i style={{ background: rgb(colors[i]) }} />
                  Trace {v}
                </button>
              </th>
              <td>{signed(report.same[i])}</td>
              <td>{signed(report.peak[i])}</td>
            </tr>
          ))}
          <tr>
            <th>Total · µg/m³</th>
            <td>{signed(totalOf(report.same))}</td>
            <td>
              <b>{signed(net)}</b>
            </td>
          </tr>
        </tbody>
      </table>
      <small>
        Positive values favor north–south spacing. Same hour compares both layouts at the higher peak.
        Separate peaks uses each layout’s own maximum. Both columns split each center’s half of the gap across
        tied 18-hour starts and keep the denominator at {active === null ? count : 1}{" "}
        {active === null ? "homes" : "home"}. These are contributions to the gap. The replay below shows
        individual concentrations.
      </small>
      <h4>Which 18-hour starts capture these peaks?</h4>
      <div className="peak-tools">
        {report.days.slice(0, 4).map(([d, v]) => (
          <button key={d} type="button" aria-pressed={filters.day === d} onClick={() => change("day", d)}>
            {day(d)} starts · {signed(v)}
          </button>
        ))}
        {filters.day >= 0 && !report.days.some(([d]) => d === filters.day) && (
          <button type="button" onClick={() => change("day", filters.day)}>
            Clear day
          </button>
        )}
        <label>
          Exact start{" "}
          <select value={filters.start} onChange={(e) => change("start", Number(e.target.value))}>
            <option value={-1}>All matching starts</option>
            {[...report.starts]
              .sort((a, b) => a[0] - b[0])
              .map(([t, v]) => (
                <option key={t} value={t}>
                  {at(t)} · {signed(v)}
                </option>
              ))}
          </select>
        </label>
      </div>
      <p>
        Largest start contribution · <b>{signed(best[0][1])} µg/m³</b>{" "}
        {top.length === 1 ? (
          at(top[0])
        ) : top.at(-1)! - top[0] + 1 === top.length ? (
          <>
            {at(top[0])} through {at(top[top.length - 1])} ({top.length} tied starts)
          </>
        ) : (
          <>across {top.length} tied starts</>
        )}
        . Times are local standard time. Overlapping windows can contain the same hour.
      </p>
      <div className="peak-tools">
        {filters.hour >= 0 && (
          <button type="button" onClick={() => change("hour", filters.hour)}>
            Clear peak hour
          </button>
        )}
      </div>
      <div className="peak-scroll">
        <table className="win-compare">
          <thead>
            <tr>
              <th>Peak hour · center</th>
              <th>Wind from</th>
              <th>Homes</th>
              <th>Starts</th>
              <th>Gap · µg/m³</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map(([h, g]) => (
              <tr key={h}>
                <th>
                  <button type="button" aria-pressed={filters.hour === h} onClick={() => change("hour", h)}>
                    {at(h)}
                  </button>
                  <small>{g.centers.size > 1 ? "Both" : [...g.centers][0]}</small>
                </th>
                <td>{windText(wind[h])}</td>
                <td>{g.homes.size}</td>
                <td>{g.starts.size}</td>
                <td>{signed(g.net)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <small>
        Select a peak hour to isolate its homes and start times on both maps. Day and hour totals are two
        views of the same difference. Wind is measured at the peak hour.
      </small>
      <h4>Replay a western building</h4>
    </div>
  );
}
