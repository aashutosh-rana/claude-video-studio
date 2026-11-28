import React from "react";
import { AbsoluteFill, Img, interpolate } from "remotion";
import { BaseProps, ease, pop, src, useProgress, useTheme } from "../theme";

const parseClock = (v: string | number) => {
  if (typeof v === "number") return v;
  const parts = v.split(":").map(Number);
  return parts.reduce((acc, n) => acc * 60 + n, 0);
};

const hms = (s: number) => {
  const t = Math.max(0, Math.floor(s));
  const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), sec = t % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
};

const useWindow = (startSec: number, holdSec: number) => {
  const { frame, fps } = useProgress();
  const a = startSec * fps, b = (startSec + holdSec) * fps;
  const inn = pop(frame, fps, a, 14);
  const out = ease(frame, b, b + 10);
  return { visible: frame >= a && frame <= b + 12, amount: inn * (1 - out), frame, fps };
};

export const FailureClock: React.FC<
  BaseProps & { label: string; start: string | number; mode?: "countdown" | "clock"; rate?: number; position?: "top-left" | "top-right" }
> = ({ label, start, mode = "countdown", rate = 1, position = "top-left", theme }) => {
  const th = useTheme(theme);
  const { frame, fps } = useProgress();
  const base = parseClock(start);
  const now = mode === "countdown" ? base - (frame / fps) * rate : base + (frame / fps) * rate;
  const urgent = mode === "countdown" && now < 60;
  const blink = urgent && Math.floor(frame / (fps / 2)) % 2 === 0;
  const s = pop(frame, fps, 0, 15);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          top: 40,
          [position === "top-left" ? "left" : "right"]: 50,
          background: "rgba(0,0,0,0.72)",
          border: `3px solid ${urgent ? th.danger : th.accent}`,
          borderRadius: 10,
          padding: "10px 22px",
          transform: `scale(${s})`,
          transformOrigin: position === "top-left" ? "left top" : "right top",
        }}
      >
        <div style={{ fontFamily: th.heading, fontSize: 24, color: th.muted, letterSpacing: 4, textTransform: "uppercase" }}>{label}</div>
        <div style={{ fontFamily: th.heading, fontSize: 60, color: urgent ? (blink ? th.danger : "#fff") : "#fff", fontVariantNumeric: "tabular-nums", lineHeight: 1.05 }}>
          {mode === "countdown" ? "T-" : ""}
          {hms(now)}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const LowerThird: React.FC<BaseProps & { name: string; role?: string; start?: number; hold?: number; image?: string }> = ({
  name,
  role,
  start = 0.4,
  hold = 4.5,
  image,
  theme,
}) => {
  const th = useTheme(theme);
  const { visible, amount } = useWindow(start, hold);
  if (!visible) return <AbsoluteFill />;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 70, bottom: 250, display: "flex", alignItems: "center", gap: 18, opacity: amount, transform: `translateX(${interpolate(amount, [0, 1], [-80, 0])}px)` }}>
        {image && <Img src={src(image)!} style={{ width: 110, height: 110, borderRadius: 55, objectFit: "cover", border: `4px solid ${th.accent}` }} />}
        <div style={{ borderLeft: `10px solid ${th.accent}`, background: "rgba(0,0,0,0.78)", padding: "12px 26px" }}>
          <div style={{ fontFamily: th.heading, fontSize: 50, color: "#fff", textTransform: "uppercase" }}>{name}</div>
          {role && <div style={{ fontFamily: th.body, fontSize: 30, color: th.muted }}>{role}</div>}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const LocationStamp: React.FC<BaseProps & { lines: string[]; start?: number; hold?: number }> = ({ lines, start = 0.3, hold = 4, theme }) => {
  const th = useTheme(theme);
  const { visible, amount, frame, fps } = useWindow(start, hold);
  if (!visible) return <AbsoluteFill />;
  const typed = Math.floor(ease(frame, start * fps, start * fps + 30) * lines.join("").length);
  let used = 0;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 70, top: 60, opacity: amount }}>
        {lines.map((l, i) => {
          const shown = Math.max(0, Math.min(l.length, typed - used));
          used += l.length;
          return (
            <div key={i} style={{ fontFamily: th.mono, fontSize: i === 0 ? 46 : 34, color: i === 0 ? "#fff" : th.accent, letterSpacing: 3, textShadow: "0 3px 10px #000" }}>
              {l.slice(0, shown)}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const ChapterTitle: React.FC<BaseProps & { number?: number; title: string; start?: number; hold?: number }> = ({
  number,
  title,
  start = 0.2,
  hold = 3.2,
  theme,
}) => {
  const th = useTheme(theme);
  const { visible, amount } = useWindow(start, hold);
  if (!visible) return <AbsoluteFill />;
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ marginTop: 60, display: "flex", alignItems: "center", gap: 20, background: "rgba(0,0,0,0.75)", padding: "12px 34px", borderBottom: `6px solid ${th.accent}`, opacity: amount, transform: `translateY(${interpolate(amount, [0, 1], [-50, 0])}px)` }}>
        {number !== undefined && <div style={{ fontFamily: th.heading, fontSize: 56, color: th.accent }}>{String(number).padStart(2, "0")}</div>}
        <div style={{ fontFamily: th.heading, fontSize: 56, color: "#fff", textTransform: "uppercase", letterSpacing: 3 }}>{title}</div>
      </div>
    </AbsoluteFill>
  );
};

export const FactPop: React.FC<BaseProps & { text: string; source?: string; start?: number; hold?: number }> = ({
  text,
  source,
  start = 1,
  hold = 5,
  theme,
}) => {
  const th = useTheme(theme);
  const { visible, amount } = useWindow(start, hold);
  if (!visible) return <AbsoluteFill />;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", right: 60, top: 60, width: 560, background: "rgba(0,0,0,0.8)", borderLeft: `8px solid ${th.accent}`, borderRadius: 8, padding: "18px 24px", opacity: amount, transform: `translateX(${interpolate(amount, [0, 1], [80, 0])}px)` }}>
        <div style={{ fontFamily: th.heading, fontSize: 26, color: th.accent, letterSpacing: 4 }}>FACT</div>
        <div style={{ fontFamily: th.body, fontSize: 34, color: "#fff", fontWeight: 600, lineHeight: 1.3 }}>{text}</div>
        {source && <div style={{ fontFamily: th.body, fontSize: 22, color: th.muted, marginTop: 8 }}>Source: {source}</div>}
      </div>
    </AbsoluteFill>
  );
};

