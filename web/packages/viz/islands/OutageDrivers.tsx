import DeckGL from "@deck.gl/react";
import { ScatterplotLayer } from "@deck.gl/layers";
import { useMemo, useState } from "react";
import { Map as MapView } from "react-map-gl/maplibre";
import { airSpecies, geographic, type LayoutCase, type Point } from "@watermark/core/airLayouts";
import { hourLabel } from "@watermark/core/airWindows";
import type { DispersionField, WindowIndex } from "@watermark/core/feeds";
import {
  directions,
  levels,
  thresholdCounts,
  bands,
  blocks,
  sector,
  allWinds,
  explain,
  crossings,
  peakHour,
  type Pair,
  type Filter,
  type Source,
  type Wind,
} from "@watermark/core/outageDrivers";
import { airBoundary } from "./airBoundary";
import "./OutageDrivers.css";

const num = (n: number) => n.toLocaleString("en-US", { maximumFractionDigits: Math.abs(n) < 1 ? 5 : 2 });
const sign = (n: number) => (n > 0 ? "+" : "") + num(n);
export const windText = (wind: Wind) =>
  wind ? `${directions[sector(wind[0])]} · ${wind[0]}° · ${wind[1]} m/s` : "No wind available";
const median = (v: number[]) => {
  const sorted = v.sort((a, b) => a - b),
    m = sorted.length / 2;
  return (sorted[Math.floor(m)] + sorted[Math.ceil(m) - 1]) / 2;
};
type Props = {
  field: DispersionField;
  idx: WindowIndex;
  layouts: LayoutCase[];
  halls: number;
  wind: Wind[];
  layout: Source;
  grid: Source;
  pairs: Pair[];
  complete: number[];
  cut: number;
  selected: number | null;
  select: (id: number | null) => void;
  inspect: (t: number, factor: number, back: string) => void;
  share: URLSearchParams;
};
type Bin = { added: number; removed: number };

function Breakdown({
  title,
  labels,
  bins,
  active,
  change,
  denoms,
}: {
  title: string;
  labels: string[];
  bins: Bin[];
  active: number;
  change: (i: number) => void;
  denoms?: number[];
}) {
  const max = Math.max(1, ...bins.flatMap((b) => [b.added, b.removed]));
  return (
    <section>
      <h4>{title}</h4>
      {bins.map(({ added, removed }, i) => {
        const label = `${labels[i]} · ${num(added)} added, ${num(removed)} removed · net ${sign(added - removed)}${denoms ? ` over ${denoms[i]} starts` : ""}`;
        return (
          <button
            type="button"
            key={labels[i]}
            title={label}
            aria-label={label}
            aria-pressed={active === i}
            onClick={() => change(i === active ? -1 : i)}
          >
            <span>{labels[i]}</span>
            <span className="driver-bars">
              <i style={{ width: `${(50 * removed) / max}%`, right: "50%" }} />
              <i style={{ width: `${(50 * added) / max}%`, left: "50%" }} />
            </span>
            <b>{denoms ? (denoms[i] ? sign((added - removed) / denoms[i]) : "—") : sign(added - removed)}</b>
          </button>
        );
      })}
    </section>
  );
}

