import React, { useMemo } from "react";
import { AbsoluteFill, Img, interpolate, useVideoConfig } from "remotion";
import { geoArea, geoCircle, geoGraticule10, geoMercator, geoOrthographic, geoPath, GeoProjection } from "d3-geo";
import { feature } from "topojson-client";
import type { Feature, FeatureCollection, Geometry } from "geojson";
import countries10 from "world-atlas/countries-10m.json";
import countries50 from "world-atlas/countries-50m.json";
import { BaseProps, ease, pop, src, useProgress, useTheme } from "../theme";

type LonLat = [number, number];
type View = { center: LonLat; spanKm: number };
type Point = { lon: number; lat: number; label?: string; color?: string; at?: number; pulse?: boolean };
type Route = {
  coords: LonLat[];
  color?: string;
  start?: number;
  end?: number;
  label?: string;
  width?: number;
  dashed?: boolean;
  marker?: "dot" | "ship" | "person" | "none";
  card?: { image?: string; name: string };
};
type Ring = { lon: number; lat: number; radiusKm: number; color?: string; start?: number; end?: number; label?: string };
type Area = { name: string; color?: string; at?: number };
type Label = { lon: number; lat: number; text: string; size?: number; at?: number };

const R = 6371;

const rewind = (f: Feature<Geometry, { name: string }>): Feature<Geometry, { name: string }> | null => {
  if (geoArea(f) <= 2 * Math.PI) return f;
  const g = f.geometry;
  const flip = (rings: number[][][]) => rings.map((r) => [...r].reverse());
  const geometry =
    g.type === "Polygon"
      ? { ...g, coordinates: flip(g.coordinates as number[][][]) }
      : g.type === "MultiPolygon"
        ? { ...g, coordinates: (g.coordinates as number[][][][]).map(flip) }
        : g;
  const fixed = { ...f, geometry } as Feature<Geometry, { name: string }>;
  return geoArea(fixed) <= 2 * Math.PI ? fixed : null;
};

const toFC = (topo: unknown): FeatureCollection<Geometry, { name: string }> => {
  const t = topo as { objects: { countries: unknown } };
  const fc = feature(t as never, t.objects.countries as never) as unknown as FeatureCollection<Geometry, { name: string }>;
  return { ...fc, features: fc.features.map(rewind).filter((f): f is Feature<Geometry, { name: string }> => f !== null) };
};

const palettes = {
  dark: { ocean: "#0a1220", land: "#2d3f5c", border: "#5a7299", text: "#ffffff", grid: "#152238" },
  paper: { ocean: "#cfd8d4", land: "#efe6d2", border: "#9c8b6e", text: "#2b2118", grid: "#bfcac5" },
  blueprint: { ocean: "#0d3b66", land: "#145a8d", border: "#8ecae6", text: "#e0f4ff", grid: "#1b4f7a" },
};

const scaleFor = (v: View, W: number) => (W * R * Math.cos((v.center[1] * Math.PI) / 180)) / v.spanKm;

const markerGlyph = (m: Route["marker"], color: string) => {
  if (m === "ship")
    return <path d="M-22,-4 L18,-4 L26,4 L-18,10 Z M-6,-16 L-6,-4 L8,-4 Z" fill={color} stroke="#000" strokeWidth={2} />;
  if (m === "person")
    return (
      <g fill={color} stroke="#000" strokeWidth={2}>
        <circle r={8} cy={-16} />
        <path d="M-10,-6 L10,-6 L7,14 L-7,14 Z" />
      </g>
    );
  if (m === "none") return null;
  return <circle r={11} fill={color} stroke="#fff" strokeWidth={3} />;
};