export const Thumbnail: React.FC<
  BaseProps & {
    image: string;
    text: string;
    highlight?: string[];
    host?: string;
    marks?: { type: "circle" | "arrow"; x: number; y: number; r?: number }[];
    badge?: string;
  }
> = ({ image, text, highlight = [], host, marks = [], badge, theme }) => {
  const th = useTheme(theme);
  const words = text.toUpperCase().split(" ");
  const hot = highlight.map((h) => h.toUpperCase());
  const W = 1280, H = 720;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Img src={src(image)!} style={{ width: "100%", height: "100%", objectFit: "cover", filter: "saturate(1.35) contrast(1.15)" }} />
      <AbsoluteFill style={{ background: "linear-gradient(90deg, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0.4) 45%, transparent 70%)" }} />
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {marks.map((m, i) =>
          m.type === "circle" ? (
            <circle key={i} cx={m.x * W} cy={m.y * H} r={(m.r ?? 0.08) * W} fill="none" stroke={th.danger} strokeWidth={12} style={{ filter: "drop-shadow(0 0 8px #000)" }} />
          ) : (
            <g key={i} style={{ filter: "drop-shadow(0 0 8px #000)" }}>
              <line x1={m.x * W - 170} y1={m.y * H - 120} x2={m.x * W - 30} y2={m.y * H - 22} stroke={th.danger} strokeWidth={22} strokeLinecap="round" />
              <polygon points={`${m.x * W},${m.y * H} ${m.x * W - 70},${m.y * H - 10} ${m.x * W - 30},${m.y * H - 66}`} fill={th.danger} />
            </g>
          ),
        )}
      </svg>
      <div style={{ position: "absolute", left: 44, top: 0, bottom: 0, width: host ? 640 : 760, display: "flex", flexWrap: "wrap", alignContent: "center", gap: "0 18px" }}>
        {words.map((w, i) => (
          <span key={i} style={{ fontFamily: th.heading, fontWeight: 700, fontSize: words.length > 4 ? 104 : 128, lineHeight: 1, color: hot.includes(w.replace(/[^A-Z0-9%$]/g, "")) ? th.accent : "#fff", WebkitTextStroke: "3px #000", textShadow: "0 8px 0 #000, 0 0 30px #000" }}>
            {w}
          </span>
        ))}
      </div>
      {host && <Img src={src(host)!} style={{ position: "absolute", right: -30, bottom: -40, height: 640, filter: "drop-shadow(0 0 20px #000)" }} />}
      {badge && (
        <div style={{ position: "absolute", top: 26, right: 26, background: th.danger, color: "#fff", fontFamily: th.heading, fontSize: 40, padding: "6px 18px", borderRadius: 8, transform: "rotate(4deg)" }}>{badge}</div>
      )}
    </AbsoluteFill>
  );
};