export default function OutageDrivers({
  field,
  idx,
  layouts,
  halls,
  wind,
  layout,
  grid,
  pairs,
  complete,
  cut,
  selected,
  select,
  inspect,
  share,
}: Props) {
  const query = new URLSearchParams(location.search);
  const read = (k: string, n: number) => {
    const a = Number(query.get(k));
    return query.has(k) && Number.isInteger(a) && a >= 0 && a < n ? a : -1;
  };
  const [filter, setFilter] = useState<Filter>(() => ({
    dir: read("from", 8),
    speed: read("speed", 4),
    block: read("block", 8),
  }));
  const [tradeOnly, setTrade] = useState(
    query.get("homes") !== "all" && halls === 3 && (!selected || query.get("homes") === "trade"),
  );
  const [probe, setProbe] = useState("");
  const [search, setSearch] = useState("");
  const [showSources, setSources] = useState(true);
  const inventory = field.residential?.points ?? [];
  const all = useMemo(
    () => crossings(layout, grid, idx.starts, complete, cut, pairs),
    [layout, grid, idx, complete, cut, pairs],
  );
  const trade = useMemo(() => all.filter((r) => r.trade), [all]);
  const scope = tradeOnly ? trade : all;
  const chosen = scope.find((r) => inventory[r.index][0] === selected)?.index ?? null;
  const [factor, setFactor] = useState(() => levels.find((x) => x === Number(query.get("factor"))) ?? 1);
  const thresholds = useMemo(
    () =>
      thresholdCounts(
        chosen === null ? scope.map((r) => r.index) : [chosen],
        layout,
        grid,
        idx.starts,
        complete,
        cut,
      ),
    [scope, chosen, layout, grid, idx, complete, cut],
  );
  const measured = useMemo(() => {
    if (factor === 1) return scope;
    const other = crossings(layout, grid, idx.starts, complete, cut * factor, pairs);
    return scope.map((r) => other[r.index]);
  }, [scope, layout, grid, idx, complete, cut, factor, pairs]);
  const result = useMemo(
    () => explain(measured, layout, grid, idx.starts, wind, filter, chosen),
    [measured, layout, grid, idx, wind, filter, chosen],
  );
  const active = result.points.find((r) => r.index === chosen);
  const focus = chosen !== null ? inventory[chosen] : undefined;
  const denominators = Array<number>(8).fill(0);
  for (const t of complete) denominators[Math.floor((t % 24) / 3)]++;
  const cap = Math.max(1, ...result.points.map((r) => Math.abs(r.net)));
  const origin = field.geo_ref;
  const view = {
    latitude: origin.source_lat,
    longitude: origin.source_lon,
    zoom: Math.min(12.35, Math.log2(Math.max(240, window.innerWidth - 65) / 0.09)),
    pitch: 0,
    bearing: 0,
  };
  const [camera, setCamera] = useState(view);
  const layers = useMemo(() => {
    const marks = (id: string, data: Point[], color: [number, number, number]) =>
      new ScatterplotLayer<Point>({
        id,
        data,
        getPosition: (p) => geographic(field, p),
        getRadius: 4,
        radiusMinPixels: 1,
        radiusMaxPixels: 2.4,
        getFillColor: color,
      });
    return [
      ...airBoundary(field),
      ...(showSources
        ? [
            marks("original", layouts[0].points, [42, 49, 60]),
            marks("inferred", layouts[halls].points, [114, 57, 180]),
          ]
        : []),
      new ScatterplotLayer<(typeof result.points)[number]>({
        id: "driver-homes",
        data: [...result.points].sort((a, b) => Math.abs(a.net) - Math.abs(b.net)),
        pickable: true,
        getPosition: (r) => [inventory[r.index][1], inventory[r.index][2]],
        radiusUnits: "pixels",
        getRadius: (r) => 2 + 3 * Math.sqrt(Math.abs(r.net) / cap),
        getFillColor: (r) =>
          r.net === 0
            ? [160, 161, 163, 150]
            : r.net > 0
              ? [189, 62, 9, 110 + 145 * Math.sqrt(r.net / cap)]
              : [16, 92, 161, 110 + 145 * Math.sqrt(-r.net / cap)],
        stroked: true,
        lineWidthUnits: "pixels",
        getLineWidth: 0.5,
        getLineColor: [255, 255, 255],
        onHover: ({ object: r }) =>
          setProbe(r ? `Building ${inventory[r.index][0]} · ${sign(r.net)} starts` : ""),
        onClick: ({ object: r }) => {
          if (r) select(inventory[r.index][0]);
          return true;
        },
      }),
      ...(focus
        ? [
            new ScatterplotLayer({
              id: "driver-selected",
              data: [[focus[1], focus[2]]],
              getPosition: (p: number[]) => [p[0], p[1]],
              filled: false,
              stroked: true,
              getLineColor: [11, 29, 36],
              getRadius: 10,
              radiusUnits: "pixels",
              getLineWidth: 2,
              lineWidthUnits: "pixels",
            }),
          ]
        : []),
    ];
  }, [result, cap, focus, layouts, field, inventory, halls, showSources, select]);
  function locate(i: number) {
    const [id, lon, lat] = inventory[i];
    select(id);
    setCamera({ ...view, longitude: lon, latitude: lat, zoom: 15 });
  }
  const at = (t: number) => hourLabel(idx.year, t);
  const { added, removed } = result.total;
  const totalCount = chosen === null ? scope.length : 1;
  const links = new URLSearchParams(share);
  links.set("drivers", "1");
  links.set("factor", String(factor));
  links.set("homes", tradeOnly ? "trade" : "all");
  if (chosen === null) links.delete("building");
  for (const [key, v] of [
    ["from", filter.dir],
    ["speed", filter.speed],
    ["block", filter.block],
  ] as const)
    if (v >= 0) links.set(key, String(v));
  const events = [...result.events].sort((a, b) => b.net - a.net || a.start - b.start);
  const plus = events[0],
    minus = events.find((e) => e.net === events.at(-1)?.net);
  const peak = (i: number, base: boolean) => {
    const stats = base ? pairs[i].baseline : pairs[i].stats;
    const t = stats?.firstMax ?? -1;
    const h = peakHour(base ? grid : layout, i * idx.starts, t);
    return { start: t, h, value: (stats?.maximum ?? 0) / idx.scale };
  };
  const ranked = result.points
    .filter((p) => String(inventory[p.index][0]).includes(search.trim()))
    .sort((a, b) => Math.abs(b.net) - Math.abs(a.net) || a.index - b.index);
  function openEvent(e: typeof plus) {
    select(inventory[e.home][0]);
    inspect(e.start, factor, links.toString());
  }
  const examples = (e: typeof plus, label: string) =>
    e && (
      <button type="button" onClick={() => openEvent(e)}>
        {label} · {at(e.start)} · {sign(e.net)} {chosen === null ? "homes" : "hit"} →
      </button>
    );
  return (
    <div className="drivers">
      <div className="win-metrics">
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
        <button
          type="button"
          aria-pressed={!tradeOnly}
          onClick={() => {
            setTrade(false);
            select(null);
          }}
        >
          All homes · {num(all.length)}
        </button>
        <button type="button" onClick={() => setFilter(allWinds)}>
          Reset conditions
        </button>
        <a href={`?${links.toString()}#layout-model`}>Link to analysis</a>
      </div>
      <p className="air-note">
        {layouts[halls].name} vs uniform grid · {airSpecies(field.pollutant)} ≥ {num(cut / idx.scale)} µg/m³ ·{" "}
        {num(complete.length)} complete starts per home.{" "}
        {layouts[halls].points.length === layouts[0].points.length
          ? "The same fleet moves from a compact grid to separated rows. A home can be downwind of a row more often while fewer plumes overlap at its highest hour."
          : "Both the number of generators and their positions change."}{" "}
        <a href="#peak-wind">How to read this</a>
      </p>
      {!scope.length ? (
        <p className="air-note">No homes match both conditions. Choose all homes or adjust the threshold.</p>
      ) : (
        <>
          <div className="driver-level">
            <strong>
              Net hits at higher thresholds · {focus ? `Building ${focus[0]}` : `${num(scope.length)} homes`}
            </strong>
            <div>
              {thresholds.map(({ factor: f, before, after }) => (
                <button type="button" key={f} aria-pressed={factor === f} onClick={() => setFactor(f)}>
                  {num((f * cut) / idx.scale)} µg/m³
                  <b style={{ color: after > before ? "#aa3809" : after < before ? "#105ca1" : "inherit" }}>
                    {sign(after - before)}
                  </b>
                  <small>
                    {num(before)} → {num(after)}
                  </small>
                </button>
              ))}
            </div>
            <small>
              Grid → layout across all complete starts. Choose a level to update the charts and map while
              keeping these homes fixed.
            </small>
          </div>
          <div className="driver-title">
            <strong>
              {num((cut * factor) / idx.scale)} µg/m³ ·{" "}
              {focus ? `Building ${focus[0]}` : `${num(totalCount)} homes`} · {sign(added - removed)} net{" "}
              {chosen === null ? "home-start pairs" : "starts"} ·{" "}
              {sign((100 * (added - removed)) / (complete.length * totalCount))} pp
            </strong>
            {focus && (
              <button type="button" onClick={() => select(null)}>
                Clear home
              </button>
            )}
          </div>
          <div className="driver-key">
            <b>{num(removed)} removed</b>
            <b>{num(added)} added</b>
            <span>{num(result.hours)} distinct peak hours</span>
          </div>
          <div className="driver-plots">
            <Breakdown
              title="Wind from · net hits"
              labels={directions}
              bins={result.dir}
              active={filter.dir}
              change={(dir) => setFilter({ ...filter, dir })}
            />
            <Breakdown
              title="Start hour · net per start"
              labels={blocks}
              bins={result.block}
              active={filter.block}
              change={(block) => setFilter({ ...filter, block })}
              denoms={denominators}
            />
            <Breakdown
              title="Wind speed (m/s) · net hits"
              labels={bands}
              bins={result.speed}
              active={filter.speed}
              change={(speed) => setFilter({ ...filter, speed })}
            />
          </div>
          <p className="air-note">
            Click a row to filter the other charts and map. Bars count hits unique to one layout, grouped by
            wind at its peak hour. Start labels show net hits divided by complete starts in that time block.
            Local standard time.
          </p>
          <div className="driver-key">
            <b>Fewer</b>
            <b>More</b>
            <span>Net starts per home · gray = 0</span>
            <label>
              <input type="checkbox" checked={showSources} onChange={(e) => setSources(e.target.checked)} />{" "}
              Grid (black) · Layout (purple)
            </label>
            <button type="button" onClick={() => setCamera(view)}>
              Reset view
            </button>
          </div>
          <div
            className="deck-surface"
            role="figure"
            aria-label="Net threshold crossings by wind and outage start"
          >
            <DeckGL
              viewState={camera}
              controller
              pickingRadius={3}
              onViewStateChange={(e) => setCamera(e.viewState as typeof view)}
              layers={layers}
            >
              <MapView mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
            </DeckGL>
            <div className="deck-probe">
              {probe ||
                (focus
                  ? `Building ${focus[0]} · ${sign(active?.net ?? 0)} starts`
                  : "Select a home to update the charts")}
            </div>
          </div>
          <div className="win-summary">
            <div>
              <strong>{focus ? `Building ${focus[0]}` : `${num(scope.length)} homes`} · peak severity</strong>
              <p>All complete starts in the period, independent of chart filters.</p>
              {([true, false] as const).map((base) => {
                const peaks = (chosen === null ? scope.map((r) => r.index) : [chosen]).map((i) =>
                  peak(i, base),
                );
                const first = peaks[0];
                const hours = new Map<number, number>();
                for (const p of peaks) if (p.h >= 0) hours.set(p.h, (hours.get(p.h) ?? 0) + 1);
                const common = [...hours].sort((a, b) => b[1] - a[1] || a[0] - b[0])[0];
                return (
                  <div key={String(base)} className="driver-peak">
                    <b>
                      {base ? "Grid" : layouts[halls].name} · {num(median(peaks.map((p) => p.value)))} µg/m³
                    </b>
                    {chosen === null && (
                      <div>
                        Median of home maxima. Most shared peak hour
                        {common ? ` · ${num(common[1])} homes` : " unavailable"}
                      </div>
                    )}

                    {common && (
                      <div>
                        {at(common[0])} · {windText(wind[common[0]])}
                      </div>
                    )}
                    {chosen === null && (
                      <div>
                        {num(peaks.filter((p) => (wind[p.h]?.[1] ?? Infinity) < 2).length)} homes peaked in
                        winds below 2 m/s
                      </div>
                    )}
                    {chosen !== null && first.start >= 0 && (
                      <button type="button" onClick={() => inspect(first.start, factor, links.toString())}>
                        Inspect start · {at(first.start)} →
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
            <div>
              <strong>Outages matching the filters</strong>
              <p>
                Earliest starts with the largest net changes. Opening a start selects the matching home with
                the largest concentration change in that direction.
              </p>
              {plus?.net > 0 && examples(plus, "Added")}
              {minus && minus.net < 0 && examples(minus, "Removed")}
              {!events.length && <p>No threshold crossings match.</p>}
              {events.length > 0 && (
                <details>
                  <summary>{num(events.length)} matching starts · top 10 by absolute change</summary>
                  {[...events]
                    .sort((a, b) => Math.abs(b.net) - Math.abs(a.net) || a.start - b.start)
                    .slice(0, 10)
                    .map((e) => (
                      <button key={e.start} className="driver-row" type="button" onClick={() => openEvent(e)}>
                        {at(e.start)}{" "}
                        <span>
                          {num(e.added)} added · {num(e.removed)} removed
                        </span>
                        <b>{sign(e.net)}</b>
                      </button>
                    ))}
                </details>
              )}
              <input
                type="search"
                aria-label="Find home by building ID"
                placeholder="Building ID"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              {ranked.slice(0, 5).map((r) => (
                <button type="button" className="driver-row" key={r.index} onClick={() => locate(r.index)}>
                  {inventory[r.index][0]}{" "}
                  <span>
                    {num(r.added)} added · {num(r.removed)} removed
                  </span>
                  <b>{sign(r.net)}</b>
                </button>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
