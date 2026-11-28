import React from "react";
import { AbsoluteFill, Img, interpolate } from "remotion";
import { BaseProps, ease, pop, src, useProgress, useTheme } from "../theme";

const W = 1920, H = 1080;
type Pt = [number, number];

const Hud: React.FC<{ rows: [string, string][]; heading: string; accent: string; note?: string }> = ({ rows, heading, accent, note }) => (
  <div style={{ position: "absolute", top: 50, left: 60, background: "rgba(0,0,0,0.65)", border: `3px solid ${accent}`, borderRadius: 12, padding: "18px 26px", minWidth: 420 }}>
    {rows.map(([k, v]) => (
      <div key={k} style={{ display: "flex", justifyContent: "space-between", gap: 30, fontFamily: heading, fontSize: 38, color: "#fff", textTransform: "uppercase" }}>
        <span style={{ opacity: 0.7 }}>{k}</span>
        <span style={{ color: accent, fontVariantNumeric: "tabular-nums" }}>{v}</span>
      </div>
    ))}
    {note && <div style={{ fontFamily: heading, fontSize: 22, color: "#fff", opacity: 0.55, marginTop: 8 }}>{note}</div>}
  </div>
);

export const BlastWave: React.FC<
  BaseProps & {
    image?: string;
    center?: Pt;
    metersPerPixel: number;
    energyKtTNT: number;
    realSeconds?: number;
    zones?: { radiusM: number; label: string }[];
  }
> = ({ image, center = [0.5, 0.55], metersPerPixel, energyKtTNT, realSeconds = 2, zones = [], theme }) => {
  const th = useTheme(theme);
  const { frame, duration } = useProgress();
  const E = energyKtTNT * 4.184e12;
  const rho = 1.225;
  const tPhys = Math.max(1e-4, (frame / duration) * realSeconds);
  const R = 1.03 * Math.pow((E * tPhys * tPhys) / rho, 0.2);
  const speed = (0.4 * R) / tPhys;
  const [cx, cy] = [center[0] * W, center[1] * H];
  const rPx = R / metersPerPixel;
  const shake = Math.max(0, 1 - frame / 20) * 14;
  return (
    <AbsoluteFill style={{ background: "#111", overflow: "hidden", transform: `translate(${Math.sin(frame * 3) * shake}px, ${Math.cos(frame * 2.3) * shake}px)` }}>
      {image && <Img src={src(image)!} style={{ width: "100%", height: "100%", objectFit: "cover", filter: "saturate(0.6) brightness(0.8)" }} />}
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <defs>
          <radialGradient id="fire">
            <stop offset="0%" stopColor="#fff7cc" />
            <stop offset="35%" stopColor="#ffb703" />
            <stop offset="70%" stopColor="#fb5607" stopOpacity={0.7} />
            <stop offset="100%" stopColor="#6a040f" stopOpacity={0} />
          </radialGradient>
        </defs>
        {zones.map((z, i) => {
          const reached = R >= z.radiusM;
          const zr = z.radiusM / metersPerPixel;
          return (
            <g key={i} opacity={reached ? 1 : 0.35}>
              <circle cx={cx} cy={cy} r={zr} fill="none" stroke="#fff" strokeDasharray="14 12" strokeWidth={3} />
              <text x={cx + zr * 0.71 + 10} y={cy - zr * 0.71} fill="#fff" fontFamily={th.heading} fontSize={30} stroke="#000" strokeWidth={5} paintOrder="stroke">
                {z.label}
              </text>
            </g>
          );
        })}
        <circle cx={cx} cy={cy} r={Math.min(rPx * 0.35, 260)} fill="url(#fire)" opacity={interpolate(frame, [0, duration], [1, 0.5])} />
        <circle cx={cx} cy={cy} r={rPx} fill="#ffffff" fillOpacity={0.08} stroke="#ffffff" strokeWidth={8} style={{ filter: "drop-shadow(0 0 18px #fff)" }} />
        <circle cx={cx} cy={cy} r={rPx * 0.96} fill="none" stroke={th.accent} strokeWidth={4} opacity={0.7} />
      </svg>
      <Hud
        heading={th.heading}
        accent={th.accent}
        rows={[
          ["Time", `${tPhys.toFixed(2)} s`],
          ["Shock radius", R >= 1000 ? `${(R / 1000).toFixed(2)} km` : `${Math.round(R)} m`],
          ["Front speed", `${Math.round(speed * 3.6).toLocaleString("en-US")} km/h`],
          ["Energy", `${energyKtTNT} kt TNT`],
        ]}
        note="Sedov–Taylor blast model (approximation)"
      />
    </AbsoluteFill>
  );
};

