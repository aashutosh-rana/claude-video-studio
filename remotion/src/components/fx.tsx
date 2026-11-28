import React from "react";
import { AbsoluteFill, Img, interpolate, random, useVideoConfig } from "remotion";
import { BaseProps, ease, font, pop, src, useProgress, useTheme } from "../theme";

const useSize = () => {
  const { width, height } = useVideoConfig();
  return { W: width, H: height, u: Math.min(width, height) / 1080 };
};

export const BackdropWord: React.FC<BaseProps & { word: string; color?: string; fontName?: string; outline?: boolean; y?: number }> = ({
  word,
  color,
  fontName = "Anton",
  outline = false,
  y = 0.42,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H } = useSize();
  const { frame, fps } = useProgress();
  const s = pop(frame, fps, 0, 12);
  const size = Math.min((W * 1.6) / Math.max(3, word.length), H * 0.5);
  const c = color ?? th.accent;
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: H * y - size / 2,
          textAlign: "center",
          fontFamily: font(fontName),
          fontSize: size,
          lineHeight: 1,
          textTransform: "uppercase",
          color: outline ? "transparent" : c,
          WebkitTextStroke: outline ? `${size / 40}px ${c}` : undefined,
          opacity: interpolate(s, [0, 0.4], [0, 1], { extrapolateRight: "clamp" }),
          transform: `translateY(${interpolate(s, [0, 1], [-H * 0.15, 0])}px) scale(${interpolate(s, [0, 1], [1.25, 1])})`,
          textShadow: outline ? undefined : "0 20px 60px rgba(0,0,0,0.45)",
          whiteSpace: "nowrap",
        }}
      >
        {word}
      </div>
    </AbsoluteFill>
  );
};

export const HugeStrike: React.FC<BaseProps & { word: string; strikeAt?: number; color?: string; y?: number }> = ({
  word,
  strikeAt = 0.55,
  color,
  y = 0.42,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H } = useSize();
  const { frame, fps, duration } = useProgress();
  const s = pop(frame, fps, 0, 16);
  const strike = ease(frame, duration * strikeAt, duration * strikeAt + 10);
  const size = Math.min((W * 1.8) / Math.max(3, word.length), H * 0.45);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 0, right: 0, top: H * y - size / 2, display: "flex", justifyContent: "center" }}>
        <div style={{ position: "relative", fontFamily: font("InstrumentSerif"), fontStyle: "italic", fontSize: size, lineHeight: 1, color: th.fg, opacity: s, textShadow: "0 20px 60px rgba(0,0,0,0.5)" }}>
          {word}
          <div
            style={{
              position: "absolute",
              left: "-4%",
              top: "52%",
              height: size * 0.09,
              width: `${108 * strike}%`,
              background: color ?? th.danger,
              transform: "rotate(-4deg)",
              borderRadius: size * 0.05,
              boxShadow: "0 6px 20px rgba(0,0,0,0.4)",
            }}
          />
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const CrayonWrite: React.FC<BaseProps & { word: string; color?: string; y?: number }> = ({ word, color = "#e11d48", y = 0.4 }) => {
  const { W, H } = useSize();
  const { frame, duration } = useProgress();
  const write = ease(frame, 0, duration * 0.45);
  const under = ease(frame, duration * 0.5, duration * 0.62);
  const size = Math.min((W * 1.5) / Math.max(3, word.length), H * 0.4);
  const w = size * word.length * 0.62;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 0, right: 0, top: H * y - size / 2, display: "flex", justifyContent: "center" }}>
        <div style={{ position: "relative" }}>
          <div
            style={{
              fontFamily: font("PermanentMarker"),
              fontSize: size,
              lineHeight: 1.1,
              color,
              clipPath: `inset(0 ${100 - write * 100}% 0 0)`,
              filter: "url(#crayon)",
              transform: "rotate(-3deg)",
            }}
          >
            {word}
          </div>
          <svg width={w * 1.1} height={size * 0.4} style={{ position: "absolute", left: -w * 0.05, top: size * 1.02, overflow: "visible" }}>
            <defs>
              <filter id="crayon">
                <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves={2} seed={4} />
                <feDisplacementMap in="SourceGraphic" scale={3} />
              </filter>
            </defs>
            <path
              d={`M0,${size * 0.12} Q${w * 0.5},${size * 0.28} ${w * 1.05},${size * 0.05}`}
              fill="none"
              stroke={color}
              strokeWidth={size * 0.07}
              strokeLinecap="round"
              pathLength={1}
              strokeDasharray={1}
              strokeDashoffset={1 - under}
              filter="url(#crayon)"
            />
          </svg>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const LedSign: React.FC<BaseProps & { text: string; color?: string; dim?: number; y?: number }> = ({ text, color = "#ff3b5c", dim = 0.55, y = 0.3 }) => {
  const { W, H } = useSize();
  const { frame, duration } = useProgress();
  const lights = ease(frame, 0, 12) * dim;
  const typed = Math.floor(ease(frame, 10, duration * 0.55) * text.length);
  const size = Math.min((W * 1.3) / Math.max(4, text.length), H * 0.22);
  const flicker = 0.85 + 0.15 * random(`f${Math.floor(frame / 3)}`);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: "#000", opacity: lights }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: H * y, textAlign: "center" }}>
        <span
          style={{
            fontFamily: font("SpaceMono"),
            fontWeight: 700,
            fontSize: size,
            letterSpacing: size * 0.08,
            color,
            textTransform: "uppercase",
            opacity: flicker,
            textShadow: `0 0 ${size * 0.15}px ${color}, 0 0 ${size * 0.4}px ${color}, 0 0 ${size * 0.8}px ${color}`,
            WebkitMaskImage: `radial-gradient(circle, #000 62%, transparent 68%)`,
            WebkitMaskSize: `${Math.max(4, size / 16)}px ${Math.max(4, size / 16)}px`,
          }}
        >
          {text.slice(0, typed)}
        </span>
      </div>
    </AbsoluteFill>
  );
};

