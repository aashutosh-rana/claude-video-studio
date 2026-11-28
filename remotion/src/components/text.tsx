import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { Background, BaseProps, ease, pop, useProgress, useTheme } from "../theme";

export const KineticText: React.FC<
  BaseProps & { lines: string[]; emphasis?: string[]; image?: string; align?: "center" | "left" }
> = ({ lines, emphasis = [], image, align = "center", theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const step = Math.min(fps * 1.1, (duration * 0.7) / Math.max(1, lines.length));
  const marks = emphasis.map((e) => e.toLowerCase());
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.72} />
      <AbsoluteFill
        style={{
          justifyContent: "center",
          alignItems: align === "center" ? "center" : "flex-start",
          padding: "0 160px 200px",
          gap: 18,
        }}
      >
        {lines.map((line, li) => {
          const words = line.split(" ");
          return (
            <div key={li} style={{ display: "flex", flexWrap: "wrap", justifyContent: align, gap: "0 22px" }}>
              {words.map((w, wi) => {
                const d = li * step + wi * 3;
                const s = pop(frame, fps, d, 11);
                const hot = marks.includes(w.toLowerCase().replace(/[^a-z0-9%$'-]/g, ""));
                return (
                  <span
                    key={wi}
                    style={{
                      fontFamily: th.heading,
                      fontWeight: 700,
                      fontSize: lines.length > 3 ? 84 : 112,
                      lineHeight: 1.08,
                      textTransform: "uppercase",
                      color: hot ? th.accent : th.fg,
                      opacity: interpolate(s, [0, 0.4], [0, 1], { extrapolateRight: "clamp" }),
                      transform: `scale(${interpolate(s, [0, 1], [1.6, 1])}) translateY(${interpolate(s, [0, 1], [30, 0])}px)`,
                      textShadow: "0 6px 30px rgba(0,0,0,0.5)",
                      display: "inline-block",
                    }}
                  >
                    {w}
                  </span>
                );
              })}
            </div>
          );
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const StatCounter: React.FC<
  BaseProps & {
    value: number;
    prefix?: string;
    suffix?: string;
    decimals?: number;
    label: string;
    sublabel?: string;
    image?: string;
    icon?: "people" | "money" | "time" | "distance" | "none";
  }
> = ({ value, prefix = "", suffix = "", decimals = 0, label, sublabel, image, icon = "none", theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const p = ease(frame, 8, Math.max(20, duration * 0.55));
  const shown = (value * p).toLocaleString("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  const s = pop(frame, fps, 0);
  const lab = pop(frame, fps, duration * 0.55);
  const icons: Record<string, string> = { people: "👥", money: "💰", time: "⏱", distance: "📏", none: "" };
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.78} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 180 }}>
        {icon !== "none" && <div style={{ fontSize: 90, opacity: s }}>{icons[icon]}</div>}
        <div
          style={{
            fontFamily: th.heading,
            fontWeight: 700,
            fontSize: 260,
            color: th.accent,
            lineHeight: 1,
            transform: `scale(${interpolate(s, [0, 1], [0.6, 1])})`,
            fontVariantNumeric: "tabular-nums",
            textShadow: "0 10px 50px rgba(0,0,0,0.45)",
          }}
        >
          {prefix}
          {shown}
          {suffix}
        </div>
        <div
          style={{
            fontFamily: th.heading,
            fontSize: 72,
            color: th.fg,
            textTransform: "uppercase",
            letterSpacing: 4,
            marginTop: 10,
            opacity: lab,
            transform: `translateY(${interpolate(lab, [0, 1], [30, 0])}px)`,
          }}
        >
          {label}
        </div>
        {sublabel && (
          <div style={{ fontFamily: th.body, fontSize: 40, color: th.muted, marginTop: 14, opacity: lab }}>
            {sublabel}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const QuoteCard: React.FC<
  BaseProps & { quote: string; author: string; role?: string; image?: string }
> = ({ quote, author, role, image, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const words = quote.split(" ");
  const per = (duration * 0.6) / words.length;
  const a = pop(frame, fps, duration * 0.65);
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.82} blur={image ? 6 : 0} />
      <AbsoluteFill style={{ justifyContent: "center", padding: "0 200px 220px" }}>
        <div style={{ fontFamily: th.heading, fontSize: 260, color: th.accent, lineHeight: 0.6, opacity: pop(frame, fps, 0) }}>
          “
        </div>
        <div style={{ fontFamily: th.body, fontSize: 62, lineHeight: 1.35, color: th.fg, fontWeight: 600 }}>
          {words.map((w, i) => (
            <span key={i} style={{ opacity: ease(frame, i * per, i * per + 8, 0.12, 1) }}>
              {w}{" "}
            </span>
          ))}
        </div>
        <div style={{ marginTop: 40, opacity: a, transform: `translateX(${interpolate(a, [0, 1], [-40, 0])}px)` }}>
          <div style={{ fontFamily: th.heading, fontSize: 52, color: th.accent, textTransform: "uppercase" }}>— {author}</div>
          {role && <div style={{ fontFamily: th.body, fontSize: 34, color: th.muted }}>{role}</div>}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const ChapterCard: React.FC<BaseProps & { number?: number; title: string; subtitle?: string; image?: string }> = ({
  number,
  title,
  subtitle,
  image,
  theme,
}) => {
  const th = useTheme(theme);
  const { frame, fps } = useProgress();
  const a = pop(frame, fps, 0);
  const b = pop(frame, fps, 8);
  const line = ease(frame, 4, 30);
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.8} />
      <AbsoluteFill style={{ justifyContent: "center", padding: "0 180px 160px" }}>
        {number !== undefined && (
          <div
            style={{
              fontFamily: th.heading,
              fontSize: 220,
              fontWeight: 700,
              color: "transparent",
              WebkitTextStroke: `4px ${th.accent}`,
              opacity: a,
              lineHeight: 1,
            }}
          >
            {String(number).padStart(2, "0")}
          </div>
        )}
        <div style={{ height: 8, width: `${line * 520}px`, background: th.accent, margin: "18px 0 28px" }} />
        <div
          style={{
            fontFamily: th.heading,
            fontSize: 120,
            fontWeight: 700,
            color: th.fg,
            textTransform: "uppercase",
            opacity: b,
            transform: `translateY(${interpolate(b, [0, 1], [40, 0])}px)`,
            lineHeight: 1.05,
          }}
        >
          {title}
        </div>
        {subtitle && (
          <div style={{ fontFamily: th.body, fontSize: 46, color: th.muted, marginTop: 18, opacity: pop(frame, fps, 16) }}>
            {subtitle}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const LessonPlaque: React.FC<BaseProps & { heading?: string; lesson: string; year?: string; image?: string }> = ({
  heading = "The Lesson",
  lesson,
  year,
  image,
  theme,
}) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const s = pop(frame, fps, 0, 18);
  const shine = interpolate(frame, [duration * 0.3, duration * 0.6], [-60, 160], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill>
      <Background theme={th} image={image} dim={0.85} blur={8} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 200 }}>
        <div
          style={{
            width: 1200,
            padding: "70px 90px",
            borderRadius: 18,
            background: "linear-gradient(145deg,#b08d57 0%,#e6c98f 35%,#8c6a3a 70%,#c9a66b 100%)",
            boxShadow: "0 30px 80px rgba(0,0,0,0.6), inset 0 0 0 10px rgba(60,40,15,0.35)",
            transform: `scale(${interpolate(s, [0, 1], [0.85, 1])}) rotateX(${interpolate(s, [0, 1], [25, 0])}deg)`,
            opacity: s,
            position: "relative",
            overflow: "hidden",
            textAlign: "center",
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: `linear-gradient(110deg, transparent ${shine - 20}%, rgba(255,255,255,0.45) ${shine}%, transparent ${shine + 20}%)`,
            }}
          />
          <div style={{ fontFamily: th.heading, fontSize: 44, letterSpacing: 10, color: "#3b2a12", textTransform: "uppercase" }}>
            {heading}
          </div>
          <div style={{ height: 4, background: "#5a4020", margin: "24px auto", width: 300 }} />
          <div style={{ fontFamily: th.body, fontSize: 58, color: "#2b1d0b", lineHeight: 1.3, fontWeight: 700 }}>{lesson}</div>
          {year && <div style={{ fontFamily: th.heading, fontSize: 40, color: "#3b2a12", marginTop: 28 }}>{year}</div>}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

