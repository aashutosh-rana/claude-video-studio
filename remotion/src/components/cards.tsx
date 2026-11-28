import React from "react";
import { AbsoluteFill, Img, interpolate, random, useVideoConfig } from "remotion";
import { Background, BaseProps, ease, font, pop, src, useProgress, useTheme } from "../theme";

const useSize = () => {
  const { width, height } = useVideoConfig();
  return { W: width, H: height, u: Math.min(width, height) / 1080 };
};

export const FilmFinish: React.FC<BaseProps & { grain?: number; vignette?: boolean; leakAt?: number; leakLength?: number }> = ({
  grain = 0.12,
  vignette = true,
  leakAt,
  leakLength = 0.3,
}) => {
  const { frame, duration } = useProgress();
  const leak = leakAt === undefined ? 0 : interpolate(frame, [duration * (leakAt - leakLength / 2), duration * (leakAt + leakLength / 2)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {grain > 0 && (
        <AbsoluteFill style={{ opacity: grain, mixBlendMode: "overlay" }}>
          <svg width="100%" height="100%">
            <filter id={`grain${frame % 12}`}>
              <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={frame % 24} stitchTiles="stitch" />
              <feColorMatrix type="saturate" values="0" />
            </filter>
            <rect width="100%" height="100%" filter={`url(#grain${frame % 12})`} />
          </svg>
        </AbsoluteFill>
      )}
      {vignette && <AbsoluteFill style={{ background: "radial-gradient(ellipse 75% 65% at 50% 45%, transparent 55%, rgba(0,0,0,0.6) 100%)" }} />}
      {leak > 0 && leak < 1 && (
        <AbsoluteFill
          style={{
            mixBlendMode: "screen",
            opacity: Math.sin(leak * Math.PI) * 0.6,
            background: `radial-gradient(ellipse 60% 45% at ${-20 + leak * 140}% ${30 + leak * 20}%, rgba(255,150,80,0.9), rgba(200,30,60,0.4) 45%, transparent 70%)`,
          }}
        />
      )}
    </AbsoluteFill>
  );
};

export const TrailerTitle: React.FC<BaseProps & { text: string; at?: number; y?: number; size?: number; color?: string }> = ({
  text,
  at = 0,
  y = 0.38,
  size,
  color,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps } = useProgress();
  const start = at * fps;
  const t = interpolate(frame - start, [0, 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const e = 1 - Math.pow(1 - t, 3);
  const fs = size ? size * u : Math.min((W * 1.5) / Math.max(4, text.length), 200 * u);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          top: H * y - fs / 2,
          left: 0,
          right: 0,
          textAlign: "center",
          fontFamily: th.heading,
          fontSize: fs,
          lineHeight: 0.95,
          color: color ?? th.fg,
          textTransform: "uppercase",
          letterSpacing: interpolate(e, [0, 1], [40 * u, 4 * u]),
          opacity: e,
          filter: e < 0.99 ? `blur(${(1 - e) * 18}px)` : undefined,
          transform: `scale(${1.25 - e * 0.25})`,
          textShadow: "0 0 40px rgba(255,200,150,0.35), 0 10px 30px rgba(0,0,0,0.6)",
        }}
      >
        {text}
      </div>
    </AbsoluteFill>
  );
};

const Highlighted: React.FC<{ text: string; progress: number; color: string }> = ({ text, progress, color }) => {
  const words = text.split(" ");
  const pos = progress * words.length;
  return (
    <>
      {words.map((w, i) => {
        const p = Math.max(0, Math.min(1, pos - i));
        return (
          <span key={i} style={{ backgroundImage: `linear-gradient(${color}, ${color})`, backgroundRepeat: "no-repeat", backgroundSize: `${p * 100}% 75%`, backgroundPosition: "0 70%", padding: "0 0.1em", margin: "0 -0.1em" }}>
            {w}
            {i < words.length - 1 ? " " : ""}
          </span>
        );
      })}
    </>
  );
};