export const Receipt: React.FC<
  BaseProps & { title: string; subtitle?: string; items: { label: string; value: string }[]; total?: { label: string; value: string }; footer?: string; image?: string }
> = ({ title, subtitle, items, total, footer, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const mono = font("SpaceMono");
  const rows = items.length + (total ? 3 : 1) + 4;
  const lineH = 46 * u;
  const fullH = rows * lineH + 160 * u;
  const fed = ease(frame, 0, duration * 0.7) * fullH;
  const per = (duration * 0.7) / Math.max(1, items.length + 2);
  return (
    <AbsoluteFill style={{ background: image ? undefined : "#1f1b17" }}>
      {image && <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "blur(14px) brightness(0.45)" }} />}
      <div style={{ position: "absolute", top: H * 0.06, left: W / 2 - 330 * u, width: 660 * u, height: 26 * u, background: "#2b2b2b", borderRadius: 12 * u, boxShadow: "0 10px 30px #0008" }} />
      <div style={{ position: "absolute", top: H * 0.06 + 13 * u, left: W / 2 - 300 * u, width: 600 * u, height: Math.min(fed, H * 0.9), overflow: "hidden" }}>
        <div
          style={{
            position: "absolute",
            bottom: 0,
            width: "100%",
            height: fullH,
            background: "#fbfaf5",
            padding: `${40 * u}px ${40 * u}px ${60 * u}px`,
            fontFamily: mono,
            color: "#1c1c1c",
            boxSizing: "border-box",
            clipPath: `polygon(0 0, 100% 0, 100% calc(100% - ${16 * u}px), ${Array.from({ length: 20 })
              .map((_, i) => `${100 - (i + 0.5) * 5}% 100%, ${100 - (i + 1) * 5}% calc(100% - ${16 * u}px)`)
              .join(", ")})`,
          }}
        >
          <div style={{ textAlign: "center", fontSize: 40 * u, fontWeight: 700, textTransform: "uppercase" }}>{title}</div>
          {subtitle && <div style={{ textAlign: "center", fontSize: 24 * u, opacity: 0.7 }}>{subtitle}</div>}
          <div style={{ borderTop: `${3 * u}px dashed #1c1c1c`, margin: `${20 * u}px 0` }} />
          {items.map((it, i) => (
            <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: 28 * u, lineHeight: `${lineH}px`, opacity: frame > i * per ? 1 : 0.15 }}>
              <span>{it.label}</span>
              <span style={{ fontWeight: 700 }}>{it.value}</span>
            </div>
          ))}
          {total && (
            <>
              <div style={{ borderTop: `${3 * u}px dashed #1c1c1c`, margin: `${20 * u}px 0` }} />
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 38 * u, fontWeight: 700, color: th.danger }}>
                <span>{total.label}</span>
                <span>{total.value}</span>
              </div>
            </>
          )}
          {footer && <div style={{ textAlign: "center", fontSize: 22 * u, marginTop: 30 * u, opacity: 0.7 }}>{footer}</div>}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const TIER_COLORS = ["#ff7f7f", "#ffbf7f", "#ffdf7f", "#bfff7f", "#7fbfff", "#bf7fff"];

