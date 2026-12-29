import OutageFrequency from "./OutageFrequency";
/**
 * DispersionMap island (#1234, epic #1237) — the air view. It mounts the reusable
 * `FieldLayer` (#1233) over the gridded AERMOD screening surface (`air-dispersion-field`
 * feed, #1232), mirroring `CorridorMap.tsx` (DeckGL + `react-map-gl/maplibre` +
 * `rasterTileLayer`). client:only over the page's SSR peak-concentration table.
 *
 * The whole field is **modeled screening data**: the permit redacts the genset stack as
 * CBI, so every concentration is `[inference]`, never `[verified]` — the page carries the
 * amber provenance banner (SSR), and this island only draws the field.
 *
 * Field semantics (via FieldLayer's threshold/limit tinting):
 *   - `limit = NAAQS` always → cells over the standard tint toward `--ev-gap` (oxblood
 *     exceedance), the load-bearing regulatory read.
 *   - `threshold = NAAQS` when the NAAQS isopleth is on → the labeled ink hairline + its
 *     amber `--ev-inference` halo + the faint interior isopleths; off → a clean raster with
 *     only the oxblood exceedance zones (the standard crossing never hides).
 *
 * The receptor feed is row-major from the SOUTH edge (`values[iy*nx+ix]`, iy=0 at the SW
 * corner); `FieldGrid` rows run NORTH-first, so `toGrid` flips rows.
 */
import { ScatterplotLayer } from "@deck.gl/layers";
import {
  compareLayouts,
  scheduleNames,
  dateLabel,
  scheduleType,
  weatherCases,
  fromDirection,
  highestByHome,
  scheduleField,
  type Schedule,
  differenceGrid,
  displayPeriod,
  dwellingChanges,
  type DwellingChange,
  gridChanges,
  geographic,
  airSpecies,
  nearestNode,
  nodeOffset,
  type Point,
} from "@watermark/core/airLayouts";
import "./DispersionMap.css";
import { airBoundary } from "./airBoundary";
import { periodLabel } from "@watermark/core/airScreen";
import { useEffect, useMemo, useRef, useState } from "react";
import DeckGL from "@deck.gl/react";
import { WebMercatorViewport, type Layer } from "@deck.gl/core";
import { Map } from "react-map-gl/maplibre";
import "maplibre-gl/dist/maplibre-gl.css";
import type { DispersionField, DispersionPeriodField } from "@watermark/core/feeds";
import { bilinear, mix, rampAt, type FieldGrid } from "@watermark/viz/field";
import FieldLayer, { readFieldColors } from "./FieldLayer";
import { rasterTileLayer } from "./rasterTile";

const BASEMAPS: Record<string, string | null> = {
  esri: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
  street: null, // the MapLibre vector basemap shows through
};

/** Reshape one period of a `DispersionField` into a north-first `FieldGrid`. */
function toGrid(field: DispersionField, period: Pick<DispersionPeriodField, "values">): FieldGrid | null {
  const { nx, ny } = field.grid;
  const src = period.values;
  if (src.length !== nx * ny) return null;
  const values = new Float32Array(nx * ny);
  for (let iy = 0; iy < ny; iy++) {
    const dstRow = ny - 1 - iy; // feed row 0 = south; FieldGrid row 0 = north
    for (let ix = 0; ix < nx; ix++) {
      const v = src[iy * nx + ix];
      values[dstRow * nx + ix] = v == null ? Number.NaN : v;
    }
  }
  const { sw_lon, sw_lat, ne_lon, ne_lat } = field.geo_ref;
  return { width: nx, height: ny, values, bounds: [sw_lon, sw_lat, ne_lon, ne_lat] };
}

/** Bilinear µg/m³ at a `[lng, lat]`, or `null` when outside the grid / over a no-data cell. */
function sampleAt(grid: FieldGrid, lng: number, lat: number): number | null {
  const b = grid.bounds;
  if (!b) return null;
  const [w, s, e, n] = b;
  if (lng < w || lng > e || lat < s || lat > n) return null;
  const col = ((lng - w) / (e - w)) * (grid.width - 1);
  const row = ((n - lat) / (n - s)) * (grid.height - 1);
  const v = bilinear(grid, col, row);
  return Number.isNaN(v) ? null : v;
}

const lower: [number, number, number] = [16, 92, 161];
const higher: [number, number, number] = [189, 62, 9];
const neutral: [number, number, number] = [249, 246, 231];
const changeColor = (x: number): [number, number, number] => (x > 0 ? higher : x < 0 ? lower : neutral);
const signed = (v: number) =>
  v === 0
    ? "0.00"
    : (v > 0 ? "+" : "−") +
      (Math.abs(v) < 0.00001 - 1e-10 ? "<0.00001" : Math.abs(v).toFixed(Math.abs(v) < 0.1 ? 5 : 2));

interface Probe {
  building?: number;
  value: number | null;
}

