import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { Background, BaseProps, ease, pop, useProgress, useTheme } from "../theme";

const Title: React.FC<{ text?: string; th: ReturnType<typeof useTheme>; frame: number; fps: number }> = ({ text, th, frame, fps }) => {
  if (!text) return null;
  const s = pop(frame, fps, 0);
  return (
    <div style={{ fontFamily: th.heading, fontSize: 70, color: th.fg, textTransform: "uppercase", opacity: s, marginBottom: 30, letterSpacing: 2 }}>
      {text}
    </div>
  );
};

const fmt = (v: number, unit = "") => `${v.toLocaleString("en-US", { maximumFractionDigits: v < 10 ? 1 : 0 })}${unit}`;

export const BarChart: React.FC<
  BaseProps & { title?: string; unit?: string; bars: { label: string; value: number; color?: string }[]; highlight?: number }
> = ({ title, unit = "", bars, highlight, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const max = Math.max(...bars.map((b) => b.value)) || 1;
  const per = (duration * 0.5) / bars.length;
  return (
    <AbsoluteFill>
      <Background theme={th} />
      <AbsoluteFill style={{ padding: "70px 520px 250px 140px" }}>
        <Title text={title} th={th} frame={frame} fps={fps} />
        <div style={{ display: "flex", flexDirection: "column", gap: 22, flex: 1, justifyContent: "center" }}>
          {bars.map((b, i) => {
            const p = ease(frame, i * per, i * per + 30);
            const hot = highlight === i;
            return (
              <div key={i} style={{ display: "grid", gridTemplateColumns: "300px 1fr", alignItems: "center", gap: 20 }}>
                <div style={{ fontFamily: th.heading, fontSize: 40, color: hot ? th.accent : th.fg, textAlign: "right", textTransform: "uppercase" }}>{b.label}</div>
                <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
                  <div
                    style={{
                      height: 64,
                      width: `${(b.value / max) * 100 * p * 0.82}%`,
                      background: b.color ?? (hot ? th.accent : th.muted),
                      borderRadius: 8,
                      boxShadow: hot ? `0 0 30px ${th.accent}88` : undefined,
                    }}
                  />
                  <div style={{ fontFamily: th.heading, fontSize: 44, color: th.fg, opacity: p }}>{fmt(b.value * p, unit)}</div>
                </div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const LineChart: React.FC<
  BaseProps & { title?: string; unit?: string; points: { x: string; y: number }[]; annotate?: { index: number; text: string }[] }
> = ({ title, unit = "", points, annotate = [], theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const w = 1300, h = 560;
  const max = Math.max(...points.map((p) => p.y)) * 1.1 || 1;
  const min = Math.min(0, ...points.map((p) => p.y));
  const xy = points.map((p, i) => [(i / Math.max(1, points.length - 1)) * w, h - ((p.y - min) / (max - min)) * h] as [number, number]);
  const prog = ease(frame, 10, duration * 0.7);
  const len = xy.slice(1).reduce((a, c, i) => a + Math.hypot(c[0] - xy[i][0], c[1] - xy[i][1]), 0);
  const shownIdx = Math.floor(prog * (points.length - 1));
  return (
    <AbsoluteFill>
      <Background theme={th} />
      <AbsoluteFill style={{ padding: "70px 140px 0" }}>
        <Title text={title} th={th} frame={frame} fps={fps} />
        <svg width={w + 200} height={h + 120} style={{ overflow: "visible" }}>
          <g transform="translate(100,20)">
            {[0, 0.25, 0.5, 0.75, 1].map((g) => (
              <g key={g}>
                <line x1={0} x2={w} y1={h - g * h} y2={h - g * h} stroke={th.muted} strokeOpacity={0.25} />
                <text x={-16} y={h - g * h + 10} fill={th.muted} fontFamily={th.body} fontSize={26} textAnchor="end">
                  {fmt(min + g * (max - min), unit)}
                </text>
              </g>
            ))}
            <polyline
              points={xy.map((p) => p.join(",")).join(" ")}
              fill="none"
              stroke={th.accent}
              strokeWidth={8}
              strokeLinejoin="round"
              strokeDasharray={len}
              strokeDashoffset={len * (1 - prog)}
              style={{ filter: `drop-shadow(0 0 10px ${th.accent})` }}
            />
            {xy.map(([x, y], i) => (
              <g key={i} opacity={i <= shownIdx ? 1 : 0}>
                <circle cx={x} cy={y} r={10} fill={th.bg} stroke={th.accent} strokeWidth={5} />
                <text x={x} y={h + 50} fill={th.fg} fontFamily={th.heading} fontSize={30} textAnchor="middle">
                  {points[i].x}
                </text>
              </g>
            ))}
            {annotate.map((a, i) => {
              const [x, y] = xy[a.index] ?? [0, 0];
              const o = a.index <= shownIdx ? pop(frame, fps, (a.index / (points.length - 1)) * duration * 0.7) : 0;
              return (
                <g key={`a${i}`} opacity={o}>
                  <line x1={x} y1={y - 16} x2={x} y2={y - 90} stroke={th.fg} strokeWidth={3} />
                  <text x={x} y={y - 104} fill={th.fg} fontFamily={th.heading} fontSize={34} textAnchor="middle">
                    {a.text}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const PieChart: React.FC<
  BaseProps & { title?: string; slices: { label: string; value: number; color?: string }[] }
> = ({ title, slices, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const total = slices.reduce((a, s) => a + s.value, 0) || 1;
  const prog = ease(frame, 6, duration * 0.6);
  const colors = [th.accent, th.danger, "#38bdf8", "#a78bfa", "#34d399", th.muted];
  let acc = 0;
  const r = 300, cx = 360, cy = 380;
  return (
    <AbsoluteFill>
      <Background theme={th} />
      <AbsoluteFill style={{ padding: "70px 140px 0" }}>
        <Title text={title} th={th} frame={frame} fps={fps} />
        <div style={{ display: "flex", alignItems: "center", gap: 80 }}>
          <svg width={720} height={760}>
            {slices.map((s, i) => {
              const a0 = (acc / total) * Math.PI * 2 * prog - Math.PI / 2;
              acc += s.value;
              const a1 = (acc / total) * Math.PI * 2 * prog - Math.PI / 2;
              const large = a1 - a0 > Math.PI ? 1 : 0;
              const d = `M${cx},${cy} L${cx + r * Math.cos(a0)},${cy + r * Math.sin(a0)} A${r},${r} 0 ${large} 1 ${cx + r * Math.cos(a1)},${cy + r * Math.sin(a1)} Z`;
              return <path key={i} d={d} fill={s.color ?? colors[i % colors.length]} stroke={th.bg} strokeWidth={6} />;
            })}
          </svg>
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            {slices.map((s, i) => (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 20, opacity: pop(frame, fps, duration * 0.3 + i * 6) }}>
                <div style={{ width: 40, height: 40, borderRadius: 8, background: s.color ?? colors[i % colors.length] }} />
                <div style={{ fontFamily: th.heading, fontSize: 44, color: th.fg, textTransform: "uppercase" }}>
                  {s.label} <span style={{ color: th.muted }}>{Math.round((s.value / total) * 100)}%</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const Timeline: React.FC<
  BaseProps & { title?: string; events: { date: string; label: string; image?: string }[]; highlight?: number }
> = ({ title, events, highlight, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const gap = 420;
  const per = (duration * 0.8) / Math.max(1, events.length);
  const cam = interpolate(frame, events.map((_, i) => i * per), events.map((_, i) => Math.max(0, i * gap - 1920 / 2 + 260)), {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const lineLen = ease(frame, 0, duration * 0.85) * (events.length * gap);
  return (
    <AbsoluteFill>
      <Background theme={th} />
      <AbsoluteFill style={{ padding: "70px 140px" }}>
        <Title text={title} th={th} frame={frame} fps={fps} />
      </AbsoluteFill>
      <div style={{ position: "absolute", top: 520, left: 200, transform: `translateX(${-(events.length > 4 ? cam : 0)}px)` }}>
        <div style={{ position: "absolute", top: 0, left: 0, height: 8, width: lineLen, background: th.muted, borderRadius: 4 }} />
        {events.map((e, i) => {
          const s = pop(frame, fps, i * per, 11);
          const hot = highlight === i;
          const up = i % 2 === 0;
          return (
            <div key={i} style={{ position: "absolute", left: i * gap, top: 0, transform: `scale(${s})`, transformOrigin: "0 4px" }}>
              <div style={{ position: "absolute", left: -18, top: -14, width: 36, height: 36, borderRadius: 18, background: hot ? th.danger : th.accent, border: `6px solid ${th.bg}` }} />
              <div style={{ position: "absolute", left: -2, top: up ? -150 : 30, width: 4, height: 120, background: `${th.muted}88` }} />
              <div style={{ position: "absolute", left: -160, top: up ? -330 : 160, width: 320, textAlign: "center" }}>
                <div style={{ fontFamily: th.heading, fontSize: 56, color: hot ? th.danger : th.accent }}>{e.date}</div>
                <div style={{ fontFamily: th.body, fontSize: 32, color: th.fg, fontWeight: 600, lineHeight: 1.25 }}>{e.label}</div>
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const ProcessFlow: React.FC<BaseProps & { title?: string; steps: string[]; failAt?: number }> = ({ title, steps, failAt, theme }) => {
  const th = useTheme(theme);
  const { frame, fps, duration } = useProgress();
  const per = (duration * 0.75) / steps.length;
  const cols = steps.length <= 4 ? steps.length : Math.ceil(steps.length / 2);
  return (
    <AbsoluteFill>
      <Background theme={th} />
      <AbsoluteFill style={{ padding: "70px 140px 260px" }}>
        <Title text={title} th={th} frame={frame} fps={fps} />
        <div style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, 1fr)`, gap: "50px 70px", flex: 1, alignContent: "center" }}>
          {steps.map((s, i) => {
            const a = pop(frame, fps, i * per, 12);
            const failing = failAt === i && frame > i * per + per * 0.5;
            const shake = failing ? Math.sin(frame * 2.3) * 6 * Math.max(0, 1 - (frame - i * per - per * 0.5) / 20) : 0;
            return (
              <div key={i} style={{ position: "relative", opacity: a, transform: `scale(${interpolate(a, [0, 1], [0.7, 1])}) translateX(${shake}px)` }}>
                <div
                  style={{
                    border: `5px solid ${failing ? th.danger : th.accent}`,
                    background: failing ? `${th.danger}33` : "rgba(255,255,255,0.05)",
                    borderRadius: 18,
                    padding: "34px 28px",
                    minHeight: 160,
                    display: "flex",
                    gap: 18,
                    alignItems: "center",
                  }}
                >
                  <div style={{ fontFamily: th.heading, fontSize: 70, color: failing ? th.danger : th.accent }}>{i + 1}</div>
                  <div style={{ fontFamily: th.body, fontSize: 36, color: th.fg, fontWeight: 600, lineHeight: 1.25 }}>{s}</div>
                </div>
                {i < steps.length - 1 && (i + 1) % cols !== 0 && (
                  <div style={{ position: "absolute", right: -62, top: "40%", fontSize: 56, color: th.muted, opacity: ease(frame, (i + 1) * per - 6, (i + 1) * per) }}>➜</div>
                )}
                {failing && (
                  <div style={{ position: "absolute", top: -26, right: -10, fontFamily: th.heading, fontSize: 40, color: "#fff", background: th.danger, padding: "4px 14px", borderRadius: 8 }}>
                    FAILURE
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