export const TierList: React.FC<
  BaseProps & { title?: string; tiers: { label: string; items: string[] }[]; highlight?: { item: string; tier: number } }
> = ({ title, tiers, highlight, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const rowH = Math.min(150 * u, (H * 0.72) / tiers.length);
  const all = tiers.flatMap((t, ti) => t.items.map((it) => ({ it, ti })));
  const per = (duration * 0.5) / Math.max(1, all.length);
  const flyStart = duration * 0.62;
  const fly = highlight ? ease(frame, flyStart, flyStart + 20) : 0;
  let k = 0;
  return (
    <AbsoluteFill style={{ background: "#111", padding: `${H * 0.05}px ${W * 0.05}px` }}>
      {title && <div style={{ fontFamily: th.heading, fontSize: 64 * u, color: "#fff", textTransform: "uppercase", marginBottom: 20 * u }}>{title}</div>}
      {tiers.map((t, ti) => (
        <div key={ti} style={{ display: "flex", height: rowH, borderBottom: `${4 * u}px solid #000`, background: "#1c1c1c" }}>
          <div style={{ width: rowH, background: TIER_COLORS[ti % TIER_COLORS.length], display: "flex", alignItems: "center", justifyContent: "center", fontFamily: th.heading, fontSize: rowH * 0.5, color: "#111" }}>
            {t.label}
          </div>
          <div style={{ display: "flex", gap: 14 * u, alignItems: "center", padding: `0 ${16 * u}px`, flexWrap: "wrap" }}>
            {t.items.map((it, ii) => {
              const d = k++ * per;
              const s = pop(frame, fps, d, 12);
              if (highlight && highlight.item === it) return <div key={ii} style={{ width: 0 }} />;
              return (
                <div key={ii} style={{ background: "#2f2f2f", color: "#fff", fontFamily: th.body, fontWeight: 600, fontSize: 30 * u, padding: `${12 * u}px ${20 * u}px`, borderRadius: 10 * u, transform: `scale(${s})` }}>
                  {it}
                </div>
              );
            })}
            {highlight && highlight.tier === ti && fly > 0.98 && (
              <div style={{ background: th.accent, color: "#111", fontFamily: th.body, fontWeight: 800, fontSize: 32 * u, padding: `${12 * u}px ${20 * u}px`, borderRadius: 10 * u, boxShadow: `0 0 30px ${th.accent}` }}>
                {highlight.item}
              </div>
            )}
          </div>
        </div>
      ))}
      {highlight && fly > 0 && fly < 0.98 && (
        <div
          style={{
            position: "absolute",
            left: interpolate(fly, [0, 1], [W * 0.5, W * 0.05 + rowH + 20 * u]),
            top: interpolate(fly, [0, 1], [H * 0.85, H * 0.05 + (title ? 90 * u : 0) + highlight.tier * rowH + rowH * 0.3]) - 120 * u * Math.sin(fly * Math.PI),
            background: th.accent,
            color: "#111",
            fontFamily: th.body,
            fontWeight: 800,
            fontSize: 32 * u,
            padding: `${12 * u}px ${20 * u}px`,
            borderRadius: 10 * u,
            transform: `rotate(${(1 - fly) * 20}deg) scale(${1 + 0.3 * Math.sin(fly * Math.PI)})`,
            boxShadow: `0 0 40px ${th.accent}`,
          }}
        >
          {highlight.item}
        </div>
      )}
    </AbsoluteFill>
  );
};

export const Messages: React.FC<
  BaseProps & {
    variant?: "chat" | "telegram";
    title?: string;
    messages: { text: string; from?: string; side?: "left" | "right"; time?: string }[];
    image?: string;
  }
> = ({ variant = "chat", title, messages, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const per = (duration * 0.75) / Math.max(1, messages.length);
  const mono = font("SpecialElite");
  return (
    <AbsoluteFill style={{ background: variant === "telegram" ? "#2a2520" : "#0b0b10" }}>
      {image && <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "blur(16px) brightness(0.4)" }} />}
      <div style={{ position: "absolute", left: W * 0.5 - Math.min(W * 0.42, 760 * u), width: Math.min(W * 0.84, 1520 * u), top: H * 0.06, display: "flex", flexDirection: "column", gap: 22 * u }}>
        {title && <div style={{ fontFamily: th.heading, fontSize: 54 * u, color: "#fff", textTransform: "uppercase" }}>{title}</div>}
        {messages.map((m, i) => {
          const s = pop(frame, fps, i * per, 13);
          if (frame < i * per) return null;
          if (variant === "telegram") {
            return (
              <div key={i} style={{ alignSelf: "center", width: "86%", background: "#f2e8c9", padding: `${18 * u}px ${28 * u}px`, fontFamily: mono, fontSize: 34 * u, color: "#2b2118", textTransform: "uppercase", boxShadow: "0 12px 30px #0009", transform: `translateY(${interpolate(s, [0, 1], [40, 0])}px) rotate(${(random(`t${i}`) - 0.5) * 2}deg)`, opacity: s }}>
                {m.from && <div style={{ fontSize: 22 * u, opacity: 0.7 }}>{m.from}{m.time ? ` · ${m.time}` : ""}</div>}
                {m.text.replace(/\.\s*/g, " STOP ")}
              </div>
            );
          }
          const right = (m.side ?? (i % 2 ? "right" : "left")) === "right";
          return (
            <div key={i} style={{ alignSelf: right ? "flex-end" : "flex-start", maxWidth: "70%", transform: `scale(${s})`, transformOrigin: right ? "right bottom" : "left bottom" }}>
              {m.from && <div style={{ fontFamily: th.body, fontSize: 22 * u, color: "#9ca3af", margin: `0 ${12 * u}px ${6 * u}px`, textAlign: right ? "right" : "left" }}>{m.from}</div>}
              <div style={{ background: right ? "#0a84ff" : "#2c2c2e", color: "#fff", fontFamily: th.body, fontSize: 36 * u, lineHeight: 1.3, padding: `${16 * u}px ${24 * u}px`, borderRadius: 30 * u, boxShadow: right ? `0 0 40px #0a84ff55` : undefined }}>
                {m.text}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const BeforeAfter: React.FC<BaseProps & { before: string; after: string; beforeLabel?: string; afterLabel?: string }> = ({
  before,
  after,
  beforeLabel = "Before",
  afterLabel = "After",
  theme,
}) => {
  const th = useTheme(theme);
  const { W, u } = useSize();
  const { frame, duration } = useProgress();
  const p = interpolate(frame, [0, duration * 0.25, duration * 0.55, duration * 0.8], [0.92, 0.08, 0.6, 0.5], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const x = W * p;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Img src={src(after)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }} />
      <Img src={src(before)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", clipPath: `inset(0 ${100 - p * 100}% 0 0)` }} />
      <div style={{ position: "absolute", left: x - 3 * u, top: 0, bottom: 0, width: 6 * u, background: "#fff", boxShadow: "0 0 20px #0009" }} />
      <div style={{ position: "absolute", left: x - 36 * u, top: "45%", width: 72 * u, height: 72 * u, borderRadius: 36 * u, background: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 34 * u, color: "#111", boxShadow: "0 6px 20px #0008" }}>⇆</div>
      {[[beforeLabel, 40 * u, "left"], [afterLabel, 40 * u, "right"]].map(([label, off, side]) => (
        <div key={String(side)} style={{ position: "absolute", top: 40 * u, [side as string]: off, background: "rgba(0,0,0,0.7)", color: "#fff", fontFamily: th.heading, fontSize: 40 * u, padding: `${8 * u}px ${20 * u}px`, borderRadius: 8 * u, textTransform: "uppercase" }}>
          {label}
        </div>
      ))}
    </AbsoluteFill>
  );
};

export const FlipClock: React.FC<BaseProps & { values?: string[]; label?: string; position?: "top" | "center" }> = ({
  values = ["3", "2", "1"],
  label,
  position = "top",
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const per = duration / values.length;
  const idx = Math.min(values.length - 1, Math.floor(frame / per));
  const local = frame - idx * per;
  const flip = Math.min(1, local / 8);
  const prev = values[Math.max(0, idx - 1)];
  const cur = values[idx];
  const cw = 260 * u, ch = 340 * u;
  const half = (txt: string, top: boolean, style: React.CSSProperties = {}) => (
    <div style={{ position: "absolute", left: 0, width: cw, height: ch / 2, top: top ? 0 : ch / 2, overflow: "hidden", background: "#1d1d1f", borderRadius: top ? `${18 * u}px ${18 * u}px 0 0` : `0 0 ${18 * u}px ${18 * u}px`, ...style }}>
      <div style={{ position: "absolute", top: top ? 0 : -ch / 2, width: cw, height: ch, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: th.heading, fontSize: ch * 0.72, color: "#f5f5f5" }}>{txt}</div>
    </div>
  );
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: W / 2 - cw / 2, top: position === "top" ? H * 0.06 : H / 2 - ch / 2, width: cw, height: ch, perspective: 800 * u, filter: "drop-shadow(0 20px 30px #000a)" }}>
        {half(cur, true)}
        {half(idx > 0 && flip < 1 ? prev : cur, false)}
        {idx > 0 && flip < 0.5 && half(prev, true, { transformOrigin: "bottom", transform: `rotateX(${-flip * 180}deg)` })}
        {idx > 0 && flip >= 0.5 && flip < 1 && half(cur, false, { transformOrigin: "top", transform: `rotateX(${(1 - flip) * 180}deg)` })}
        <div style={{ position: "absolute", top: ch / 2 - 2 * u, left: 0, width: cw, height: 4 * u, background: "#000" }} />
      </div>
      {label && (
        <div style={{ position: "absolute", left: 0, right: 0, top: (position === "top" ? H * 0.06 : H / 2 - ch / 2) + ch + 18 * u, textAlign: "center", fontFamily: th.heading, fontSize: 40 * u, color: "#fff", textTransform: "uppercase", textShadow: "0 4px 12px #000" }}>
          {label}
        </div>
      )}
    </AbsoluteFill>
  );
};

export const TapeLabel: React.FC<BaseProps & { text: string; x?: number; y?: number; rotate?: number; color?: string }> = ({
  text,
  x = 0.5,
  y = 0.62,
  rotate = -4,
  color = "#ffd60a",
}) => {
  const { W, H, u } = useSize();
  const { frame, fps } = useProgress();
  const s = pop(frame, fps, 0, 10);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: W * x,
          top: H * y,
          transform: `translate(-50%,-50%) rotate(${rotate}deg) scale(${interpolate(s, [0, 1], [1.6, 1])})`,
          opacity: interpolate(s, [0, 0.3], [0, 1], { extrapolateRight: "clamp" }),
          background: `repeating-linear-gradient(90deg, ${color} 0 ${22 * u}px, ${color}e6 ${22 * u}px ${24 * u}px)`,
          padding: `${18 * u}px ${46 * u}px`,
          fontFamily: font("PermanentMarker"),
          fontSize: 56 * u,
          color: "#111",
          boxShadow: "0 10px 24px #0008",
          clipPath: "polygon(1% 4%, 99% 0, 100% 96%, 0 100%, 2% 50%)",
          whiteSpace: "nowrap",
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};

export const SelectResize: React.FC<BaseProps & { value: string; label?: string; image?: string }> = ({ value, label, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const box = ease(frame, duration * 0.12, duration * 0.3);
  const drag = ease(frame, duration * 0.42, duration * 0.75);
  const scale = 1 + drag * 0.9;
  const base = 180 * u;
  const tw = value.length * base * 0.55 * scale, thh = base * 1.1 * scale;
  const cx = W / 2, cy = H * 0.45;
  const handle = [cx + tw / 2, cy + thh / 2];
  const cursor = drag > 0 ? handle : [interpolate(box, [0, 1], [W * 0.85, handle[0]]), interpolate(box, [0, 1], [H * 0.85, handle[1]])];
  return (
    <AbsoluteFill style={{ background: image ? undefined : th.bg }}>
      {image && <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "brightness(0.35) blur(6px)" }} />}
      <div style={{ position: "absolute", left: cx - tw / 2, top: cy - thh / 2, width: tw, height: thh, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: th.heading, fontSize: base * scale, color: th.fg, lineHeight: 1 }}>
        {value}
      </div>
      {box > 0 && (
        <div style={{ position: "absolute", left: cx - tw / 2 - 10 * u, top: cy - thh / 2 - 10 * u, width: (tw + 20 * u) * box, height: thh + 20 * u, border: `${4 * u}px solid #0a84ff`, background: "#0a84ff14" }}>
          {[[0, 0], [1, 0], [0, 1], [1, 1]].map(([a, b], i) => (
            <div key={i} style={{ position: "absolute", left: `calc(${a * 100}% - ${9 * u}px)`, top: `calc(${b * 100}% - ${9 * u}px)`, width: 18 * u, height: 18 * u, background: "#fff", border: `${3 * u}px solid #0a84ff` }} />
          ))}
        </div>
      )}
      <svg style={{ position: "absolute", left: cursor[0], top: cursor[1], overflow: "visible" }} width={1} height={1}>
        <path d={`M0,0 L0,${46 * u} L${12 * u},${34 * u} L${22 * u},${56 * u} L${30 * u},${52 * u} L${20 * u},${30 * u} L${36 * u},${30 * u} Z`} fill="#fff" stroke="#000" strokeWidth={3 * u} />
      </svg>
      {label && <div style={{ position: "absolute", left: 0, right: 0, top: cy + thh / 2 + 40 * u, textAlign: "center", fontFamily: th.body, fontWeight: 600, fontSize: 40 * u, color: th.muted }}>{label}</div>}
    </AbsoluteFill>
  );
};

export const DotReveal: React.FC<BaseProps & { image: string }> = ({ image }) => {
  const { u } = useSize();
  const { frame, duration } = useProgress();
  const grow = ease(frame, 0, duration * 0.55);
  const snap = ease(frame, duration * 0.55, duration * 0.7);
  const cell = 28 * u;
  const r = cell * 0.08 + grow * cell * 0.62;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Img
        src={src(image)!}
        style={{
          position: "absolute",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          WebkitMaskImage: `radial-gradient(circle, #000 ${r}px, transparent ${r + 1}px)`,
          WebkitMaskSize: `${cell}px ${cell}px`,
          filter: `brightness(${1.3 - grow * 0.3}) saturate(1.4)`,
          opacity: 1 - snap,
        }}
      />
      <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", opacity: snap, filter: `blur(${(1 - snap) * 12}px)` }} />
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 50%, transparent 40%, #000a 100%)`, opacity: 1 - snap }} />
    </AbsoluteFill>
  );
};

export const Tunnel: React.FC<BaseProps & { image: string; next?: string; layers?: number }> = ({ image, next, layers = 7 }) => {
  const { frame, duration } = useProgress();
  const t = ease(frame, 0, duration * 0.85);
  const zoom = Math.pow(1 / 0.62, t * (layers - 2));
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {Array.from({ length: layers }).map((_, k) => {
        const sc = Math.pow(0.62, k) * zoom;
        if (sc > 6) return null;
        const last = k === layers - 1 && next;
        return (
          <AbsoluteFill key={k} style={{ transform: `scale(${sc}) rotate(${k * 4 - t * 12}deg)`, boxShadow: "0 0 120px 20px #000", outline: "10px solid #111" }}>
            <Img src={src(last ? next : image)!} style={{ width: "100%", height: "100%", objectFit: "cover", filter: `brightness(${1 - k * 0.08})` }} />
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};

export const Stamp: React.FC<BaseProps & { text: string; color?: string; x?: number; y?: number; rotate?: number; at?: number }> = ({
  text,
  color,
  x = 0.5,
  y = 0.42,
  rotate = -12,
  at = 0.15,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const d = at * duration;
  const s = pop(frame, fps, d, 8);
  if (frame < d) return <AbsoluteFill />;
  const c = color ?? th.danger;
  const shake = Math.max(0, 1 - (frame - d) / 8) * 10 * u;
  return (
    <AbsoluteFill style={{ transform: `translate(${Math.sin(frame * 3) * shake}px, ${Math.cos(frame * 2) * shake}px)` }}>
      <div
        style={{
          position: "absolute",
          left: W * x,
          top: H * y,
          transform: `translate(-50%,-50%) rotate(${rotate}deg) scale(${interpolate(s, [0, 1], [3, 1])})`,
          opacity: interpolate(s, [0, 0.25], [0, 0.92], { extrapolateRight: "clamp" }),
          border: `${12 * u}px solid ${c}`,
          borderRadius: 18 * u,
          padding: `${10 * u}px ${44 * u}px`,
          color: c,
          fontFamily: th.heading,
          fontSize: 150 * u,
          letterSpacing: 10 * u,
          textTransform: "uppercase",
          whiteSpace: "nowrap",
          WebkitMaskImage: "radial-gradient(circle at 30% 40%, #000 60%, #0009 100%)",
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};

export const MagazineCover: React.FC<
  BaseProps & { masthead: string; image: string; foreground?: string; headline: string; coverlines?: string[]; issue?: string; accent?: string }
> = ({ masthead, image, foreground, headline, coverlines = [], issue, accent = "#e11d48", theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const enter = pop(frame, fps, 0, 18);
  const push = interpolate(frame, [0, duration], [1, 1.06]);
  const cw = Math.min(W * 0.9, H * 0.76), chh = cw / 0.76;
  const serif = font("PlayfairDisplay");
  return (
    <AbsoluteFill style={{ background: "#141414", alignItems: "center", justifyContent: "center" }}>
      <div style={{ position: "relative", width: cw, height: Math.min(chh, H * 0.96), overflow: "hidden", boxShadow: "0 40px 100px #000", transform: `scale(${interpolate(enter, [0, 1], [0.8, 1]) * push}) rotate(${interpolate(enter, [0, 1], [-6, 0])}deg)` }}>
        <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }} />
        <div style={{ position: "absolute", top: 10 * u, width: "100%", textAlign: "center", fontFamily: serif, fontWeight: 900, fontSize: cw / Math.max(4, masthead.length) * 1.5, color: accent, lineHeight: 1, letterSpacing: -2 * u }}>
          {masthead}
        </div>
        {foreground && <Img src={src(foreground)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }} />}
        {issue && <div style={{ position: "absolute", top: 18 * u, right: 22 * u, fontFamily: th.body, fontSize: 18 * u, color: "#fff", fontWeight: 600 }}>{issue}</div>}
        <div style={{ position: "absolute", left: 28 * u, bottom: 40 * u, right: 28 * u }}>
          {coverlines.map((c, i) => (
            <div key={i} style={{ fontFamily: th.body, fontWeight: 800, fontSize: 26 * u, color: "#fff", textShadow: "0 2px 8px #000", opacity: ease(frame, 20 + i * 8, 30 + i * 8) }}>
              {c}
            </div>
          ))}
          <div style={{ fontFamily: serif, fontWeight: 900, fontSize: 64 * u, color: "#fff", lineHeight: 1.02, textShadow: "0 4px 16px #000", marginTop: 12 * u, opacity: ease(frame, 30, 45) }}>
            {headline}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const HeadlineMontage: React.FC<BaseProps & { pages: { paper: string; date?: string; headline: string }[]; word?: string }> = ({
  pages,
  word,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const per = Math.max(6, Math.floor(duration / pages.length));
  const i = Math.min(pages.length - 1, Math.floor(frame / per));
  const pg = pages[i];
  const serif = font("PlayfairDisplay");
  const hl = (text: string) => {
    if (!word) return text;
    const parts = text.split(new RegExp(`(${word})`, "i"));
    return parts.map((p, k) => (p.toLowerCase() === word.toLowerCase() ? <span key={k} style={{ background: th.accent, color: "#111", padding: `0 ${10 * u}px` }}>{p}</span> : <span key={k}>{p}</span>));
  };
  return (
    <AbsoluteFill style={{ background: "#e9e0c9", filter: "sepia(0.2) contrast(1.05)" }}>
      <div style={{ position: "absolute", inset: 0, padding: `${H * 0.05}px ${W * 0.06}px`, color: "#1d1a16", transform: `rotate(${(random(`r${i}`) - 0.5) * 3}deg) scale(1.04)` }}>
        <div style={{ display: "flex", justifyContent: "space-between", fontFamily: serif, fontSize: 26 * u, borderBottom: `${3 * u}px solid #1d1a16` }}>
          <span>{pg.date}</span>
          <span>No. {100 + i * 37}</span>
        </div>
        <div style={{ fontFamily: serif, fontWeight: 900, fontSize: 96 * u, textAlign: "center", margin: `${14 * u}px 0`, borderBottom: `${6 * u}px double #1d1a16` }}>{pg.paper}</div>
        <div style={{ fontFamily: serif, fontWeight: 900, fontSize: 120 * u, lineHeight: 1.02, textTransform: "uppercase", textAlign: "center", marginTop: H * 0.06 }}>{hl(pg.headline)}</div>
        {Array.from({ length: 10 }).map((_, k) => (
          <div key={k} style={{ height: 10 * u, margin: `${14 * u}px 0`, background: "#5b544a", opacity: 0.45, width: `${60 + random(`${i}-${k}`) * 40}%` }} />
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const Checklist: React.FC<BaseProps & { title?: string; items: string[]; image?: string }> = ({ title, items, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const per = (duration * 0.8) / Math.max(1, items.length);
  return (
    <AbsoluteFill style={{ background: image ? undefined : th.bg }}>
      {image && <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "blur(14px) brightness(0.4)" }} />}
      <div style={{ position: "absolute", left: W * 0.5 - Math.min(W * 0.4, 620 * u), width: Math.min(W * 0.8, 1240 * u), top: H * 0.1, background: "rgba(20,20,24,0.82)", borderRadius: 28 * u, padding: `${36 * u}px ${44 * u}px`, boxShadow: "0 30px 80px #000a", border: `${2 * u}px solid #ffffff22` }}>
        {title && <div style={{ fontFamily: th.heading, fontSize: 52 * u, color: "#fff", marginBottom: 20 * u, textTransform: "uppercase" }}>{title}</div>}
        {items.map((it, i) => {
          const a = ease(frame, i * per, i * per + 8);
          const tick = ease(frame, i * per + per * 0.5, i * per + per * 0.5 + 8);
          return (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 22 * u, padding: `${14 * u}px 0`, opacity: a, transform: `translateX(${(1 - a) * -30}px)` }}>
              <div style={{ width: 48 * u, height: 48 * u, borderRadius: 24 * u, border: `${4 * u}px solid ${tick > 0.5 ? "#22c55e" : "#6b7280"}`, background: tick > 0.5 ? "#22c55e" : "transparent", display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${1 + Math.sin(tick * Math.PI) * 0.25})` }}>
                <svg width={28 * u} height={28 * u} viewBox="0 0 24 24">
                  <path d="M4,13 L10,18 L20,6" fill="none" stroke="#fff" strokeWidth={3.5} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - tick} />
                </svg>
              </div>
              <div style={{ fontFamily: th.body, fontWeight: 600, fontSize: 38 * u, color: tick > 0.5 ? "#9ca3af" : "#fff", textDecoration: tick > 0.9 ? "line-through" : undefined }}>{it}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const GlassStat: React.FC<
  BaseProps & { value: number; prefix?: string; suffix?: string; decimals?: number; label: string; points?: number[]; image?: string }
> = ({ value, prefix = "", suffix = "", decimals = 0, label, points = [2, 3, 2.5, 4, 5, 4.6, 7, 8.5], image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const s = pop(frame, fps, 0, 16);
  const p = ease(frame, 8, duration * 0.65);
  const cw = Math.min(W * 0.82, 980 * u), chh = cw * 0.62;
  const max = Math.max(...points), min = Math.min(...points);
  const pts = points.map((v, i) => [(i / (points.length - 1)) * (cw - 80 * u), chh * 0.55 - ((v - min) / (max - min || 1)) * chh * 0.4] as [number, number]);
  const len = pts.slice(1).reduce((a, c, i) => a + Math.hypot(c[0] - pts[i][0], c[1] - pts[i][1]), 0);
  return (
    <AbsoluteFill style={{ background: image ? undefined : `radial-gradient(circle at 30% 20%, #3b82f6, #111827 60%)` }}>
      {image && <Img src={src(image)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }} />}
      <div
        style={{
          position: "absolute",
          left: W / 2 - cw / 2,
          top: H * 0.42 - chh / 2,
          width: cw,
          height: chh,
          borderRadius: 40 * u,
          background: "rgba(255,255,255,0.12)",
          border: `${2 * u}px solid rgba(255,255,255,0.35)`,
          backdropFilter: "blur(24px) saturate(1.6)",
          boxShadow: "0 30px 80px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.5)",
          padding: 40 * u,
          boxSizing: "border-box",
          transform: `scale(${interpolate(s, [0, 1], [0.85, 1])})`,
          opacity: s,
        }}
      >
        <div style={{ fontFamily: th.body, fontSize: 34 * u, color: "#ffffffcc", fontWeight: 600 }}>{label}</div>
        <div style={{ fontFamily: th.body, fontWeight: 800, fontSize: 120 * u, color: "#fff", lineHeight: 1.1, fontVariantNumeric: "tabular-nums" }}>
          {prefix}
          {(value * p).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}
          {suffix}
        </div>
        <svg width={cw - 80 * u} height={chh * 0.6} style={{ overflow: "visible" }}>
          <polyline points={pts.map((q) => q.join(",")).join(" ")} fill="none" stroke="#fff" strokeWidth={6 * u} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - p)} style={{ filter: "drop-shadow(0 0 10px #ffffffaa)" }} />
        </svg>
      </div>
    </AbsoluteFill>
  );
};