export const HighlightText: React.FC<BaseProps & { text: string; highlight?: string; source?: string; image?: string; color?: string }> = ({
  text,
  highlight,
  source,
  image,
  color = "rgba(255,226,64,0.85)",
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const target = highlight ?? text;
  const idx = text.indexOf(target);
  const before = idx >= 0 ? text.slice(0, idx) : "";
  const after = idx >= 0 ? text.slice(idx + target.length) : "";
  const p = ease(frame, duration * 0.25, duration * 0.7);
  const s = ease(frame, 0, 14);
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.75} blur={image ? 10 : 0} />
      <div style={{ position: "absolute", left: W * 0.1, right: W * 0.1, top: H * 0.18, background: "#fbf8ef", padding: `${50 * u}px ${60 * u}px`, boxShadow: "0 30px 80px #000a", transform: `translateY(${(1 - s) * 60}px) rotate(-1deg)`, opacity: s }}>
        <div style={{ fontFamily: font("Lora"), fontSize: 50 * u, lineHeight: 1.45, color: "#1d1a16" }}>
          {before}
          <Highlighted text={target} progress={p} color={color} />
          {after}
        </div>
        {source && <div style={{ fontFamily: th.body, fontSize: 26 * u, color: "#6b6255", marginTop: 24 * u }}>{source}</div>}
      </div>
    </AbsoluteFill>
  );
};

export const KeyPhrase: React.FC<BaseProps & { text: string; image?: string }> = ({ text, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const parts = text.split(/(\[[^\]]+\])/);
  const sel = ease(frame, duration * 0.35, duration * 0.5);
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.78} />
      <div style={{ position: "absolute", left: W * 0.08, right: W * 0.08, top: H * 0.3, textAlign: "center", fontFamily: th.heading, fontSize: 96 * u, lineHeight: 1.25, color: th.fg, textTransform: "uppercase", opacity: ease(frame, 0, 10) }}>
        {parts.map((p, i) =>
          p.startsWith("[") ? (
            <span key={i} style={{ position: "relative", display: "inline-block", color: sel > 0.5 ? th.accent : th.fg }}>
              {p.slice(1, -1)}
              <span style={{ position: "absolute", inset: `${-8 * u}px ${-14 * u}px`, border: `${4 * u}px solid #0a84ff`, background: "#0a84ff1f", clipPath: `inset(0 ${100 - sel * 100}% 0 0)` }} />
              {sel > 0.98 &&
                [[0, 0], [1, 0], [0, 1], [1, 1]].map(([a, b], k) => (
                  <span key={k} style={{ position: "absolute", left: `calc(${a * 100}% + ${(a ? 14 : -14) * u - 8 * u}px)`, top: `calc(${b * 100}% + ${(b ? 8 : -8) * u - 8 * u}px)`, width: 16 * u, height: 16 * u, background: "#fff", border: `${3 * u}px solid #0a84ff` }} />
                ))}
            </span>
          ) : (
            <span key={i}>{p}</span>
          ),
        )}
      </div>
    </AbsoluteFill>
  );
};

export const PaperNote: React.FC<
  BaseProps & { title?: string; lines: string[]; circle?: number; tick?: number[]; sticky?: string; label?: string }