export default function DispersionMap({ src }: { src: string }): JSX.Element {
  const [fields, setFields] = useState<DispersionField[] | null>(null);
  const [pollutantIdx, setPollutantIdx] = useState(0);
  const params = new URLSearchParams(window.location.search);
  const [rolling, setRolling] = useState(params.get("view") === "frequency");
  const [schedule, setSchedule] = useState<Schedule>(() => {
    const value = params.get("schedule");
    return value === "event" ? "event" : scheduleType(value ?? "");
  });
  const [day, setDay] = useState(params.get("day"));
  const [allWindows, setAllWindows] = useState(false);
  const [periodIdx, setPeriodIdx] = useState(params.get("period") === "peak" ? 2 : 0);
  const [showNaaqs, setShowNaaqs] = useState(true);
  const [basemap, setBasemap] = useState<string>("esri");
  const [probe, setProbe] = useState<Probe | null>(null);

  const [difference, setDifference] = useState(
    new URLSearchParams(window.location.search).get("view") === "difference",
  );
  const [homeFilter, setHomeFilter] = useState("all");
  const [homeId, setHomeId] = useState<number | null>(() => Number(params.get("building")) || null);
  const [page, setPage] = useState(0);
  const [layout, setLayout] = useState<number | null>(null);
  const [showPoints, setShowPoints] = useState(true);
  const [pin, setPin] = useState<{ index: number; boundary: boolean } | null>(null);
  const surface = useRef<HTMLDivElement>(null);
  const [showBoundary, setShowBoundary] = useState(true);
  const colors = useMemo(() => readFieldColors(), []);

  useEffect(() => {
    let live = true;
    fetch(src)
      .then((r) => r.json())
      .then((d: DispersionField[]) => {
        if (live) {
          const target = new URLSearchParams(window.location.search).get("pollutant");
          if (Array.isArray(d) && target)
            setPollutantIdx(
              Math.max(
                0,
                d.findIndex((f) => f.pollutant === target),
              ),
            );
          setFields(Array.isArray(d) ? d : []);
        }
      })
      .catch(() => {
        if (live) setFields([]);
      });
    return () => {
      live = false;
    };
  }, [src]);

  // Only the pollutants that actually carry a modeled surface are switchable.
  const modeled = useMemo(
    () =>
      (fields ?? []).filter((f) =>
        f.periods.some((p) => compareLayouts(f, p.averaging_period).some((c) => c.period)),
      ),
    [fields],
  );
  const original = modeled[Math.min(pollutantIdx, modeled.length - 1)];
  const options = useMemo(
    () =>
      (Object.keys(scheduleNames) as Schedule[]).flatMap((id) => {
        const runs = original?.schedules?.filter((r) => scheduleType(r.schedule) === id);
        const run = runs?.find((r) => r.weather?.day === day) ?? runs?.[0];
        const data = original && scheduleField(original, run?.schedule ?? id);
        return data?.periods.some((p) => compareLayouts(data, p.averaging_period).some((c) => c.period))
          ? [{ id, data, weather: run?.weather }]
          : [];
      }),
    [original, day],
  );
  const choice = options.find((o) => o.id === schedule) ?? options[0];
  const field = choice?.data;
  const index = field?.periods[periodIdx] ? periodIdx : 0;
  const ave = field?.periods[index]?.averaging_period;
  const cases = useMemo(() => (field && ave ? compareLayouts(field, ave) : []), [field, ave]);
  const requested = Number(new URLSearchParams(window.location.search).get("halls"));
  const selected =
    layout != null && cases[layout]?.period
      ? layout
      : params.has("halls") && requested >= 0 && cases[requested]?.period
        ? requested
        : cases.findLastIndex((c) => !!c.period);
  const active = cases[selected];
  const period = active?.period;
  const screen = active?.screen;
  const event = choice?.id === "event";
  const windows = useMemo(
    () =>
      original && ave && (choice.id === "event" || choice.id === "outage")
        ? weatherCases(original, choice.id, ave)
        : [],
    [original, choice?.id, ave],
  );
  const winners = useMemo(
    () => (event ? highestByHome(original, windows, selected) : []),
    [original, event, windows, selected],
  );
  const residentialMax = winners[0]?.after || 1;
  const colorMax = Math.max(
    0.00001,
    ...(windows.length ? windows.flatMap((w) => w.cases) : cases).map((c) => c.period?.max_conc_ug_m3 ?? 0),
  );
  const format = (x: number | null | undefined) =>
    x == null
      ? "—"
      : x.toLocaleString("en-US", {
          minimumFractionDigits: 2,
          maximumFractionDigits: x !== 0 && Math.abs(x) < 1 ? 5 : 2,
        });
  const peak = screen?.max_conc_ug_m3;
  const reference = cases[0];
  const diff = useMemo(
    () => (selected > 0 ? differenceGrid(displayPeriod(reference?.period), displayPeriod(period)) : null),
    [reference, selected, period],
  );
  const comparing = difference && !!diff;
  const homes = useMemo(
    () =>
      field && comparing
        ? dwellingChanges(field, reference.period, period)
        : event && period
          ? dwellingChanges(field, period, period).sort((a, b) => b.after - a.after || a.id - b.id)
          : [],
    [field, comparing, reference, period, event],
  );
  const absolute = event && !comparing;
  const visibleHomes = useMemo(
    () =>
      homeFilter === "off"
        ? []
        : absolute
          ? homes
          : homeFilter === "up"
            ? homes.filter((h) => h.delta > 0)
            : homeFilter === "down"
              ? homes.filter((h) => h.delta < 0).reverse()
              : homes,
    [homes, homeFilter, absolute],
  );
  const ranked: (DwellingChange & { day?: string })[] = absolute && allWindows ? winners : visibleHomes;
  const home = homes.find((h) => h.id === homeId);
  const winner = home && winners.find((h) => h.id === home.id);
  const initialHome = useRef(homeId);
  useEffect(() => {
    if (home && ((homeFilter === "up" && home.delta <= 0) || (homeFilter === "down" && home.delta >= 0)))
      setHomeFilter("all");
  }, [home, homeFilter]);
  const up = homes.filter((h) => h.delta > 0).length,
    down = homes.filter((h) => h.delta < 0).length;
  // One symmetric range across layouts, limiting saturation to the upper tail.
  const cap = useMemo(() => {
    const sizes = cases
      .slice(1)
      .flatMap(
        (c) =>
          differenceGrid(reference?.period, c.period)?.values.flatMap((v) =>
            v == null ? [] : [Math.abs(v)],
          ) ?? [],
      )
      .sort((a, b) => a - b);
    const upper = sizes[Math.floor(sizes.length * 0.95)] || sizes.at(-1) || 1;
    return upper < 1 ? Number(upper.toPrecision(2)) : Math.ceil(upper);
  }, [cases, reference]);
  const matched = selected > 0 && active?.points.length === reference?.points.length;
  const changes = useMemo(
    () => (matched && period && reference?.period ? gridChanges(reference.period, period) : null),
    [matched, period, reference],
  );
  const pinned = !!home || pin != null;
  const reading = (p?: DispersionPeriodField) =>
    home
      ? p?.residential_values?.[home.index]
      : pin == null
        ? null
        : (pin.boundary ? p?.boundary_values : displayPeriod(p)?.values)?.[pin.index];
  // Use one zero-based scale for the displayed peaks or pinned receptor values.
  const layoutValues = cases.map((c) =>
    c.period ? (pinned ? reading(c.period) : c.screen?.max_conc_ug_m3) : null,
  );
  const layoutMax = Math.max(0, ...layoutValues.map((v) => v ?? 0));
  const pinXY =
    pin == null || !field
      ? null
      : pin.boundary
        ? field.boundary_m?.[pin.index]
        : nodeOffset(field, pin.index);
  const base = !pinned ? reference?.screen?.max_conc_ug_m3 : reading(reference?.period);
  const valueHere = !pinned ? peak : reading(period);
  const delta = matched && base && valueHere != null ? (valueHere / base - 1) * 100 : null;
  useEffect(() => {
    setProbe(null);
    setPage(0);
  }, [period, comparing, homeFilter, allWindows]);
  const displayed = useMemo(() => (comparing ? diff : displayPeriod(period)), [comparing, diff, period]);
  const grid = useMemo(() => (field && displayed ? toGrid(field, displayed) : null), [field, displayed]);
  const naaqs = comparing ? null : (period?.naaqs_ug_m3 ?? null);

  // Controlled camera: DeckGL treats `initialViewState` as mount-only, but the field loads
  // after mount, so we drive `viewState` ourselves and recenter on the field's source anchor
  // whenever it changes (first load, or a field whose grid is centered elsewhere), leaving the
  // user's own pan/zoom untouched in between.
  const [viewState, setViewState] = useState({
    longitude: 0,
    latitude: 0,
    zoom: 12,
    pitch: 0,
    bearing: 0,
  });
  const srcLon = field?.geo_ref.source_lon;
  const srcLat = field?.geo_ref.source_lat;
  useEffect(() => {
    if (srcLon == null || srcLat == null) return;
    setViewState((v) => ({ ...v, longitude: srcLon, latitude: srcLat }));
  }, [srcLon, srcLat]);

  const selectHome = (h: DwellingChange, focus: boolean) => {
    setHomeId(h.id);
    setPin(null);
    if (focus) {
      setViewState({ longitude: h.point[0], latitude: h.point[1], zoom: 15.5, pitch: 0, bearing: 0 });
      surface.current?.scrollIntoView({ block: "center" });
    }
  };
  useEffect(() => {
    if (home && home.id === initialHome.current) {
      initialHome.current = null;
      setViewState((v) => ({ ...v, longitude: home.point[0], latitude: home.point[1], zoom: 15.5 }));
    }
  }, [home]);
  const layers = useMemo(() => {
    const out: Layer[] = [];
    const url = BASEMAPS[basemap];
    if (url) out.push(rasterTileLayer(url));
    if (grid) {
      out.push(
        new FieldLayer({
          id: "dispersion-field",
          data: grid,
          valueRange: comparing ? [-cap, cap] : [0, colorMax],
          threshold: showNaaqs && naaqs != null ? naaqs : Number.POSITIVE_INFINITY,
          limit: naaqs,
          showIsopleths: naaqs != null && showNaaqs,
          thresholdLabel: showNaaqs && naaqs != null ? `NAAQS ${naaqs} µg/m³` : undefined,
          colors: comparing ? { ...colors, rampLow: lower, rampMid: neutral, rampHigh: higher } : colors,
          fieldOpacity: comparing && viewState.zoom > 14 ? 0.4 : 0.82,
          opacity: 1,
        }),
      );
    }
    if (field && period) {
      const detail = Math.min(1, Math.max(0, (viewState.zoom - 12) / 4));
      const marks = (
        id: string,
        points: Point[],
        color: [number, number, number],
        radius: number,
        ring = false,
      ) => {
        out.push(
          new ScatterplotLayer<Point>({
            id,
            data: points,
            pickable: id === "boundary",
            getPosition: (p) => geographic(field, p),
            radiusUnits: "pixels",
            getRadius: radius,
            stroked: true,
            filled: !ring,
            getFillColor: color,
            getLineColor: ring ? color : [255, 255, 255],
            getLineWidth: ring ? 1.5 : 0.3 + detail * 0.55,
            lineWidthUnits: "pixels",
          }),
        );
      };
      if (showBoundary && field.boundary_m && period.boundary_values?.length) {
        out.push(...airBoundary(field));
        marks("boundary", field.boundary_m, [22, 50, 49], 0.65 + detail * 1.25);
      }
      if (showPoints) {
        marks(
          "assumed-generators",
          active.hub ? active.points.slice(0, -1) : active.points,
          [51, 74, 168],
          0.95 + detail * 1.45,
        );
        if (active.hub) marks("hub-proxy", active.points.slice(-1), [165, 84, 14], 2.4 + detail * 1.6);
      }
      if (!comparing && screen?.peak_x_m != null && screen.peak_y_m != null) {
        const at: Point = [screen.peak_x_m, screen.peak_y_m];
        marks("peak-bg", [at], [255, 255, 255], 10, true);
        marks("peak", [at], [126, 26, 50], 8, true);
      }
      if (visibleHomes.length)
        out.push(
          new ScatterplotLayer<DwellingChange>({
            id: "homes",
            data: visibleHomes,
            pickable: true,
            getPosition: (h) => h.point,
            radiusUnits: "meters",
            getRadius: (h) => (absolute ? 6 + 20 * Math.sqrt(h.after / residentialMax) : 9),
            radiusMinPixels: 1.65,
            radiusMaxPixels: 5,
            stroked: true,
            getLineColor: [255, 255, 255],
            lineWidthUnits: "pixels",
            getLineWidth: 0.55,
            getFillColor: (h) =>
              absolute
                ? [255, Math.round(222 - 185 * Math.sqrt(h.after / residentialMax)), 35]
                : changeColor(h.delta),
            updateTriggers: {
              getFillColor: [absolute, residentialMax],
              getRadius: [absolute, residentialMax],
            },
          }),
        );
      if (home)
        out.push(
          new ScatterplotLayer<Point>({
            id: "selected-home",
            data: [home.point],
            getPosition: (p) => p,
            stroked: true,
            filled: false,
            radiusUnits: "pixels",
            getRadius: 10,
            lineWidthUnits: "pixels",
            getLineWidth: 3,
            getLineColor: [23, 26, 30],
          }),
        );
      if (pinXY) marks("pinned", [pinXY], [255, 205, 49], 6);
    }
    return out;
  }, [
    grid,
    viewState.zoom,
    comparing,
    diff,
    visibleHomes,
    absolute,
    residentialMax,
    home,
    cap,
    basemap,
    showNaaqs,
    naaqs,
    colors,
    active,
    period,
    field,
    showPoints,
    showBoundary,
    screen,
    pinXY,
    colorMax,
  ]);

  if (fields && modeled.length === 0) {
    return (
      <div className="deck-surface deck-surface--empty">
        <p className="deck-loading">
          No modeled air-dispersion field on the record for this site yet — the peak-concentration table below
          carries what is disclosed.
        </p>
      </div>
    );
  }

  if (!field || !active) return <p className="deck-loading">Loading concentration fields…</p>;
  // Match the shader on both sides of its discontinuous standard crossing.
  const stops = [0, 0.5, 1];
  if (naaqs != null && naaqs < colorMax) stops.push(naaqs / colorMax);
  const gradient = stops
    .sort((a, b) => a - b)
    .flatMap((t) => {
      const c = rampAt(t, colors.rampLow, colors.rampMid, colors.rampHigh);
      const out = [];
      const crossing = naaqs == null ? Infinity : naaqs / colorMax;
      if (t <= crossing) out.push(`rgb(${c}) ${100 * t}%`);
      if (t >= crossing) {
        const tint = showNaaqs ? mix(c, colors.tintInference, 0.35) : c;
        out.push(`rgb(${mix(tint, colors.tintGap, 0.5)}) ${100 * t}%`);
      }
      return out;
    });

  const tabs = modeled.some((f) => f.windows?.length) && (
    <div className="win-tabs" role="group" aria-label="Analysis">
      <button type="button" aria-pressed={!rolling} onClick={() => setRolling(false)}>
        Scheduled runs
      </button>
      <button type="button" aria-pressed={rolling} onClick={() => setRolling(true)}>
        Every 18-hour window
      </button>
    </div>
  );
  if (rolling && tabs)
    return (
      <section className="air-compare" aria-label="Outage windows">
        {tabs}
        <OutageFrequency
          fields={modeled}
          initialLayout={selected}
          initialPollutant={Math.min(pollutantIdx, modeled.length - 1)}
          initialHome={homeId}
          src={src}
        />
      </section>
    );
  return (
    <section className="air-compare" aria-label="Compare AERMOD runs">
      {tabs}
      <div className="air-toolbar">
        <label>
          Pollutant
          <select
            value={pollutantIdx}
            onChange={(e) => {
              setPollutantIdx(Number(e.target.value));
              setPeriodIdx(0);
            }}
          >
            {modeled.map((f, i) => (
              <option key={f.pollutant} value={i}>
                {airSpecies(f.pollutant)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Period
          <select value={index} onChange={(e) => setPeriodIdx(Number(e.target.value))}>
            {field.periods.map((p, i) => (
              <option key={p.averaging_period} value={i}>
                {periodLabel(p.averaging_period)}
              </option>
            ))}
          </select>
        </label>
        <span>µg/m³ · modeled</span>
      </div>
      {options.length > 1 && (
        <>
          <div className="air-schedules" role="group" aria-label="Operating schedule">
            {options.map(({ id, data }) => {
              const metric = id === "event" ? "EVENT" : event ? "1MAX" : ave;
              const c = metric ? compareLayouts(data, metric)[selected] : undefined;
              const v = c?.period ? (pinned ? reading(c.period) : c.screen?.max_conc_ug_m3) : null;
              return (
                <button
                  key={id}
                  type="button"
                  aria-pressed={id === choice.id}
                  onClick={() => {
                    setSchedule(id);
                    if (event && id !== "continuous" && id !== "event") setPeriodIdx(2);
                    else if (!data.periods[index] || periodIdx !== index || id === "event") setPeriodIdx(0);
                  }}
                >
                  <strong>{scheduleNames[id]}</strong>
                  <span>
                    {id === "continuous"
                      ? "All year"
                      : id === "testing"
                        ? "12 h per engine"
                        : id === "event"
                          ? "18 h · no tests"
                          : "30 h per engine"}
                  </span>
                  <b>
                    {id === "continuous" && (ave === "1MAX" || event)
                      ? "Switch to ranked hour"
                      : id === "event" && !event
                        ? "See peak hour"
                        : event && id !== "event"
                          ? "See yearly peak"
                          : format(v)}
                  </b>
                </button>
              );
            })}
          </div>
          <div className="air-note" aria-live="polite">
            <strong>
              {active.name} · {pinned ? "selected location" : "ambient peak"} · {periodLabel(ave ?? "")}.
            </strong>{" "}
            {event ? (
              "All included engines run above 25% load. Each receptor shows its highest hour within this outage only."
            ) : choice.id === "continuous" ? (
              "All generators run together above 25% load. This is a stress test."
            ) : (
              <>
                Assumed monthly tests at ≤25% load, one engine at a time.{" "}
                {choice.id === "outage" && "All units also run above 25% load for the chosen 18 hours. "}
                {ave === "1MAX"
                  ? "The highest hour is separate from the ranked standard."
                  : ave === "1"
                    ? field.pollutant === "NOx"
                      ? "Eighth-highest daily maximum. A short outage may barely register."
                      : "Second-highest hour."
                    : ""}
              </>
            )}{" "}
            <a href="#operating-schedules">Schedule assumptions</a>
          </div>
          {windows.length > 0 && (
            <div className="air-weather">
              <strong>{choice.weather?.day.slice(0, 4)} · Noon to 06:00 next day, local standard time</strong>
              <div>
                Wind from · mean speed in m/s · {pinned ? "selected receptor" : "highest dwelling value"} in
                µg/m³ for {active.name.toLowerCase()}
              </div>
              <div role="group" aria-label="Outage weather" className="air-windows">
                {windows.map(({ weather: w, cases: wc }) => {
                  const p = wc[selected]?.period;
                  const v = pinned
                    ? reading(p)
                    : p?.residential_values?.length
                      ? Math.max(...p.residential_values)
                      : null;
                  return (
                    <button
                      type="button"
                      key={w.day}
                      disabled={!p}
                      aria-pressed={choice.weather?.day === w.day}
                      onClick={() => setDay(w.day)}
                    >
                      <small>{w.season}</small>
                      <strong>{dateLabel(w.day)}</strong>
                      <span>
                        {fromDirection(w.mean_from_deg)} · {w.mean_speed_ms.toFixed(1)}
                      </span>
                      <b>{format(v)}</b>
                      {event && !pinned && p?.residential_values?.length ? (
                        <small>{winners.filter((h) => h.day === w.day).length} homes</small>
                      ) : null}
                    </button>
                  );
                })}
              </div>
              {event && !pinned && (
                <div>
                  Home counts show where this date produced the highest hourly value across available windows.
                  Ties go to the earliest date.
                </div>
              )}
              {winner && (
                <button type="button" className="air-best" onClick={() => setDay(winner.day)}>
                  Highest at dwelling {winner.id} · {dateLabel(winner.day)} · {format(winner.after)} µg/m³
                </button>
              )}
              {choice.weather && (
                <details>
                  <summary>
                    Hourly winds · {dateLabel(choice.weather.day)} · {choice.weather.mean_from_deg}° mean wind
                    origin
                  </summary>
                  <div>
                    Wind consistency {choice.weather.direction_consistency.toFixed(2)} on a scale from 0
                    (directions cancel) to 1 (constant direction). Times mark the start of each hour.
                  </div>
                  <div className="air-hourly">
                    {choice.weather.hourly
                      .map(([speed, dir], i) => ({ speed, dir, hour: (i + 12) % 24 }))
                      .map(({ speed, dir, hour }) => (
                        <div key={hour}>
                          <time>{String(hour).padStart(2, "0")}:00</time> {fromDirection(dir)} {dir}° ·{" "}
                          {speed.toFixed(2)} m/s
                        </div>
                      ))}
                  </div>
                </details>
              )}
            </div>
          )}
        </>
      )}
      {cases.length > 1 && (
        <div className="air-modes" role="group" aria-label="Map layer">
          <button
            type="button"
            aria-pressed={!comparing}
            onClick={() => {
              setDifference(false);
              if (!event) setHomeId(null);
            }}
          >
            Concentration
          </button>
          <button
            type="button"
            aria-pressed={comparing}
            disabled={!reference.period || !cases.slice(1).some((c) => c.period)}
            onClick={() => {
              if (selected === 0) setLayout(cases.findLastIndex((c) => !!c.period));
              setDifference(true);
            }}
          >
            Difference from uniform grid
          </button>
        </div>
      )}
      {cases.length > 1 && (
        <>
          <div className="air-stat" aria-live="polite">
            <b>
              {home
                ? `Dwelling ${home.id} · discrete AERMOD receptor`
                : pinXY
                  ? `${pin?.boundary ? "Boundary" : pin && period?.values[pin.index] == null ? "On-site · excluded from ambient screen" : "Grid"} point · ${Math.abs(pinXY[0])} m ${pinXY[0] < 0 ? "west" : "east"}, ${Math.abs(pinXY[1])} m ${pinXY[1] < 0 ? "south" : "north"} of center`
                  : "Ambient peak including the parcel boundary"}{" "}
              <span>· µg/m³</span>
            </b>
            {pinned && (
              <button
                type="button"
                onClick={() => {
                  setPin(null);
                  setHomeId(null);
                }}
              >
                Clear point ×
              </button>
            )}
          </div>
          <div className="air-cases" role="group" aria-label="Generator layouts">
            {cases.map((c, i) => {
              const value = layoutValues[i];
              return (
                <button
                  type="button"
                  key={c.name}
                  disabled={!c.period}
                  aria-pressed={selected === i}
                  onClick={() => {
                    setLayout(i);
                    if (i === 0) {
                      setDifference(false);
                      if (!event) setHomeId(null);
                    }
                  }}
                >
                  <span>{c.name}</span>
                  <strong>{c.period ? format(value) : c.status === "stale" ? "Stale" : "Unavailable"}</strong>
                  {value != null && layoutMax > 0 && (
                    <span className="air-magnitude" aria-hidden="true">
                      <i style={{ width: `${(100 * value) / layoutMax}%` }} />
                    </span>
                  )}
                  <small>{c.points.length} generators</small>
                </button>
              );
            })}
          </div>
          <div className="air-note" aria-live="polite">
            <strong>{active.detail}</strong> ·{" "}
            {active.hub ? `Inferred rows and ${active.hub} at the hub center.` : "Assumed square array."}{" "}
            {delta != null
              ? delta === 0
                ? "Same value as the uniform grid."
                : `${!pinned ? "Peak" : "This point is"} ${Math.abs(delta).toFixed(1)}% ${delta > 0 ? "higher" : "lower"} than the same fleet on the uniform grid.`
              : selected > 0 && active.points.length !== cases[0].points.length
                ? "Both fleet size and location change."
                : ""}
            {comparing && pinned && valueHere != null && base != null && (
              <strong className="air-read-change">
                {" "}
                Change at receptor {signed(valueHere - base)} µg/m³
              </strong>
            )}
            {comparing && !pinned && (
              <div>
                Colors show {active.name.toLowerCase()} minus the uniform grid at each receptor. The cards
                show separate peaks.
              </div>
            )}
            {changes && !pinned && (
              <div className="air-changes">
                {changes.higher.toLocaleString("en-US")} of {changes.count.toLocaleString("en-US")} off-site
                grid points have higher values than on the uniform grid.{" "}
                {changes.index != null && (
                  <button
                    type="button"
                    onClick={() => {
                      if (changes.index != null) setPin({ index: changes.index, boundary: false });
                      setViewState({
                        longitude: field.geo_ref.source_lon,
                        latitude: field.geo_ref.source_lat,
                        zoom: 12,
                        pitch: 0,
                        bearing: 0,
                      });
                    }}
                  >
                    Show largest grid increase
                  </button>
                )}
              </div>
            )}
          </div>
        </>
      )}
      {comparing && (
        <div className="air-diff-key">
          <span>Decrease ≤ −{cap}</span>
          <span>0</span>
          <span>Increase ≥ +{cap} µg/m³</span>
          <i aria-hidden="true" />
        </div>
      )}
      {absolute && field.residential && (
        <div className="air-homes">
          <label>
            <input
              type="checkbox"
              checked={homeFilter !== "off"}
              onChange={(e) => {
                setHomeFilter(e.target.checked ? "all" : "off");
                setHomeId(null);
              }}
            />{" "}
            Dwelling peaks ({homes.length.toLocaleString("en-US")})
          </label>
          {homes.length > 0 ? (
            <>
              <span className="air-heat">
                Lower <i /> Higher
              </span>
              <button
                type="button"
                onClick={() => {
                  setHomeFilter("all");
                  selectHome(homes[0], true);
                }}
              >
                Locate highest · {format(homes[0].after)} µg/m³
              </button>
              <a href="#outage-rank">Rank homes ↓</a>
            </>
          ) : (
            <span>Discrete results unavailable</span>
          )}
        </div>
      )}
      {comparing && field.residential && (
        <div className="air-homes">
          {!homes.length ? (
            <strong>
              Discrete residential results unavailable for this comparison. No grid estimates substituted.
            </strong>
          ) : (
            <>
              <label>
                Dwelling structures{" "}
                <select
                  aria-label="Dwelling structures"
                  value={homeFilter}
                  onChange={(e) => {
                    setHomeFilter(e.target.value);
                    if (homeId != null) setPin(null);
                    setHomeId(null);
                  }}
                >
                  <option value="all">All receptors ({homes.length.toLocaleString("en-US")})</option>
                  <option value="up">Increases ({up})</option>
                  <option value="down">Decreases ({down})</option>
                  <option value="off">Hide points</option>
                </select>
              </label>
              <span className="air-up">↑ {up.toLocaleString("en-US")} higher</span>
              <span className="air-down">↓ {down.toLocaleString("en-US")} lower</span>
              {homes.length > up + down && <span>{homes.length - up - down} unchanged</span>}
              <span>Discrete AERMOD receptors</span>
              {homes.length < field.residential.points.length && (
                <span>{field.residential.points.length - homes.length} unavailable</span>
              )}
            </>
          )}
        </div>
      )}
      <div className="air-options">
        <label>
          <input type="checkbox" checked={showPoints} onChange={(e) => setShowPoints(e.target.checked)} />{" "}
          Generator points
        </label>
        {naaqs != null && (
          <label>
            <input type="checkbox" checked={showNaaqs} onChange={(e) => setShowNaaqs(e.target.checked)} />{" "}
            NAAQS contour
          </label>
        )}
        {!!period?.boundary_values?.length && (
          <label>
            <input
              type="checkbox"
              checked={showBoundary}
              onChange={(e) => {
                setShowBoundary(e.target.checked);
                if (pin?.boundary) setPin(null);
              }}
            />{" "}
            Parcel boundary
          </label>
        )}
        <button
          className="air-zoom"
          type="button"
          onClick={() => {
            const near = viewState.zoom < 13;
            if (!surface.current) return;
            const { clientWidth: width, clientHeight: height } = surface.current;
            const { sw_lon, sw_lat, ne_lon, ne_lat } = field.geo_ref;
            const locations = active.points.map((p) => geographic(field, p));
            const xs = locations.map((p) => p[0]),
              ys = locations.map((p) => p[1]);
            const { longitude, latitude, zoom } = new WebMercatorViewport({ width, height }).fitBounds(
              near && locations.length > 1
                ? [
                    [Math.min(...xs), Math.min(...ys)],
                    [Math.max(...xs), Math.max(...ys)],
                  ]
                : [
                    [sw_lon, sw_lat],
                    [ne_lon, ne_lat],
                  ],
              { padding: near ? 52 : 16, maxZoom: near ? 16 : 12.5 },
            );
            setViewState({ longitude, latitude, zoom, pitch: 0, bearing: 0 });
          }}
        >
          {viewState.zoom < 13 ? "Zoom to generators" : "Show full grid"}
        </button>
        <select aria-label="Basemap" value={basemap} onChange={(e) => setBasemap(e.target.value)}>
          <option value="esri">Aerial</option>
          <option value="street">Street</option>
        </select>
      </div>
      <div
        ref={surface}
        className="deck-surface"
        role="figure"
        aria-label="Modeled concentration grid. Click to compare a receptor across layouts."
      >
        {!period ? (
          <p>This run is unavailable. Select a different layout.</p>
        ) : (
          <>
            <DeckGL
              viewState={viewState}
              onViewStateChange={(e) => setViewState(e.viewState as typeof viewState)}
              controller
              pickingRadius={3}
              layers={layers}
              onClick={({ coordinate, layer, index }) => {
                if (layer?.id === "homes" && visibleHomes[index]) {
                  selectHome(visibleHomes[index], false);
                  return;
                }
                setHomeId(null);
                if (layer?.id === "boundary" && index >= 0) {
                  setPin({ index, boundary: true });
                  return;
                }
                if (!coordinate) return;
                const idx = nearestNode(field, [coordinate[0], coordinate[1]]);
                setPin(
                  idx != null && displayed?.values[idx] != null ? { index: idx, boundary: false } : null,
                );
              }}
              onHover={({ coordinate, layer, index }) => {
                if (layer?.id === "homes" && visibleHomes[index])
                  return setProbe({
                    value: absolute ? visibleHomes[index].after : visibleHomes[index].delta,
                    building: visibleHomes[index].id,
                  });
                if (layer?.id === "boundary" && index >= 0)
                  return setProbe({ value: displayed?.boundary_values?.[index] ?? null });
                if (!grid || !coordinate) return setProbe(null);
                setProbe({ value: sampleAt(grid, coordinate[0], coordinate[1]) });
              }}
            >
              <Map mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
            </DeckGL>

            <div className="deck-probe" aria-live="polite">
              <span className="deck-probe-label">
                {comparing ? "Δ " : ""}
                {airSpecies(field.pollutant)} · {period ? periodLabel(period.averaging_period) : "—"}
              </span>
              <span className="deck-probe-value">
                {probe == null
                  ? "Click to pin a receptor"
                  : probe.value == null
                    ? "no receptor"
                    : `${comparing ? signed(probe.value) : format(probe.value)} µg/m³`}
              </span>
              {(comparing || probe?.building != null) && (
                <span className="deck-probe-meta">
                  {probe?.building ? `Dwelling ${probe.building} · discrete` : "Modeled change · µg/m³"}
                </span>
              )}
              {naaqs != null && <span className="deck-probe-meta">NAAQS {naaqs} µg/m³ · [inference]</span>}
            </div>
          </>
        )}
      </div>
      <div className="air-key">
        {showPoints && (
          <>
            <span className="air-source">Generators</span>
            {active.hub && <span className="air-hub">Hub proxy</span>}
          </>
        )}
        {showBoundary && !!period?.boundary_values?.length && <span className="air-boundary">Boundary</span>}
        {!comparing && screen && <span className="air-peak">Ambient peak {format(peak)}</span>}
        {!comparing && (
          <span>
            Grid 0{" "}
            <i
              className="air-scale"
              style={{ background: `linear-gradient(to right, ${gradient.join(",")})` }}
            />
            {format(colorMax)} µg/m³
          </span>
        )}
        {comparing && visibleHomes.length > 0 && (
          <>
            <span className="air-more">Dwelling ↑</span>
            <span className="air-less">Dwelling ↓</span>
          </>
        )}
        {pin && <span className="air-pinned">Selected receptor</span>}
        {comparing && <span>Δ µg/m³ · same receptor</span>}
      </div>
      {(comparing || absolute) && field.residential && (
        <div className="air-buildings" id="outage-rank">
          {absolute && (
            <div className="air-modes" role="group" aria-label="Rank dwelling peaks">
              <button type="button" aria-pressed={!allWindows} onClick={() => setAllWindows(false)}>
                Selected outage
              </button>
              <button type="button" aria-pressed={allWindows} onClick={() => setAllWindows(true)}>
                Highest across{" "}
                {windows.filter((w) => w.cases[selected]?.period?.residential_values?.length).length} outages
              </button>
            </div>
          )}
          {home && (
            <div aria-live="polite" className="air-selected">
              <strong>
                {home.kind} · building {home.id}
              </strong>
              <span>
                {absolute ? (
                  <>Peak hour · {format(home.after)} µg/m³</>
                ) : (
                  <>
                    {format(home.before)} → {format(home.after)} µg/m³ ({signed(home.delta)})
                  </>
                )}
              </span>
              <span>AERMOD at the building coordinate · {home.year} imagery</span>
              {event && choice.weather && (
                <a
                  href={`?schedule=event&day=${choice.weather.day}&halls=${selected}&pollutant=${field.pollutant}&building=${home.id}${comparing ? "&view=difference" : ""}#layout-model`}
                >
                  Link to this result
                </a>
              )}
              <a
                href={`https://www.openstreetmap.org/?mlat=${home.point[1]}&mlon=${home.point[0]}#map=18/${home.point[1]}/${home.point[0]}`}
              >
                Locate on map ↗
              </a>
            </div>
          )}
          <p>
            AERMOD calculated a separate result at each historical dwelling coordinate. Select a dot to
            compare that location across layouts. The shaded surface interpolates the 100 m grid, so its color
            can differ from the dot. Counts describe structures and cannot establish current occupancy,
            exposure or health effects.
          </p>
          {homes.length > 0 &&
            homeFilter !== "off" &&
            (visibleHomes.length ? (
              <details key={absolute ? "peak" : "difference"} open={absolute || undefined}>
                <summary>
                  Browse {ranked.length.toLocaleString("en-US")} mapped buildings by{" "}
                  {absolute ? "highest hourly concentration" : "change"}
                </summary>
                <div className="air-list">
                  {ranked.slice(page * 5, page * 5 + 5).map((h) => (
                    <button
                      type="button"
                      key={h.id}
                      onClick={() => {
                        if (h.day) setDay(h.day);
                        selectHome(h, true);
                      }}
                    >
                      <span>
                        {h.kind} · {h.id}
                      </span>
                      <span>
                        {h.point[1].toFixed(5)}, {h.point[0].toFixed(5)}
                      </span>
                      <b className={h.delta > 0 ? "air-up" : h.delta < 0 ? "air-down" : ""}>
                        {h.day && `${dateLabel(h.day)} · `}
                        {absolute ? format(h.after) : signed(h.delta)} µg/m³
                      </b>
                    </button>
                  ))}
                </div>
                <div className="air-pages">
                  <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>
                    Previous
                  </button>
                  {page + 1} / {Math.ceil(ranked.length / 5)}
                  <button
                    type="button"
                    disabled={(page + 1) * 5 >= ranked.length}
                    onClick={() => setPage(page + 1)}
                  >
                    Next
                  </button>
                </div>
              </details>
            ) : (
              <p>No structures match this filter.</p>
            ))}
          <p>
            <a href="https://www.arcgis.com/home/item.html?id=0ec8512ad21e4bb987d7e848d14e7e24">
              USA Structures
            </a>{" "}
            · FEMA and Oak Ridge National Laboratory ·{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> ·{" "}
            <a href={field.residential.query}>Source query</a>
          </p>
          <p>
            Imagery from {[...new Set(field.residential.points.map((p) => p[4]))].sort().join(" and ")}.
            Filtered to single-family, multifamily and manufactured dwellings. Removed buildings may remain
            and newer ones may be missing.
          </p>
        </div>
      )}
      {screen && (
        <p className="air-note">
          {screen.statistic}. {screen.peak_at_domain_edge && "Peak reaches the grid edge. "}The map includes
          modeled on-site points for context. The ambient screen and off-site counts exclude them. Zoom in to
          select a boundary dot for its exact value. Elsewhere, hover for an interpolated value or click to
          compare the nearest grid point.
        </p>
      )}
    </section>
  );
}