function partial(coords: [number, number][], p: number): [number, number][] {
  if (p >= 1 || coords.length < 2) return coords;
  const segs = coords.slice(1).map((c, i) => Math.hypot(c[0] - coords[i][0], c[1] - coords[i][1]));
  const total = segs.reduce((a, b) => a + b, 0);
  let left = total * p;
  const out: [number, number][] = [coords[0]];
  for (let i = 0; i < segs.length; i++) {
    if (left >= segs[i]) {
      out.push(coords[i + 1]);
      left -= segs[i];
    } else {
      const f = segs[i] ? left / segs[i] : 0;
      out.push([coords[i][0] + (coords[i + 1][0] - coords[i][0]) * f, coords[i][1] + (coords[i + 1][1] - coords[i][1]) * f]);
      break;
    }
  }
  return out;
}

const MapLayers: React.FC<{
  projection: GeoProjection;
  fc: FeatureCollection<Geometry, { name: string }>;
  pal: (typeof palettes)["dark"];
  t: number;
  frame: number;
  fps: number;
  accent: string;
  danger: string;
  heading: string;
  points: Point[];
  routes: Route[];
  rings: Ring[];
  areas: Area[];
  labels: Label[];
  extra?: FeatureCollection;
  graticule?: boolean;
  sphere?: boolean;
  duration: number;
}> = ({ projection, fc, pal, t, frame, fps, accent, danger, heading, points, routes, rings, areas, labels, extra, graticule, sphere, duration }) => {
  const { width: W, height: H } = useVideoConfig();
  const path = geoPath(projection);
  const proj = (lon: number, lat: number) => projection([lon, lat]) ?? [-999, -999];
  return (
    <svg width={W} height={H} style={{ position: "absolute" }}>
      {sphere ? (
        <path d={path({ type: "Sphere" }) ?? ""} fill={pal.ocean} stroke={accent} strokeOpacity={0.35} strokeWidth={3} />
      ) : (
        <rect width={W} height={H} fill={pal.ocean} />
      )}
      {graticule && <path d={path(geoGraticule10()) ?? ""} fill="none" stroke={pal.grid} strokeWidth={1} />}
      {fc.features.map((f, i) => {
        const area = areas.find((a) => a.name.toLowerCase() === f.properties.name.toLowerCase());
        const on = area ? ease(t, area.at ?? 0, (area.at ?? 0) + 0.12) : 0;
        return (
          <path
            key={i}
            d={path(f as Feature) ?? ""}
            fill={area ? mix(pal.land, area.color ?? accent, on * 0.85) : pal.land}
            stroke={pal.border}
            strokeWidth={1.2}
          />
        );
      })}
      {extra?.features.map((f, i) => {
        const p = (f.properties ?? {}) as { fill?: string; stroke?: string; width?: number };
        return (
          <path key={`x${i}`} d={path(f) ?? ""} fill={p.fill ?? "none"} stroke={p.stroke ?? accent} strokeWidth={p.width ?? 3} />
        );
      })}
      {rings.map((r, i) => {
        const p = ease(t, r.start ?? 0.2, r.end ?? 0.8);
        if (p <= 0) return null;
        const circle = geoCircle().center([r.lon, r.lat]).radius(((r.radiusKm * p) / R) * (180 / Math.PI))();
        const c = r.color ?? danger;
        const [lx, ly] = proj(r.lon, r.lat + ((r.radiusKm / R) * 180) / Math.PI);
        return (
          <g key={`r${i}`}>
            <path d={path(circle) ?? ""} fill={c} fillOpacity={0.18} stroke={c} strokeWidth={4} />
            {r.label && p > 0.95 && (
              <text x={lx} y={ly - 14} fill={c} fontFamily={heading} fontSize={34} textAnchor="middle" stroke="#000" strokeWidth={6} paintOrder="stroke">
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {routes.map((r, i) => {
        const p = ease(t, r.start ?? 0.15, r.end ?? 0.85);
        if (p <= 0) return null;
        const pts = partial(r.coords.map(([lo, la]) => proj(lo, la) as [number, number]), p);
        const head = pts[pts.length - 1];
        const c = r.color ?? accent;
        return (
          <g key={`ro${i}`}>
            <polyline
              points={pts.map((q) => q.join(",")).join(" ")}
              fill="none"
              stroke={c}
              strokeWidth={r.width ?? 7}
              strokeDasharray={r.dashed ? "18 14" : undefined}
              strokeLinecap="round"
              strokeLinejoin="round"
              style={{ filter: `drop-shadow(0 0 8px ${c})` }}
            />
            <g transform={`translate(${head[0]},${head[1]})`}>{markerGlyph(r.marker, c)}</g>
            {r.label && (
              <text x={head[0] + 22} y={head[1] - 18} fill="#fff" fontFamily={heading} fontSize={36} stroke="#000" strokeWidth={6} paintOrder="stroke">
                {r.label}
              </text>
            )}
            {r.card && (
              <foreignObject x={head[0] + 24} y={head[1] + 10} width={320} height={110}>
                <div style={{ display: "flex", gap: 12, alignItems: "center", background: "rgba(0,0,0,0.7)", borderRadius: 12, padding: 10, border: `3px solid ${c}` }}>
                  {r.card.image && <Img src={src(r.card.image)!} style={{ width: 80, height: 80, borderRadius: 40, objectFit: "cover" }} />}
                  <div style={{ color: "#fff", fontFamily: heading, fontSize: 30 }}>{r.card.name}</div>
                </div>
              </foreignObject>
            )}
          </g>
        );
      })}
      {points.map((pt, i) => {
        const s = pop(frame, fps, (pt.at ?? 0.1) * duration, 10);
        if (s <= 0.01) return null;
        const [x, y] = proj(pt.lon, pt.lat);
        const c = pt.color ?? accent;
        const pulse = pt.pulse ? (frame % fps) / fps : 0;
        return (
          <g key={`p${i}`} transform={`translate(${x},${y}) scale(${s})`}>
            {pt.pulse && <circle r={14 + pulse * 40} fill="none" stroke={c} strokeWidth={4} opacity={1 - pulse} />}
            <circle r={13} fill={c} stroke="#fff" strokeWidth={4} />
            {pt.label && (
              <text x={22} y={-16} fill={pal.text} fontFamily={heading} fontSize={40} stroke={pal.ocean} strokeWidth={8} paintOrder="stroke">
                {pt.label}
              </text>
            )}
          </g>
        );
      })}
      {labels.map((l, i) => {
        const o = ease(t, l.at ?? 0, (l.at ?? 0) + 0.08);
        const [x, y] = proj(l.lon, l.lat);
        return (
          <text key={`l${i}`} x={x} y={y} opacity={o} fill={pal.text} fontFamily={heading} fontSize={l.size ?? 44} textAnchor="middle" letterSpacing={6} style={{ textTransform: "uppercase" }} stroke={pal.ocean} strokeWidth={8} paintOrder="stroke">
            {l.text}
          </text>
        );
      })}
    </svg>
  );
};

function mix(a: string, b: string, f: number) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const ch = (s: number) => Math.round(((pa >> s) & 255) * (1 - f) + ((pb >> s) & 255) * f);
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}

export type MapProps = BaseProps & {
  view: View;
  from?: View;
  points?: Point[];
  routes?: Route[];
  rings?: Ring[];
  areas?: Area[];
  labels?: Label[];
  extra?: FeatureCollection;
  title?: string;
  style?: keyof typeof palettes;
};

export const MapScene: React.FC<MapProps> = ({
  view,
  from,
  points = [],
  routes = [],
  rings = [],
  areas = [],
  labels = [],
  extra,
  title,
  style = "dark",
  theme,
}) => {
  const th = useTheme(theme);
  const { frame, fps, t, duration } = useProgress();
  const { width: W, height: H } = useVideoConfig();
  const fine = Math.min(view.spanKm, from?.spanKm ?? Infinity) < 2500;
  const fc = useMemo(() => toFC(fine ? countries10 : countries50), [fine]);
  const z = from ? ease(t, 0, 0.35) : 1;
  const a = from ?? view;
  const span = Math.exp(Math.log(a.spanKm) + (Math.log(view.spanKm) - Math.log(a.spanKm)) * z);
  const center: LonLat = [a.center[0] + (view.center[0] - a.center[0]) * z, a.center[1] + (view.center[1] - a.center[1]) * z];
  const projection = geoMercator().center(center).scale(scaleFor({ center, spanKm: span }, W)).translate([W / 2, H / 2 - 60]);
  const pal = palettes[style];
  return (
    <AbsoluteFill>
      <MapLayers
        projection={projection}
        fc={fc}
        pal={pal}
        t={t}
        frame={frame}
        fps={fps}
        accent={th.accent}
        danger={th.danger}
        heading={th.heading}
        points={points}
        routes={routes}
        rings={rings}
        areas={areas}
        labels={labels}
        extra={extra}
        graticule={span > 3000}
        duration={duration}
      />
      {title && <MapTitle text={title} heading={th.heading} color={pal.text} bg={pal.ocean} accent={th.accent} />}
    </AbsoluteFill>
  );
};

const MapTitle: React.FC<{ text: string; heading: string; color: string; bg: string; accent: string }> = ({ text, heading, color, bg, accent }) => {
  const { frame, fps } = useProgress();
  const s = pop(frame, fps, 6);
  return (
    <div
      style={{
        position: "absolute",
        top: 60,
        left: 70,
        padding: "14px 28px",
        background: bg,
        borderLeft: `10px solid ${accent}`,
        fontFamily: heading,
        fontSize: 54,
        color,
        textTransform: "uppercase",
        letterSpacing: 3,
        opacity: s,
        transform: `translateX(${interpolate(s, [0, 1], [-60, 0])}px)`,
        boxShadow: "0 10px 30px rgba(0,0,0,0.4)",
      }}
    >
      {text}
    </div>
  );
};

export const GlobeZoom: React.FC<
  BaseProps & { target: LonLat; startLon?: number; endSpanKm?: number; label?: string; title?: string; style?: keyof typeof palettes }
> = ({ target, startLon, endSpanKm = 600, label, title, style = "dark", theme }) => {
  const th = useTheme(theme);
  const { frame, fps, t, duration } = useProgress();
  const { width: W, height: H } = useVideoConfig();
  const spin = ease(t, 0, 0.45);
  const zoom = ease(t, 0.35, 0.85);
  const lon0 = startLon ?? target[0] + 120;
  const lon = lon0 + (target[0] - lon0) * spin;
  const lat = target[1] * spin;
  const globeScale = 420 * Math.min(W, H) / 1080;
  const endScale = (Math.min(W, H) * R) / endSpanKm / 1.2;
  const scale = Math.exp(Math.log(globeScale) + (Math.log(endScale) - Math.log(globeScale)) * zoom);
  const fc = useMemo(() => toFC(endSpanKm < 2500 ? countries10 : countries50), [endSpanKm]);
  const fcFar = useMemo(() => toFC(countries50), []);
  const projection = geoOrthographic().rotate([-lon, -lat]).scale(scale).translate([W / 2, H / 2 - 40]).clipAngle(90);
  const pal = palettes[style];
  const pin = ease(t, 0.8, 0.88);
  return (
    <AbsoluteFill style={{ backgroundColor: "#04070d" }}>
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 46%, ${th.accent}22 0%, transparent ${30 + zoom * 40}%)` }} />
      <MapLayers
        projection={projection}
        fc={zoom > 0.5 ? fc : fcFar}
        pal={pal}
        t={t}
        frame={frame}
        fps={fps}
        accent={th.accent}
        danger={th.danger}
        heading={th.heading}
        points={pin > 0 ? [{ lon: target[0], lat: target[1], label, at: 0.8, pulse: true }] : []}
        routes={[]}
        rings={[]}
        areas={[]}
        labels={[]}
        graticule
        sphere={zoom < 0.7}
        duration={duration}
      />
      {title && <MapTitle text={title} heading={th.heading} color={pal.text} bg={pal.ocean} accent={th.accent} />}
    </AbsoluteFill>
  );
};