export const FloodFront: React.FC<
  BaseProps & { image?: string; path: Pt[]; depthM: number; lengthKm: number; realMinutes?: number; frictionFactor?: number; label?: string }
> = ({ image, path, depthM, lengthKm, realMinutes = 30, frictionFactor = 0.5, label, theme }) => {
  const th = useTheme(theme);
  const { frame, duration } = useProgress();
  const celerity = 2 * Math.sqrt(9.81 * depthM) * frictionFactor;
  const tSec = (frame / duration) * realMinutes * 60;
  const distKm = Math.min(lengthKm, (celerity * tSec) / 1000);
  const p = distKm / lengthKm;
  const pts = path.map(([x, y]) => [x * W, y * H] as Pt);
  const segs = pts.slice(1).map((c, i) => Math.hypot(c[0] - pts[i][0], c[1] - pts[i][1]));
  const total = segs.reduce((a, b) => a + b, 0);
  let left = total * p;
  const shown: Pt[] = [pts[0]];
  for (let i = 0; i < segs.length && left > 0; i++) {
    const f = Math.min(1, left / segs[i]);
    shown.push([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f]);
    left -= segs[i];
  }
  const head = shown[shown.length - 1];
  const hh = Math.floor(tSec / 3600), mm = Math.floor((tSec % 3600) / 60), ss = Math.floor(tSec % 60);
  const clock = `${hh > 0 ? `${hh}:${String(mm).padStart(2, "0")}` : mm}:${String(ss).padStart(2, "0")}`;
  return (
    <AbsoluteFill style={{ background: "#0b1424", overflow: "hidden" }}>
      {image && <Img src={src(image)!} style={{ width: "100%", height: "100%", objectFit: "cover", filter: "saturate(0.7) brightness(0.75)" }} />}
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <polyline points={pts.map((q) => q.join(",")).join(" ")} fill="none" stroke="#ffffff" strokeOpacity={0.25} strokeWidth={4} strokeDasharray="10 10" />
        <polyline points={shown.map((q) => q.join(",")).join(" ")} fill="none" stroke="#1d4ed8" strokeOpacity={0.55} strokeWidth={70} strokeLinecap="round" strokeLinejoin="round" />
        <polyline points={shown.map((q) => q.join(",")).join(" ")} fill="none" stroke="#60a5fa" strokeWidth={26} strokeLinecap="round" strokeLinejoin="round" style={{ filter: "drop-shadow(0 0 16px #60a5fa)" }} />
        <circle cx={head[0]} cy={head[1]} r={30 + Math.sin(frame / 3) * 4} fill="#e0f2fe" opacity={0.9} />
        {label && (
          <text x={head[0] + 40} y={head[1] - 30} fill="#fff" fontFamily={th.heading} fontSize={40} stroke="#000" strokeWidth={6} paintOrder="stroke">
            {label}
          </text>
        )}
      </svg>
      <Hud
        heading={th.heading}
        accent="#60a5fa"
        rows={[
          ["Elapsed", clock],
          ["Front", `${distKm.toFixed(1)} km`],
          ["Speed", `${Math.round(celerity * 3.6)} km/h`],
          ["Initial depth", `${depthM} m`],
        ]}
        note="Ritter dam-break model with friction factor (approximation)"
      />
    </AbsoluteFill>
  );
};

