import React from "react";
import { AbsoluteFill, Img, interpolate, random } from "remotion";
import { BaseProps, ease, font, pop, src, useProgress, useTheme } from "../theme";

const paperBg = (paper: string) =>
  `radial-gradient(ellipse at 30% 20%, rgba(255,255,255,0.35), transparent 60%), radial-gradient(ellipse at 80% 90%, rgba(120,90,40,0.25), transparent 55%), ${paper}`;

const Stamp: React.FC<{ text: string; color: string; frame: number; fps: number; delay: number; heading: string; size?: number }> = ({
  text,
  color,
  frame,
  fps,
  delay,
  heading,
  size = 110,
}) => {
  const s = pop(frame, fps, delay, 9);
  if (frame < delay) return null;
  return (
    <div
      style={{
        position: "absolute",
        right: 90,
        bottom: 120,
        transform: `rotate(-14deg) scale(${interpolate(s, [0, 1], [2.6, 1])})`,
        opacity: interpolate(s, [0, 0.3], [0, 0.88], { extrapolateRight: "clamp" }),
        border: `10px solid ${color}`,
        color,
        padding: "8px 34px",
        fontFamily: heading,
        fontSize: size,
        fontWeight: 700,
        letterSpacing: 8,
        borderRadius: 14,
        mixBlendMode: "multiply",
      }}
    >
      {text}
    </div>
  );
};

export const Headline: React.FC<
  BaseProps & { paper: string; date: string; headline: string; subhead?: string; image?: string; price?: string }