> = ({ title, lines, circle, tick = [], sticky, label }) => {
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const drop = pop(frame, fps, 0, 11);
  const hand = font("PermanentMarker");
  const pw = Math.min(W * 0.78, 1300 * u);
  const lineH = 70 * u;
  const RED = "#d2232a";
  const penAt = duration * 0.45;
  const pen = ease(frame, penAt, penAt + 14);
  return (
    <AbsoluteFill style={{ background: "#1f5f4a" }}>
      <AbsoluteFill style={{ backgroundImage: "linear-gradient(#ffffff22 1px, transparent 1px), linear-gradient(90deg, #ffffff22 1px, transparent 1px)", backgroundSize: `${38 * u}px ${38 * u}px` }} />
      <div style={{ position: "absolute", left: W / 2 - pw / 2, top: H * 0.1, width: pw, background: "#fbfaf6", padding: `${44 * u}px ${54 * u}px`, boxShadow: "0 24px 60px #0008", transform: `translateY(${interpolate(drop, [0, 1], [-H * 0.6, 0])}px) rotate(${interpolate(drop, [0, 1], [-8, -1.5])}deg)` }}>
        <div style={{ position: "absolute", top: -18 * u, left: pw / 2 - 90 * u, width: 180 * u, height: 40 * u, background: "#f2e6b8cc", transform: "rotate(-3deg)" }} />
        {title && <div style={{ fontFamily: font("Lora"), fontWeight: 700, fontSize: 52 * u, color: "#1d1a16", marginBottom: 16 * u }}>{title}</div>}
        {lines.map((l, i) => (
          <div key={i} style={{ position: "relative", fontFamily: font("Lora"), fontSize: 40 * u, lineHeight: `${lineH}px`, color: "#2b2620", borderBottom: `${2 * u}px solid #cfe3f3` }}>
            {l}
            {circle === i && (
              <svg style={{ position: "absolute", left: -20 * u, top: -6 * u, overflow: "visible" }} width={pw * 0.8} height={lineH + 12 * u}>
                <polyline
                  points={Array.from({ length: 34 }).map((_, k) => {
                    const a = (k / 30) * Math.PI * 2 - 2.2;
                    const wob = 1 + (random(`c${k}`) - 0.5) * 0.08;
                    return `${pw * 0.4 + Math.cos(a) * pw * 0.42 * wob},${(lineH + 12 * u) / 2 + Math.sin(a) * (lineH * 0.6) * wob}`;
                  }).join(" ")}
                  fill="none"
                  stroke={RED}
                  strokeWidth={7 * u}
                  strokeLinecap="round"
                  pathLength={1}
                  strokeDasharray={1}
                  strokeDashoffset={1 - pen}
                />
              </svg>
            )}
            {tick.includes(i) && (
              <svg style={{ position: "absolute", right: -10 * u, top: 6 * u, overflow: "visible" }} width={60 * u} height={50 * u}>
                <path d={`M0,${25 * u} L${20 * u},${48 * u} L${60 * u},0`} fill="none" stroke={RED} strokeWidth={8 * u} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - ease(frame, penAt + 10 + i * 6, penAt + 20 + i * 6)} />
              </svg>
            )}
          </div>
        ))}
      </div>
      {sticky && (
        <div style={{ position: "absolute", right: W * 0.06, bottom: H * 0.22, width: 360 * u, minHeight: 300 * u, background: "#ffe27a", padding: 28 * u, boxShadow: "0 18px 40px #0007", transform: `rotate(5deg) scale(${pop(frame, fps, duration * 0.6, 12)})`, fontFamily: hand, fontSize: 44 * u, color: "#1d1a16", boxSizing: "border-box" }}>
          {sticky}
        </div>
      )}
      {label && (
        <div style={{ position: "absolute", left: W * 0.08, bottom: H * 0.24, background: "#111", color: "#fff", fontFamily: font("Montserrat"), fontWeight: 800, fontSize: 36 * u, padding: `${12 * u}px ${24 * u}px`, transform: `rotate(-4deg) scale(${pop(frame, fps, duration * 0.7, 10)})`, textTransform: "uppercase" }}>
          {label}
        </div>
      )}
    </AbsoluteFill>
  );
};

