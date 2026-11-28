import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, Img, interpolate, random } from "remotion";
import { BaseProps, ease, font, pop, src, useProgress, useTheme } from "../theme";

const SHAPES = "path,line,polyline,polygon,circle,rect,ellipse";

function useDrawOn(ref: React.RefObject<HTMLDivElement | null>, frame: number, duration: number, chalk: boolean) {
  useLayoutEffect(() => {
    const root = ref.current;
    if (!root) return;
    const svg = root.querySelector("svg");
    if (svg) {
      svg.setAttribute("width", "100%");
      svg.setAttribute("height", "100%");
    }
    const shapes = Array.from(root.querySelectorAll<SVGGeometryElement>(SHAPES)).filter(
      (el) => !(el.tagName === "rect" && el.getAttribute("width") === "1920"),
    );
    const n = shapes.length || 1;
    const drawEnd = duration * 0.7;
    shapes.forEach((el, i) => {
      if (!el.dataset.orig) {
        el.dataset.orig = JSON.stringify({
          stroke: el.getAttribute("stroke"),
          fill: el.getAttribute("fill"),
          sw: el.getAttribute("stroke-width"),
        });
      }
      const o = JSON.parse(el.dataset.orig) as { stroke: string | null; fill: string | null; sw: string | null };
      const hasStroke = o.stroke && o.stroke !== "none";
      const fill = o.fill ?? "#000";
      const color = chalk ? chalkColor(hasStroke ? o.stroke! : fill) : hasStroke ? o.stroke! : fill;
      let len = 1000;
      try {
        len = el.getTotalLength() || 1000;
      } catch {
        len = 1000;
      }
      const a = (i / n) * drawEnd;
      const b = a + Math.max(12, drawEnd / n);
      const p = Math.max(0, Math.min(1, (frame - a) / (b - a)));
      el.style.stroke = color;
      el.style.strokeWidth = String(chalk ? Math.max(4, Number(o.sw ?? 4)) : o.sw ?? (hasStroke ? 4 : 3));
      el.style.strokeDasharray = String(len);
      el.style.strokeDashoffset = String(len * (1 - p));
      el.style.strokeLinecap = "round";
      const fillOn = fill !== "none" ? Math.max(0, Math.min(1, (frame - b) / 10)) : 0;
      el.style.fill = fill === "none" ? "none" : chalk ? chalkColor(fill) : fill;
      el.style.fillOpacity = String(chalk ? fillOn * 0.25 : fillOn);
    });
    root.querySelectorAll<SVGTextElement>("text").forEach((el, i) => {
      const a = drawEnd * 0.3 + i * 4;
      el.style.opacity = String(Math.max(0, Math.min(1, (frame - a) / 10)));
      if (chalk) el.style.fill = chalkColor(el.getAttribute("fill") ?? "#fff");
    });
  });
}