> = ({ paper, date, headline, subhead, image, price = "ONE CENT", theme }) => {
  const th = useTheme(theme);
  const serif = font("PlayfairDisplay");
  const { frame, fps, duration } = useProgress();
  const enter = pop(frame, fps, 0, 16);
  const push = ease(frame, duration * 0.25, duration * 0.95);
  const rot = interpolate(enter, [0, 1], [-28, -3]);
  return (
    <AbsoluteFill style={{ background: "#1b1714", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
      <div
        style={{
          width: 1300,
          height: 1500,
          background: paperBg("#e9e0c9"),
          boxShadow: "0 40px 120px rgba(0,0,0,0.7)",
          padding: "50px 60px",
          transform: `translateY(${interpolate(push, [0, 1], [260, 360])}px) rotate(${rot}deg) scale(${interpolate(enter, [0, 1], [0.4, 1]) * interpolate(push, [0, 1], [0.92, 1.25])})`,
          color: "#1d1a16",
          filter: "sepia(0.25) contrast(1.05)",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", fontFamily: serif, fontSize: 22, borderBottom: "3px solid #1d1a16", paddingBottom: 6 }}>
          <span>{date}</span>
          <span>{price}</span>
        </div>
        <div style={{ fontFamily: serif, fontWeight: 900, fontSize: 92, textAlign: "center", margin: "14px 0", letterSpacing: 2 }}>{paper}</div>
        <div style={{ borderTop: "6px double #1d1a16", borderBottom: "6px double #1d1a16", padding: "16px 0", textAlign: "center" }}>
          <div style={{ fontFamily: serif, fontWeight: 900, fontSize: 104, lineHeight: 1.02, textTransform: "uppercase" }}>{headline}</div>
          {subhead && <div style={{ fontFamily: serif, fontSize: 40, marginTop: 12, fontStyle: "italic" }}>{subhead}</div>}
        </div>
        <div style={{ display: "flex", gap: 30, marginTop: 24 }}>
          {image && (
            <Img src={src(image)!} style={{ width: 560, height: 400, objectFit: "cover", filter: "grayscale(1) contrast(1.2)" }} />
          )}
          <div style={{ flex: 1, display: "grid", gridTemplateColumns: image ? "1fr" : "1fr 1fr 1fr", gap: 24 }}>
            {Array.from({ length: image ? 1 : 3 }).map((_, c) => (
              <div key={c}>
                {Array.from({ length: 26 }).map((__, i) => (
                  <div key={i} style={{ height: 9, margin: "8px 0", background: "#5b544a", opacity: 0.55, width: `${70 + random(`${c}-${i}`) * 30}%` }} />
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const DocumentReveal: React.FC<
  BaseProps & {
    title: string;
    kind?: string;
    date?: string;
    from?: string;
    lines: string[];
    highlight?: number[];
    stamp?: string;
    stampColor?: string;
  }
> = ({ title, kind = "REPORT", date, from, lines, highlight = [], stamp, stampColor, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const enter = pop(frame, fps, 0, 18);
  const typeEnd = duration * 0.62;
  const total = lines.join("").length;
  const typed = ease(frame, 10, typeEnd) * total;
  let used = 0;
  return (
    <AbsoluteFill style={{ background: "#2a2622", alignItems: "center", justifyContent: "flex-start", paddingTop: 50 }}>
      <div
        style={{
          width: 1180,
          minHeight: 1000,
          background: paperBg(th.paper),
          padding: "60px 80px",
          boxShadow: "0 30px 90px rgba(0,0,0,0.6)",
          transform: `translateY(${interpolate(enter, [0, 1], [700, 0])}px) rotate(${interpolate(enter, [0, 1], [6, -1])}deg)`,
          fontFamily: th.mono,
          color: th.ink,
          position: "relative",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 30, letterSpacing: 4 }}>
          <span>{kind}</span>
          <span>{date}</span>
        </div>
        {from && <div style={{ fontSize: 28, marginTop: 8, opacity: 0.8 }}>FROM: {from}</div>}
        <div style={{ fontSize: 50, margin: "26px 0 30px", textDecoration: "underline", textTransform: "uppercase" }}>{title}</div>
        {lines.map((line, i) => {
          const shown = Math.max(0, Math.min(line.length, typed - used));
          used += line.length;
          const hl = highlight.includes(i) ? ease(frame, typeEnd + i * 4, typeEnd + i * 4 + 14) : 0;
          return (
            <div key={i} style={{ fontSize: 38, lineHeight: 1.55, position: "relative", marginBottom: 6 }}>
              <span
                style={{
                  backgroundImage: `linear-gradient(transparent 55%, ${th.accent}cc 55%)`,
                  backgroundSize: `${hl * 100}% 100%`,
                  backgroundRepeat: "no-repeat",
                }}
              >
                {line.slice(0, shown)}
              </span>
              {shown > 0 && shown < line.length && <span style={{ opacity: frame % 16 < 8 ? 1 : 0 }}>▌</span>}
            </div>
          );
        })}
        {stamp && <Stamp text={stamp} color={stampColor ?? th.danger} frame={frame} fps={fps} delay={duration * 0.75} heading={th.heading} />}
      </div>
    </AbsoluteFill>
  );
};

export const WarningLedger: React.FC<
  BaseProps & { title?: string; entries: { date: string; text: string; status?: string }[] }
> = ({ title = "Warnings on record", entries, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const per = (duration * 0.8) / Math.max(1, entries.length);
  return (
    <AbsoluteFill style={{ background: "#1f1b17", alignItems: "center", paddingTop: 60 }}>
      <div style={{ width: 1400, background: paperBg(th.paper), padding: "50px 70px", boxShadow: "0 30px 90px rgba(0,0,0,0.6)", minHeight: 780 }}>
        <div style={{ fontFamily: th.heading, fontSize: 64, color: th.ink, textTransform: "uppercase", borderBottom: `4px solid ${th.ink}`, paddingBottom: 12 }}>
          {title}
        </div>
        {entries.map((e, i) => {
          const d = i * per;
          const a = ease(frame, d, d + 10);
          const st = pop(frame, fps, d + per * 0.55, 9);
          return (
            <div
              key={i}
              style={{
                display: "grid",
                gridTemplateColumns: "220px 1fr 260px",
                alignItems: "center",
                borderBottom: `2px solid ${th.ink}33`,
                padding: "18px 0",
                opacity: a,
                transform: `translateX(${interpolate(a, [0, 1], [-30, 0])}px)`,
              }}
            >
              <div style={{ fontFamily: th.mono, fontSize: 32, color: th.ink }}>{e.date}</div>
              <div style={{ fontFamily: th.mono, fontSize: 34, color: th.ink }}>{e.text}</div>
              <div
                style={{
                  justifySelf: "end",
                  fontFamily: th.heading,
                  fontSize: 44,
                  color: th.danger,
                  border: `5px solid ${th.danger}`,
                  padding: "2px 18px",
                  transform: `rotate(-8deg) scale(${frame > d + per * 0.55 ? interpolate(st, [0, 1], [2, 1]) : 0})`,
                  mixBlendMode: "multiply",
                }}
              >
                {e.status ?? "IGNORED"}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const PIN_SPOTS: [number, number, number][] = [
  [180, 120, -6], [760, 90, 4], [1340, 140, -3], [300, 560, 5], [900, 520, -5], [1450, 560, 7], [620, 330, 2], [1150, 330, -7],
];

export const CaseFile: React.FC<
  BaseProps & {
    title?: string;
    items: { image?: string; caption: string; note?: string }[];
    connections?: [number, number][];
  }
> = ({ title = "Case File", items, connections = [], theme }) => {
  const th = useTheme(theme);
  const hand = font("Caveat");
  const { frame, fps, duration } = useProgress();
  const per = (duration * 0.5) / Math.max(1, items.length);
  const push = interpolate(frame, [0, duration], [1, 1.08]);
  const centers = items.map((_, i) => {
    const [x, y] = PIN_SPOTS[i % PIN_SPOTS.length];
    return [x + 170, y + 40] as [number, number];
  });
  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at 50% 40%, #b98a55 0%, #8a6136 70%, #5e3f20 100%)",
        transform: `scale(${push})`,
      }}
    >
      <AbsoluteFill style={{ opacity: 0.25, backgroundImage: "radial-gradient(#00000055 1.5px, transparent 1.6px)", backgroundSize: "9px 9px" }} />
      <div style={{ position: "absolute", top: 30, left: 60, fontFamily: hand, fontSize: 72, color: "#fff8e7", textShadow: "0 3px 6px #0008" }}>{title}</div>
      {items.map((it, i) => {
        const [x, y, r] = PIN_SPOTS[i % PIN_SPOTS.length];
        const s = pop(frame, fps, i * per, 12);
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: 340,
              background: "#fbfaf6",
              padding: "16px 16px 10px",
              boxShadow: "0 18px 30px rgba(0,0,0,0.45)",
              transform: `rotate(${r}deg) scale(${s})`,
            }}
          >
            {it.image ? (
              <Img src={src(it.image)!} style={{ width: 308, height: 220, objectFit: "cover", filter: "sepia(0.3) contrast(1.1)" }} />
            ) : (
              <div style={{ height: 120, fontFamily: hand, fontSize: 44, color: "#222", padding: 8 }}>{it.note}</div>
            )}
            <div style={{ fontFamily: hand, fontSize: 38, color: "#222", marginTop: 6, textAlign: "center" }}>{it.caption}</div>
            <div style={{ position: "absolute", top: -12, left: 156, width: 28, height: 28, borderRadius: 14, background: "radial-gradient(circle at 35% 35%, #ff6b6b, #a30f0f)", boxShadow: "0 4px 6px #0007" }} />
          </div>
        );
      })}
      <svg width={1920} height={1080} style={{ position: "absolute", pointerEvents: "none" }}>
        {connections.map(([a, b], i) => {
          if (!centers[a] || !centers[b]) return null;
          const start = duration * 0.5 + i * 8;
          const p = ease(frame, start, start + 16);
          const [x1, y1] = centers[a];
          const [x2, y2] = centers[b];
          const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 + 60;
          const len = Math.hypot(x2 - x1, y2 - y1) * 1.2;
          return (
            <path
              key={i}
              d={`M${x1},${y1 - 40} Q${mx},${my} ${x2},${y2 - 40}`}
              fill="none"
              stroke="#c1121f"
              strokeWidth={5}
              strokeDasharray={len}
              strokeDashoffset={len * (1 - p)}
              style={{ filter: "drop-shadow(0 3px 2px #0007)" }}
            />
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};

export const VerdictCard: React.FC<
  BaseProps & {
    title?: string;
    subject: string;
    rows: { label: string; value: string }[];
    score?: { label: string; value: number; max: number };
  }
> = ({ title = "The Verdict", subject, rows, score, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const per = (duration * 0.55) / Math.max(1, rows.length + 1);
  const meter = score ? ease(frame, duration * 0.6, duration * 0.85) * (score.value / score.max) : 0;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 30%, #1c2333, ${th.bg})`, alignItems: "center", paddingTop: 50 }}>
      <div style={{ width: 1300, border: `3px solid ${th.accent}`, borderRadius: 20, padding: "40px 60px", background: "rgba(0,0,0,0.35)" }}>
        <div style={{ fontFamily: th.heading, fontSize: 40, color: th.accent, letterSpacing: 10, textTransform: "uppercase" }}>{title}</div>
        <div style={{ fontFamily: th.heading, fontSize: 70, color: th.fg, textTransform: "uppercase", margin: "6px 0 24px" }}>{subject}</div>
        {rows.map((r, i) => {
          const a = pop(frame, fps, (i + 1) * per, 12);
          return (
            <div key={i} style={{ display: "grid", gridTemplateColumns: "360px 1fr", padding: "14px 0", borderTop: `1px solid ${th.muted}44`, opacity: a, transform: `translateY(${interpolate(a, [0, 1], [20, 0])}px)` }}>
              <div style={{ fontFamily: th.heading, fontSize: 36, color: th.muted, textTransform: "uppercase" }}>{r.label}</div>
              <div style={{ fontFamily: th.body, fontSize: 38, color: th.fg, fontWeight: 600 }}>{r.value}</div>
            </div>
          );
        })}
        {score && (
          <div style={{ marginTop: 26 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: th.heading, fontSize: 38, color: th.fg, textTransform: "uppercase" }}>
              <span>{score.label}</span>
              <span style={{ color: th.accent }}>{Math.round(meter * score.max)}/{score.max}</span>
            </div>
            <div style={{ height: 28, background: "#ffffff22", borderRadius: 14, marginTop: 10, overflow: "hidden" }}>
              <div style={{ height: "100%", width: `${meter * 100}%`, background: `linear-gradient(90deg, #22c55e, ${th.accent}, ${th.danger})`, backgroundSize: "1240px 100%" }} />
            </div>
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