export const Quiz: React.FC<BaseProps & { question: string; options: string[]; answer: number; image?: string }> = ({ question, options, answer, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const reveal = frame > duration * 0.65;
  const per = (duration * 0.4) / Math.max(1, options.length);
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.8} />
      <div style={{ position: "absolute", left: W * 0.08, right: W * 0.08, top: H * 0.08 }}>
        <div style={{ fontFamily: th.body, fontWeight: 800, fontSize: 58 * u, color: th.fg, lineHeight: 1.2, marginBottom: 34 * u, opacity: ease(frame, 0, 10) }}>{question}</div>
        {options.map((o, i) => {
          const s = pop(frame, fps, 10 + i * per, 13);
          const right = reveal && i === answer;
          const wrong = reveal && i !== answer;
          return (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 22 * u, marginBottom: 20 * u, padding: `${20 * u}px ${28 * u}px`, borderRadius: 18 * u, border: `${4 * u}px solid ${right ? "#22c55e" : "#ffffff33"}`, background: right ? "#22c55e33" : "#ffffff10", opacity: wrong ? 0.45 : s, transform: `scale(${right ? 1 + 0.04 * Math.sin(Math.min(1, (frame - duration * 0.65) / 8) * Math.PI) : s})` }}>
              <div style={{ width: 56 * u, height: 56 * u, borderRadius: 28 * u, background: right ? "#22c55e" : "#ffffff22", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: th.heading, fontSize: 32 * u, color: "#fff" }}>
                {right ? "✓" : String.fromCharCode(65 + i)}
              </div>
              <div style={{ fontFamily: th.body, fontWeight: 600, fontSize: 42 * u, color: "#fff" }}>{o}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Versus: React.FC<BaseProps & { left: string; right: string; symbol?: "≠" | "vs" | "→" | "="; leftImage?: string; rightImage?: string }> = ({
  left,
  right,
  symbol = "vs",
  leftImage,
  rightImage,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps } = useProgress();
  const vertical = H > W;
  const a = pop(frame, fps, 0, 14), b = pop(frame, fps, 8, 14), c = pop(frame, fps, 16, 9);
  const card = (txt: string, img: string | undefined, s: number, from: number) => (
    <div style={{ flex: 1, borderRadius: 28 * u, overflow: "hidden", position: "relative", background: "#ffffff12", border: `${3 * u}px solid #ffffff30`, transform: vertical ? `translateY(${(1 - s) * from}px)` : `translateX(${(1 - s) * from}px)`, display: "flex", alignItems: "flex-end" }}>
      {img && <Img src={src(img)!} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }} />}
      <div style={{ position: "relative", width: "100%", padding: 30 * u, background: img ? "linear-gradient(transparent, #000c)" : undefined, fontFamily: th.heading, fontSize: 64 * u, color: "#fff", textTransform: "uppercase", textAlign: "center" }}>{txt}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{ background: th.bg, padding: `${H * 0.06}px ${W * 0.05}px ${H * 0.2}px` }}>
      <div style={{ display: "flex", flexDirection: vertical ? "column" : "row", gap: 40 * u, flex: 1, position: "relative" }}>
        {card(left, leftImage, a, vertical ? -H : -W)}
        {card(right, rightImage, b, vertical ? H : W)}
        <div style={{ position: "absolute", left: "50%", top: "50%", transform: `translate(-50%,-50%) scale(${c})`, width: 150 * u, height: 150 * u, borderRadius: 75 * u, background: th.accent, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: th.heading, fontSize: 70 * u, color: "#111", boxShadow: `0 0 40px ${th.accent}` }}>
          {symbol}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const ScoreRing: React.FC<BaseProps & { value: number; max: number; label: string; suffix?: string }> = ({ value, max, label, suffix = "", theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const p = ease(frame, 6, duration * 0.6);
  const r = 260 * u, sw = 34 * u, len = 2 * Math.PI * r;
  const frac = (value / max) * p;
  const col = frac > 0.7 ? "#22c55e" : frac > 0.4 ? th.accent : th.danger;
  return (
    <AbsoluteFill style={{ background: th.bg, alignItems: "center", justifyContent: "center", paddingBottom: H * 0.12 }}>
      <svg width={(r + sw) * 2} height={(r + sw) * 2}>
        <circle cx={r + sw} cy={r + sw} r={r} fill="none" stroke="#ffffff1a" strokeWidth={sw} />
        <circle cx={r + sw} cy={r + sw} r={r} fill="none" stroke={col} strokeWidth={sw} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - frac)} transform={`rotate(-90 ${r + sw} ${r + sw})`} style={{ filter: `drop-shadow(0 0 16px ${col})` }} />
        <text x={r + sw} y={r + sw + 40 * u} textAnchor="middle" fill={th.fg} fontFamily={th.heading} fontSize={150 * u}>
          {Math.round(value * p)}{suffix}
        </text>
      </svg>
      <div style={{ fontFamily: th.heading, fontSize: 56 * u, color: th.muted, textTransform: "uppercase", marginTop: 20 * u, width: W * 0.8, textAlign: "center" }}>{label}</div>
    </AbsoluteFill>
  );
};

export const Leaderboard: React.FC<BaseProps & { title?: string; rows: { name: string; before: number; after?: number }[]; highlight?: string; unit?: string }> = ({
  title,
  rows,
  highlight,
  unit = "",
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const t = ease(frame, duration * 0.45, duration * 0.7);
  const val = (r: { before: number; after?: number }) => r.before + ((r.after ?? r.before) - r.before) * t;
  const order0 = [...rows].sort((a, b) => b.before - a.before).map((r) => r.name);
  const order1 = [...rows].sort((a, b) => (b.after ?? b.before) - (a.after ?? a.before)).map((r) => r.name);
  const rowH = Math.min(120 * u, (H * 0.66) / rows.length);
  return (
    <AbsoluteFill style={{ background: th.bg, padding: `${H * 0.06}px ${W * 0.07}px` }}>
      {title && <div style={{ fontFamily: th.heading, fontSize: 64 * u, color: th.fg, textTransform: "uppercase", marginBottom: 24 * u }}>{title}</div>}
      <div style={{ position: "relative", height: rowH * rows.length }}>
        {rows.map((r, i) => {
          const y0 = order0.indexOf(r.name) * rowH, y1 = order1.indexOf(r.name) * rowH;
          const hot = r.name === highlight;
          const s = pop(frame, fps, i * 4, 14);
          return (
            <div key={r.name} style={{ position: "absolute", left: 0, right: 0, top: y0 + (y1 - y0) * t, height: rowH - 14 * u, display: "flex", alignItems: "center", gap: 24 * u, padding: `0 ${28 * u}px`, borderRadius: 18 * u, background: hot ? `${th.accent}33` : "#ffffff10", border: `${3 * u}px solid ${hot ? th.accent : "transparent"}`, transform: `scale(${s})` }}>
              <div style={{ fontFamily: th.heading, fontSize: 52 * u, color: hot ? th.accent : th.muted, width: 70 * u }}>{Math.round(order0.indexOf(r.name) + (order1.indexOf(r.name) - order0.indexOf(r.name)) * t) + 1}</div>
              <div style={{ flex: 1, fontFamily: th.body, fontWeight: 700, fontSize: 44 * u, color: "#fff" }}>{r.name}</div>
              <div style={{ fontFamily: th.heading, fontSize: 52 * u, color: "#fff", fontVariantNumeric: "tabular-nums" }}>{Math.round(val(r)).toLocaleString("en-US")}{unit}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const StatRoll: React.FC<BaseProps & { value: string; label: string; sublabel?: string; image?: string }> = ({ value, label, sublabel, image, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, duration } = useProgress();
  const size = Math.min(260 * u, (W * 1.4) / Math.max(3, value.length));
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.8} />
      <div style={{ position: "absolute", left: 0, right: 0, top: H * 0.3, display: "flex", justifyContent: "center" }}>
        {value.split("").map((ch, i) => {
          const isDigit = /\d/.test(ch);
          const stop = duration * (0.25 + i * 0.07);
          const t = ease(frame, 0, stop);
          const target = isDigit ? Number(ch) : 0;
          const spins = 3 + i;
          const pos = isDigit ? (target + 10 * spins) * t : 0;
          return (
            <div key={i} style={{ height: size * 1.05, overflow: "hidden", fontFamily: th.heading, fontSize: size, lineHeight: 1.05, color: th.accent, textShadow: `0 0 30px ${th.accent}66` }}>
              {isDigit ? (
                <div style={{ transform: `translateY(${-(pos % 10) * size * 1.05}px)`, filter: t < 0.97 ? `blur(${(1 - t) * 6}px)` : undefined }}>
                  {Array.from({ length: 11 }).map((_, k) => (
                    <div key={k}>{k % 10}</div>
                  ))}
                </div>
              ) : (
                <div>{ch}</div>
              )}
            </div>
          );
        })}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: H * 0.3 + size * 1.15, textAlign: "center", fontFamily: th.heading, fontSize: 64 * u, color: th.fg, textTransform: "uppercase", opacity: ease(frame, duration * 0.5, duration * 0.6) }}>
        {label}
        {sublabel && <div style={{ fontFamily: th.body, fontSize: 36 * u, color: th.muted, textTransform: "none" }}>{sublabel}</div>}
      </div>
    </AbsoluteFill>
  );
};

export const BigEmoji: React.FC<BaseProps & { emoji: string; text?: string }> = ({ emoji, text, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps } = useProgress();
  const s = pop(frame, fps, 0, 9);
  return (
    <AbsoluteFill style={{ background: th.bg, alignItems: "center", justifyContent: "center", paddingBottom: H * 0.15 }}>
      <div style={{ fontSize: 300 * u, transform: `scale(${s}) rotate(${Math.sin(frame / 6) * 6}deg)` }}>{emoji}</div>
      {text && <div style={{ fontFamily: th.heading, fontSize: 72 * u, color: th.fg, textTransform: "uppercase", width: W * 0.85, textAlign: "center", opacity: s }}>{text}</div>}
    </AbsoluteFill>
  );
};

export const PhoneMock: React.FC<BaseProps & { screen?: string; caption?: string; title?: string; scroll?: boolean }> = ({
  screen,
  caption,
  title,
  scroll = false,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const s = pop(frame, fps, 0, 15);
  const ph = H > W ? Math.min(H * 0.66, W * 1.3) : Math.min(H * 0.78, W * 1.4), pw = ph * 0.49;
  const scrollY = scroll ? ease(frame, duration * 0.3, duration * 0.85) * 40 : 0;
  const vertical = H > W;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, ${th.accent}33, ${th.bg} 70%)` }}>
      <div style={{ position: "absolute", left: vertical ? W / 2 - pw / 2 : W * 0.56, top: vertical ? H * 0.17 : (H - ph) / 2, width: pw, height: ph, borderRadius: pw * 0.14, background: "#0c0c0e", padding: pw * 0.035, boxSizing: "border-box", boxShadow: "0 40px 100px #000c, inset 0 0 0 3px #3a3a3e", transform: `translateY(${(1 - s) * H * 0.4}px) rotate(${(1 - s) * 8}deg)` }}>
        <div style={{ width: "100%", height: "100%", borderRadius: pw * 0.11, overflow: "hidden", background: "#fff", position: "relative" }}>
          {screen && <Img src={src(screen)!} style={{ width: "100%", minHeight: "100%", objectFit: "cover", objectPosition: "top", transform: `translateY(-${scrollY}%)` }} />}
          <div style={{ position: "absolute", top: pw * 0.03, left: "50%", transform: "translateX(-50%)", width: pw * 0.32, height: pw * 0.085, borderRadius: pw * 0.05, background: "#000" }} />
        </div>
      </div>
      {!vertical && (title || caption) && (
        <div style={{ position: "absolute", left: W * 0.07, width: W * 0.42, top: H * 0.3 }}>
          {title && <div style={{ fontFamily: th.heading, fontSize: 90 * u, color: th.fg, textTransform: "uppercase", lineHeight: 1, opacity: ease(frame, 6, 16) }}>{title}</div>}
          {caption && <div style={{ fontFamily: th.body, fontSize: 42 * u, color: th.muted, marginTop: 24 * u, opacity: ease(frame, 12, 22) }}>{caption}</div>}
        </div>
      )}
      {vertical && title && <div style={{ position: "absolute", left: W * 0.06, right: W * 0.06, top: H * 0.06, textAlign: "center", fontFamily: th.heading, fontSize: 80 * u, color: th.fg, textTransform: "uppercase" }}>{title}</div>}
    </AbsoluteFill>
  );
};

export const LogoReveal: React.FC<BaseProps & { logo: string; name?: string; tagline?: string }> = ({ logo, name, tagline, theme }) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps, duration } = useProgress();
  const s = pop(frame, fps, 4, 11);
  const ring = ease(frame, 0, 18);
  const text = ease(frame, 14, 26);
  const shine = interpolate(frame, [duration * 0.4, duration * 0.6], [-40, 140], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const size = Math.min(W, H) * 0.28;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 42%, ${th.accent}40, ${th.bg} 65%)`, alignItems: "center", justifyContent: "center", paddingBottom: H * 0.1 }}>
      <div style={{ position: "relative", width: size, height: size }}>
        <div style={{ position: "absolute", inset: -size * 0.12 * ring, borderRadius: "50%", border: `${4 * u}px solid ${th.accent}`, opacity: 1 - ring }} />
        <Img src={src(logo)!} style={{ width: size, height: size, objectFit: "contain", transform: `scale(${s})`, filter: "drop-shadow(0 20px 40px #0008)" }} />
        <div style={{ position: "absolute", inset: 0, background: `linear-gradient(110deg, transparent ${shine - 15}%, rgba(255,255,255,0.5) ${shine}%, transparent ${shine + 15}%)`, WebkitMaskImage: `url(${src(logo)})`, WebkitMaskSize: "contain", WebkitMaskRepeat: "no-repeat", WebkitMaskPosition: "center" }} />
      </div>
      {name && <div style={{ fontFamily: th.heading, fontSize: 96 * u, color: th.fg, marginTop: 30 * u, opacity: text, transform: `translateY(${(1 - text) * 30}px)`, letterSpacing: 2 * u }}>{name}</div>}
      {tagline && <div style={{ fontFamily: th.body, fontSize: 40 * u, color: th.muted, marginTop: 8 * u, opacity: ease(frame, 22, 34) }}>{tagline}</div>}
    </AbsoluteFill>
  );
};

export const BrandOutro: React.FC<BaseProps & { logo?: string; name: string; tagline?: string; cta?: string; url?: string; image?: string }> = ({
  logo,
  name,
  tagline,
  cta = "Try it free",
  url,
  image,
  theme,
}) => {
  const th = useTheme(theme);
  const { W, H, u } = useSize();
  const { frame, fps } = useProgress();
  const a = pop(frame, fps, 0, 14), b = pop(frame, fps, 10, 12), c = pop(frame, fps, 20, 10);
  const pulse = 1 + 0.04 * Math.sin(frame / 5);
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.82} blur={image ? 12 : 0} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", paddingBottom: H * 0.12, gap: 24 * u }}>
        {logo && <Img src={src(logo)!} style={{ width: Math.min(W, H) * 0.2, height: Math.min(W, H) * 0.2, objectFit: "contain", transform: `scale(${a})` }} />}
        <div style={{ fontFamily: th.heading, fontSize: 110 * u, color: th.fg, textAlign: "center", lineHeight: 1, opacity: a }}>{name}</div>
        {tagline && <div style={{ fontFamily: th.body, fontWeight: 600, fontSize: 44 * u, color: th.muted, textAlign: "center", maxWidth: W * 0.8, opacity: b }}>{tagline}</div>}
        <div style={{ marginTop: 20 * u, background: th.accent, color: "#111", fontFamily: th.body, fontWeight: 800, fontSize: 48 * u, padding: `${22 * u}px ${56 * u}px`, borderRadius: 999, transform: `scale(${c * pulse})`, boxShadow: `0 0 40px ${th.accent}88` }}>{cta}</div>
        {url && <div style={{ fontFamily: th.body, fontSize: 34 * u, color: th.fg, opacity: c, letterSpacing: 1 * u }}>{url}</div>}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