type Shape = "person" | "building" | "tower" | "spire" | "statue" | "dome" | "wave" | "cloud" | "ship" | "bar";

const PRESETS: Record<string, { height: number; shape: Shape; width?: number }> = {
  "Person": { height: 1.75, shape: "person" },
  "Double-decker bus": { height: 4.4, shape: "building", width: 11 },
  "House": { height: 8, shape: "building", width: 10 },
  "10-storey building": { height: 30, shape: "building", width: 20 },
  "Blue whale": { height: 30, shape: "bar", width: 30 },
  "Statue of Liberty": { height: 93, shape: "statue" },
  "Big Ben": { height: 96, shape: "spire" },
  "Qutub Minar": { height: 73, shape: "tower" },
  "Taj Mahal": { height: 73, shape: "dome", width: 90 },
  "Eiffel Tower": { height: 330, shape: "spire" },
  "Empire State Building": { height: 443, shape: "spire" },
  "Burj Khalifa": { height: 828, shape: "spire" },
  "Titanic": { height: 53, shape: "ship", width: 269 },
};

const Silhouette: React.FC<{ shape: Shape; w: number; h: number; color: string }> = ({ shape, w, h, color }) => {
  const s = { fill: color };
  switch (shape) {
    case "person":
      return (
        <g {...s}>
          <circle cx={w / 2} cy={-h * 0.9} r={h * 0.1} />
          <rect x={w / 2 - h * 0.12} y={-h * 0.78} width={h * 0.24} height={h * 0.45} rx={h * 0.05} />
          <rect x={w / 2 - h * 0.11} y={-h * 0.35} width={h * 0.09} height={h * 0.35} />
          <rect x={w / 2 + h * 0.02} y={-h * 0.35} width={h * 0.09} height={h * 0.35} />
        </g>
      );
    case "statue":
      return <path {...s} d={`M${w * 0.3},0 L${w * 0.7},0 L${w * 0.66},${-h * 0.45} L${w * 0.58},${-h * 0.5} L${w * 0.6},${-h * 0.82} L${w * 0.52},${-h * 0.86} L${w * 0.62},${-h} L${w * 0.66},${-h * 0.98} L${w * 0.58},${-h * 0.84} L${w * 0.44},${-h * 0.8} L${w * 0.42},${-h * 0.5} L${w * 0.34},${-h * 0.45} Z`} />;
    case "spire":
      return <path {...s} d={`M0,0 L${w},0 L${w * 0.62},${-h * 0.55} L${w * 0.56},${-h * 0.85} L${w * 0.5},${-h} L${w * 0.44},${-h * 0.85} L${w * 0.38},${-h * 0.55} Z`} />;
    case "tower":
      return <path {...s} d={`M${w * 0.15},0 L${w * 0.85},0 L${w * 0.62},${-h} L${w * 0.38},${-h} Z`} />;
    case "dome":
      return <path {...s} d={`M0,0 L${w},0 L${w},${-h * 0.45} L${w * 0.75},${-h * 0.45} Q${w * 0.75},${-h * 0.95} ${w * 0.5},${-h} Q${w * 0.25},${-h * 0.95} ${w * 0.25},${-h * 0.45} L0,${-h * 0.45} Z`} />;
    case "wave":
      return <path {...s} d={`M0,0 L${w},0 L${w},${-h * 0.6} Q${w * 0.85},${-h * 1.1} ${w * 0.55},${-h} Q${w * 0.7},${-h * 0.8} ${w * 0.5},${-h * 0.65} Q${w * 0.25},${-h * 0.4} 0,${-h * 0.35} Z`} />;
    case "cloud":
      return (
        <g {...s}>
          <rect x={w * 0.42} y={-h * 0.7} width={w * 0.16} height={h * 0.7} />
          <ellipse cx={w / 2} cy={-h * 0.78} rx={w / 2} ry={h * 0.22} />
        </g>
      );
    case "ship":
      return <path {...s} d={`M0,${-h * 0.35} L${w},${-h * 0.35} L${w * 0.92},0 L${w * 0.06},0 Z M${w * 0.2},${-h * 0.35} L${w * 0.2},${-h * 0.6} L${w * 0.75},${-h * 0.6} L${w * 0.75},${-h * 0.35} Z M${w * 0.3},${-h * 0.6} L${w * 0.3},${-h} L${w * 0.36},${-h} L${w * 0.36},${-h * 0.6} Z M${w * 0.5},${-h * 0.6} L${w * 0.5},${-h} L${w * 0.56},${-h} L${w * 0.56},${-h * 0.6} Z`} />;
    case "bar":
      return <rect {...s} x={0} y={-h} width={w} height={h} rx={Math.min(w, h) * 0.2} />;
    default:
      return <rect {...s} x={0} y={-h} width={w} height={h} />;
  }
};