function chalkColor(c: string): string {
  const lc = c.toLowerCase();
  if (/f59e0b|amber|orange|#f[0-9a-f]{2}0/.test(lc)) return "#ffd27a";
  if (/ef4444|red|#e/.test(lc)) return "#ff8a80";
  if (/22c55e|green/.test(lc)) return "#a7f3a0";
  if (/38bdf8|blue|#3b82f6/.test(lc)) return "#9bd7ff";
  return "#f4f1e8";
}

export const DrawSVG: React.FC<BaseProps & { svg: string; title?: string }> = ({ svg, title, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const ref = useRef<HTMLDivElement>(null);
  useDrawOn(ref, frame, duration, false);
  return (
    <AbsoluteFill style={{ background: th.bg }}>
      <div ref={ref} style={{ position: "absolute", inset: 0 }} dangerouslySetInnerHTML={{ __html: svg }} />
      {title && (
        <div style={{ position: "absolute", top: 60, left: 80, fontFamily: th.heading, fontSize: 64, color: th.fg, textTransform: "uppercase", opacity: pop(frame, fps, 0) }}>
          {title}
        </div>
      )}
    </AbsoluteFill>
  );
};

export const ChalkBoard: React.FC<BaseProps & { svg: string; title?: string }> = ({ svg, title, theme }) => {
  const th = useTheme(theme);
  const hand = font("Caveat");
  const { frame, duration } = useProgress();
  const ref = useRef<HTMLDivElement>(null);
  useDrawOn(ref, frame, duration, true);
  const titleChars = title ? Math.floor(ease(frame, 0, 30) * title.length) : 0;
  return (
    <AbsoluteFill style={{ background: "#5b3a1e", padding: 26 }}>
      <svg width={0} height={0} style={{ position: "absolute" }}>
        <filter id="chalk">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={3} />
          <feDisplacementMap in="SourceGraphic" scale={4} />
        </filter>
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 26,
          borderRadius: 10,
          background: "radial-gradient(ellipse at 40% 30%, #35503f 0%, #263b2f 60%, #1d2d24 100%)",
          boxShadow: "inset 0 0 120px rgba(0,0,0,0.6)",
          overflow: "hidden",
        }}
      >
        <div style={{ position: "absolute", inset: 0, opacity: 0.12, backgroundImage: "radial-gradient(#ffffff 0.8px, transparent 1px)", backgroundSize: "7px 7px" }} />
        <div ref={ref} style={{ position: "absolute", inset: 0, filter: "url(#chalk)" }} dangerouslySetInnerHTML={{ __html: svg }} />
        {title && (
          <div style={{ position: "absolute", top: 30, left: 60, fontFamily: hand, fontSize: 90, color: "#f4f1e8", filter: "url(#chalk)", opacity: 0.92 }}>
            {title.slice(0, titleChars)}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

type Pt = [number, number];

export const BlueprintReveal: React.FC<
  BaseProps & {
    image: string;
    title?: string;
    annotations?: { points: Pt[]; label?: string; color?: string }[];
    stress?: Pt[];
    crack?: Pt;
  }
> = ({ image, title, annotations = [], stress, crack, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const W = 1920, H = 1080;
  const to = ease(frame, duration * 0.12, duration * 0.3);
  const scale = interpolate(frame, [0, duration], [1.04, 1.14]);
  const toPx = (p: Pt) => [p[0] * W, p[1] * H] as Pt;
  const crackP = crack ? ease(frame, duration * 0.78, duration * 0.9) : 0;
  const flash = crack ? interpolate(frame, [duration * 0.9, duration * 0.93, duration * 0.98], [0, 0.8, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const cracks = crack
    ? Array.from({ length: 6 }).map((_, i) => {
        const [cx, cy] = toPx(crack);
        const pts: Pt[] = [[cx, cy]];
        let ang = random(`a${i}`) * Math.PI * 2;
        for (let k = 1; k < 7; k++) {
          ang += (random(`d${i}-${k}`) - 0.5) * 1.2;
          const prev = pts[pts.length - 1];
          pts.push([prev[0] + Math.cos(ang) * 40, prev[1] + Math.sin(ang) * 40]);
        }
        return pts;
      })
    : [];
  return (
    <AbsoluteFill style={{ background: "#0d3b66", overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${scale})` }}>
        <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", opacity: 1 - to }} />
        <AbsoluteFill style={{ opacity: to }}>
          <AbsoluteFill style={{ background: "#0d3b66" }} />
          <AbsoluteFill
            style={{
              backgroundImage:
                "linear-gradient(#8ecae622 2px, transparent 2px), linear-gradient(90deg, #8ecae622 2px, transparent 2px), linear-gradient(#8ecae611 1px, transparent 1px), linear-gradient(90deg, #8ecae611 1px, transparent 1px)",
              backgroundSize: "120px 120px, 120px 120px, 24px 24px, 24px 24px",
            }}
          />
          <Img
            src={src(image)!}
            style={{
              position: "absolute",
              width: "100%",
              height: "100%",
              objectFit: "cover",
              filter: "grayscale(1) contrast(2.4) brightness(1.15) invert(1)",
              mixBlendMode: "screen",
              opacity: 0.55,
            }}
          />
        </AbsoluteFill>
        <svg width={W} height={H} style={{ position: "absolute" }}>
          {annotations.map((a, i) => {
            const st = duration * 0.32 + i * 12;
            const p = ease(frame, st, st + 24);
            const pts = a.points.map(toPx);
            const len = pts.slice(1).reduce((acc, c, k) => acc + Math.hypot(c[0] - pts[k][0], c[1] - pts[k][1]), 0) || 1;
            const end = pts[pts.length - 1];
            return (
              <g key={i}>
                <polyline points={pts.map((q) => q.join(",")).join(" ")} fill="none" stroke={a.color ?? "#e0f4ff"} strokeWidth={5} strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
                {a.label && (
                  <text x={end[0] + 14} y={end[1] - 10} fill={a.color ?? "#e0f4ff"} fontFamily={th.heading} fontSize={38} opacity={p} style={{ textTransform: "uppercase" }}>
                    {a.label}
                  </text>
                )}
              </g>
            );
          })}
          {stress && (
            <polyline
              points={stress.map(toPx).map((q) => q.join(",")).join(" ")}
              fill="none"
              stroke={th.danger}
              strokeWidth={14}
              strokeLinecap="round"
              strokeDasharray="40 30"
              strokeDashoffset={-frame * 6}
              opacity={ease(frame, duration * 0.55, duration * 0.62)}
              style={{ filter: `drop-shadow(0 0 14px ${th.danger})` }}
            />
          )}
          {cracks.map((c, i) => {
            const n = Math.max(1, Math.floor(crackP * c.length));
            return <polyline key={`c${i}`} points={c.slice(0, n).map((q) => q.join(",")).join(" ")} fill="none" stroke="#fff" strokeWidth={5} style={{ filter: `drop-shadow(0 0 10px ${th.danger})` }} />;
          })}
        </svg>
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
      {title && (
        <div style={{ position: "absolute", top: 50, left: 70, fontFamily: th.heading, fontSize: 60, color: "#e0f4ff", textTransform: "uppercase", letterSpacing: 4, opacity: to, borderBottom: "4px solid #e0f4ff" }}>
          {title}
        </div>
      )}
    </AbsoluteFill>
  );
};

export const PhotoAnnotate: React.FC<
  BaseProps & {
    image: string;
    marks: { type: "circle" | "arrow" | "box"; x: number; y: number; r?: number; w?: number; h?: number; label?: string; at?: number }[];
    zoomTo?: { x: number; y: number; scale: number };
  }
> = ({ image, marks, zoomTo, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const W = 1920, H = 1080;
  const z = zoomTo ? ease(frame, duration * 0.1, duration * 0.6) : 0;
  const sc = 1 + (zoomTo ? (zoomTo.scale - 1) * z : 0.06 * (frame / duration));
  const ox = zoomTo ? (0.5 - zoomTo.x) * W * z : 0;
  const oy = zoomTo ? (0.5 - zoomTo.y) * H * z : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <AbsoluteFill style={{ transform: `translate(${ox}px, ${oy}px) scale(${sc})` }}>
        <Img src={src(image)!} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
          {marks.map((m, i) => {
            const st = (m.at ?? 0.3) * duration;
            const p = ease(frame, st, st + 18);
            const x = m.x * W, y = m.y * H, c = th.danger;
            const sw = 8 / sc;
            if (m.type === "circle") {
              const r = (m.r ?? 0.06) * W;
              const len = 2 * Math.PI * r;
              return (
                <g key={i}>
                  <circle cx={x} cy={y} r={r} fill="none" stroke={c} strokeWidth={sw} strokeDasharray={len} strokeDashoffset={len * (1 - p)} transform={`rotate(-90 ${x} ${y})`} />
                  {m.label && <text x={x + r + 16} y={y - r} fill="#fff" fontFamily={th.heading} fontSize={44 / sc} opacity={p} stroke="#000" strokeWidth={6 / sc} paintOrder="stroke">{m.label}</text>}
                </g>
              );
            }
            if (m.type === "box") {
              const w = (m.w ?? 0.15) * W, h = (m.h ?? 0.15) * H;
              const len = 2 * (w + h);
              return (
                <g key={i}>
                  <rect x={x - w / 2} y={y - h / 2} width={w} height={h} fill="none" stroke={c} strokeWidth={sw} strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
                  {m.label && <text x={x - w / 2} y={y - h / 2 - 14} fill="#fff" fontFamily={th.heading} fontSize={44 / sc} opacity={p} stroke="#000" strokeWidth={6 / sc} paintOrder="stroke">{m.label}</text>}
                </g>
              );
            }
            const sx = x - 260, sy = y - 200;
            const ex = sx + (x - 30 - sx) * p, ey = sy + (y - 24 - sy) * p;
            return (
              <g key={i}>
                <line x1={sx} y1={sy} x2={ex} y2={ey} stroke={c} strokeWidth={sw * 1.4} strokeLinecap="round" />
                {p > 0.95 && <polygon points={`${x},${y} ${x - 46},${y - 10} ${x - 22},${y - 44}`} fill={c} />}
                {m.label && <text x={sx - 10} y={sy - 16} fill="#fff" fontFamily={th.heading} fontSize={44 / sc} opacity={p} stroke="#000" strokeWidth={6 / sc} paintOrder="stroke" textAnchor="middle">{m.label}</text>}
              </g>
            );
          })}
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

type Side = { label: string; image?: string; text?: string };

export const SplitCompare: React.FC<BaseProps & { title?: string; left: Side; right: Side; diverge?: { at: number; text: string } }> = ({
  title,
  left,
  right,
  diverge,
  theme,
}) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const a = pop(frame, fps, 0, 15);
  const b = pop(frame, fps, 8, 15);
  const dv = diverge ? ease(frame, diverge.at * duration, diverge.at * duration + 15) : 0;
  const panel = (s: Side, k: number, hot: number) => (
    <div style={{ flex: 1, position: "relative", overflow: "hidden", borderRadius: 16, border: `5px solid ${hot ? th.danger : th.accent}`, background: "#0006" }}>
      {s.image && <Img src={src(s.image)!} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1.05 + 0.05 * k * (frame / duration)})` }} />}
      {hot > 0 && <AbsoluteFill style={{ background: th.danger, opacity: 0.25 * hot }} />}
      {s.text && !s.image && (
        <div style={{ padding: "110px 40px 40px", fontFamily: th.body, fontSize: 48, color: th.fg, lineHeight: 1.3, fontWeight: 600 }}>{s.text}</div>
      )}
      <div style={{ position: "absolute", top: 20, left: 20, background: hot ? th.danger : th.accent, color: "#000", fontFamily: th.heading, fontSize: 44, padding: "6px 20px", borderRadius: 8, textTransform: "uppercase" }}>
        {s.label}
      </div>
      {s.text && s.image && (
        <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, padding: 24, background: "linear-gradient(transparent, #000c)", fontFamily: th.body, fontSize: 34, color: "#fff" }}>
          {s.text}
        </div>
      )}
    </div>
  );
  return (
    <AbsoluteFill style={{ background: th.bg, padding: "50px 70px 250px" }}>
      {title && <div style={{ fontFamily: th.heading, fontSize: 64, color: th.fg, textTransform: "uppercase", marginBottom: 24 }}>{title}</div>}
      <div style={{ display: "flex", gap: 40, flex: 1, position: "relative" }}>
        <div style={{ flex: 1, display: "flex", transform: `translateX(${interpolate(a, [0, 1], [-900, 0])}px)` }}>{panel(left, 1, 0)}</div>
        <div style={{ flex: 1, display: "flex", transform: `translateX(${interpolate(b, [0, 1], [900, 0])}px)` }}>{panel(right, -1, dv)}</div>
        <div style={{ position: "absolute", left: "50%", top: "45%", transform: `translate(-50%,-50%) scale(${pop(frame, fps, 18)})`, width: 120, height: 120, borderRadius: 60, background: th.bg, border: `5px solid ${th.fg}`, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: th.heading, fontSize: 50, color: th.fg }}>
          VS
        </div>
        {diverge && dv > 0 && (
          <div style={{ position: "absolute", bottom: -90, left: "50%", transform: `translateX(-50%) scale(${dv})`, background: th.danger, color: "#fff", fontFamily: th.heading, fontSize: 46, padding: "10px 30px", borderRadius: 10, whiteSpace: "nowrap" }}>
            {diverge.text}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

export const LastNormalMoment: React.FC<BaseProps & { image: string; time: string; remaining: string; place?: string }> = ({
  image,
  time,
  remaining,
  place,
  theme,
}) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const freezeAt = duration * 0.35;
  const live = Math.min(frame, freezeAt);
  const scale = 1.02 + 0.06 * (live / duration);
  const frozen = frame >= freezeAt;
  const flash = interpolate(frame, [freezeAt, freezeAt + 3, freezeAt + 10], [0, 0.9, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s = pop(frame, fps, freezeAt + 4, 12);
  const s2 = pop(frame, fps, freezeAt + 16, 12);
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <Img src={src(image)!} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${scale})`, filter: frozen ? "grayscale(0.85) contrast(1.15)" : undefined }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 40%, #000c 100%)", opacity: frozen ? 1 : 0.4 }} />
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
      {frozen && (
        <div style={{ position: "absolute", left: 90, top: 300 }}>
          {place && <div style={{ fontFamily: th.heading, fontSize: 40, color: th.muted, letterSpacing: 8, textTransform: "uppercase", opacity: s }}>{place}</div>}
          <div style={{ fontFamily: th.heading, fontSize: 170, color: "#fff", lineHeight: 1, transform: `scale(${interpolate(s, [0, 1], [1.4, 1])})`, transformOrigin: "left", opacity: s }}>{time}</div>
          <div style={{ fontFamily: th.heading, fontSize: 64, color: th.danger, textTransform: "uppercase", marginTop: 10, opacity: s2, transform: `translateX(${interpolate(s2, [0, 1], [-40, 0])}px)` }}>{remaining}</div>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const Parallax: React.FC<BaseProps & { image: string; foreground: string; motion?: "push" | "left" | "right" }> = ({
  image,
  foreground,
  motion = "push",
}) => {
  const { frame, duration } = useProgress();
  const t = frame / duration;
  const bgScale = 1.12 + (motion === "push" ? 0.04 * t : 0);
  const fgScale = 1.08 + (motion === "push" ? 0.12 * t : 0);
  const dir = motion === "left" ? -1 : motion === "right" ? 1 : 0;
  const bgX = dir * 30 * t, fgX = dir * -70 * t;
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", transform: `translateX(${bgX}px) scale(${bgScale})` }} />
      <Img
        src={src(image)!}
        style={{
          position: "absolute",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          filter: "blur(18px)",
          transform: `translateX(${bgX}px) scale(${bgScale * 1.04})`,
          WebkitMaskImage: `url(${src(foreground)})`,
          WebkitMaskSize: "cover",
          WebkitMaskPosition: "center",
        }}
      />
      <Img src={src(foreground)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", transform: `translateX(${fgX}px) scale(${fgScale})`, filter: "drop-shadow(0 20px 40px rgba(0,0,0,0.5))" }} />
    </AbsoluteFill>
  );
};


type ForceProps = BaseProps & {
  title?: string;
  nodes: Record<string, Pt>;
  members: { a: string; b: string; stress?: number; label?: string }[];
  loads?: { node: string; dx: number; dy: number; magnitude: string; at?: number }[];
  supports?: { node: string; type: "pin" | "roller" | "fixed" }[];
  failAt?: number;
};

export const ForceDiagram: React.FC<ForceProps> = ({ title, nodes, members, loads = [], supports = [], failAt, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const W = 1920, H = 1080;
  const P = (id: string): Pt => [nodes[id][0] * W, nodes[id][1] * (H - 200) + 40];
  const drawEnd = duration * 0.35;
  const stressOn = ease(frame, duration * 0.45, duration * 0.6);
  const failT = duration * 0.8;
  const broken = failAt !== undefined && frame >= failT;
  const flash = failAt !== undefined ? interpolate(frame, [failT, failT + 3, failT + 12], [0, 0.6, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const colorFor = (st = 0) => (st > 0 ? `rgba(239,68,68,${0.35 + 0.65 * Math.min(1, st)})` : st < 0 ? `rgba(56,189,248,${0.35 + 0.65 * Math.min(1, -st)})` : th.fg);
  return (
    <AbsoluteFill style={{ background: "#0b1a2e" }}>
      <AbsoluteFill style={{ backgroundImage: "linear-gradient(#ffffff0d 1px, transparent 1px), linear-gradient(90deg, #ffffff0d 1px, transparent 1px)", backgroundSize: "40px 40px" }} />
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill={th.accent} />
          </marker>
        </defs>
        {supports.map((s, i) => {
          const [x, y] = P(s.node);
          return (
            <g key={`s${i}`} opacity={ease(frame, 0, 10)}>
              {s.type === "fixed" ? (
                <rect x={x - 40} y={y} width={80} height={24} fill="none" stroke={th.muted} strokeWidth={4} />
              ) : (
                <polygon points={`${x},${y} ${x - 30},${y + 44} ${x + 30},${y + 44}`} fill="none" stroke={th.muted} strokeWidth={4} />
              )}
              {s.type === "roller" && <circle cx={x} cy={y + 56} r={10} fill="none" stroke={th.muted} strokeWidth={4} />}
            </g>
          );
        })}
        {members.map((m, i) => {
          const [x1, y1] = P(m.a);
          const [x2, y2] = P(m.b);
          const len = Math.hypot(x2 - x1, y2 - y1);
          const st = (i / members.length) * drawEnd;
          const p = ease(frame, st, st + Math.max(8, drawEnd / members.length));
          const width = 8 + stressOn * Math.abs(m.stress ?? 0) * 14;
          const color = stressOn > 0 ? colorFor((m.stress ?? 0) * stressOn) : th.fg;
          if (broken && i === failAt) {
            const gap = Math.min(1, (frame - failT) / 10) * 0.12;
            const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
            return (
              <g key={`m${i}`}>
                <line x1={x1} y1={y1} x2={mx - (x2 - x1) * gap} y2={my - (y2 - y1) * gap + gap * 120} stroke={th.danger} strokeWidth={width} strokeLinecap="round" />
                <line x1={mx + (x2 - x1) * gap} y1={my + (y2 - y1) * gap + gap * 160} x2={x2} y2={y2} stroke={th.danger} strokeWidth={width} strokeLinecap="round" />
              </g>
            );
          }
          return (
            <g key={`m${i}`}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={color} strokeWidth={width} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
              {m.label && stressOn > 0.5 && (
                <text x={(x1 + x2) / 2} y={(y1 + y2) / 2 - 18} fill="#fff" fontFamily={th.heading} fontSize={30} textAnchor="middle" stroke="#0b1a2e" strokeWidth={6} paintOrder="stroke">
                  {m.label}
                </text>
              )}
            </g>
          );
        })}
        {Object.keys(nodes).map((id) => {
          const [x, y] = P(id);
          return <circle key={id} cx={x} cy={y} r={12} fill="#0b1a2e" stroke={th.fg} strokeWidth={4} opacity={ease(frame, 0, 12)} />;
        })}
        {loads.map((l, i) => {
          const [x, y] = P(l.node);
          const at = (l.at ?? 0.38) * duration;
          const g = ease(frame, at, at + 14);
          const n = Math.hypot(l.dx, l.dy) || 1;
          const sx = x - (l.dx / n) * 170 * g, sy = y - (l.dy / n) * 170 * g;
          return (
            <g key={`l${i}`} opacity={g}>
              <line x1={sx} y1={sy} x2={x - (l.dx / n) * 18} y2={y - (l.dy / n) * 18} stroke={th.accent} strokeWidth={8} markerEnd="url(#arrow)" />
              <text x={sx} y={sy - 16} fill={th.accent} fontFamily={th.heading} fontSize={36} textAnchor="middle">
                {l.magnitude}
              </text>
            </g>
          );
        })}
      </svg>
      {stressOn > 0 && (
        <div style={{ position: "absolute", right: 60, top: 50, display: "flex", gap: 30, fontFamily: th.heading, fontSize: 30, color: "#fff", opacity: stressOn }}>
          <span><span style={{ color: "#ef4444" }}>■</span> TENSION</span>
          <span><span style={{ color: "#38bdf8" }}>■</span> COMPRESSION</span>
        </div>
      )}
      {title && <div style={{ position: "absolute", top: 50, left: 70, fontFamily: th.heading, fontSize: 60, color: "#fff", textTransform: "uppercase" }}>{title}</div>}
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
    </AbsoluteFill>
  );
};