export const ScaleIt: React.FC<
  BaseProps & {
    title?: string;
    subject: { name: string; height: number; shape?: Shape; width?: number };
    compare: (string | { name: string; height: number; shape?: Shape; width?: number })[];
  }
> = ({ title, subject, compare, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const items = compare.map((c) => (typeof c === "string" ? { name: c, ...(PRESETS[c] ?? { height: 10, shape: "bar" as Shape }) } : c));
  const all = [...items, subject];
  const maxH = Math.max(...all.map((i) => i.height));
  const pxPerM = 620 / maxH;
  const ground = 850;
  const grow = ease(frame, duration * 0.3, duration * 0.75);
  let x = 160;
  const placed = all.map((it, i) => {
    const w = Math.max(60, Math.min(420, (it.width ?? it.height * 0.3) * pxPerM));
    const pos = x;
    x += Math.max(w, it.name.length * 19) + 70;
    return { ...it, w, x: pos, isSubject: i === all.length - 1 };
  });
  const fit = Math.min(1, 1700 / x);
  return (
    <AbsoluteFill style={{ background: `linear-gradient(${th.bg}, #1c2a44)` }}>
      {title && <div style={{ position: "absolute", top: 50, left: 80, fontFamily: th.heading, fontSize: 64, color: th.fg, textTransform: "uppercase" }}>{title}</div>}
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <g transform={`translate(${(1 - fit) * 900},${(1 - fit) * ground}) scale(${fit})`}>
          <line x1={0} x2={W / fit} y1={ground} y2={ground} stroke={th.muted} strokeWidth={4} />
          {placed.map((p, i) => {
            const s = pop(frame, fps, i * 6, 14);
            const h = p.height * pxPerM * (p.isSubject ? grow : s);
            const shown = p.isSubject ? p.height * grow : p.height;
            return (
              <g key={i} transform={`translate(${p.x},${ground})`}>
                <Silhouette shape={p.shape ?? "bar"} w={p.w} h={h} color={p.isSubject ? th.danger : th.muted} />
                <text x={p.w / 2} y={50} fill={p.isSubject ? th.danger : th.fg} fontFamily={th.heading} fontSize={34} textAnchor="middle" style={{ textTransform: "uppercase" }}>
                  {p.name}
                </text>
                <text x={p.w / 2} y={-h - 18} fill={p.isSubject ? th.danger : th.fg} fontFamily={th.heading} fontSize={40} textAnchor="middle" opacity={p.isSubject ? (grow > 0 ? 1 : 0) : s}>
                  {Math.round(shown)} m
                </text>
              </g>
            );
          })}
        </g>
      </svg>
    </AbsoluteFill>
  );
};

export const SCALE_PRESETS = Object.keys(PRESETS);
