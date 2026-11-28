import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as anton } from "@remotion/google-fonts/Anton";
import { loadFont as archivo } from "@remotion/google-fonts/ArchivoBlack";
import { loadFont as instrument } from "@remotion/google-fonts/InstrumentSerif";
import { loadFont as marker } from "@remotion/google-fonts/PermanentMarker";
import { loadFont as montserrat } from "@remotion/google-fonts/Montserrat";
import { loadFont as mukta } from "@remotion/google-fonts/Mukta";
import { loadFont as spaceMono } from "@remotion/google-fonts/SpaceMono";
import { loadFont as bebas } from "@remotion/google-fonts/BebasNeue";
import { loadFont as caveat } from "@remotion/google-fonts/Caveat";
import { loadFont as courier } from "@remotion/google-fonts/CourierPrime";
import { loadFont as inter } from "@remotion/google-fonts/Inter";
import { loadFont as lora } from "@remotion/google-fonts/Lora";
import { loadFont as oswald } from "@remotion/google-fonts/Oswald";
import { loadFont as playfair } from "@remotion/google-fonts/PlayfairDisplay";
import { loadFont as specialElite } from "@remotion/google-fonts/SpecialElite";

export type Theme = {
  bg: string;
  fg: string;
  accent: string;
  muted: string;
  danger: string;
  paper: string;
  ink: string;
  fontHeading: string;
  fontBody: string;
  fontMono: string;
};

export const defaultTheme: Theme = {
  bg: "#0f172a",
  fg: "#ffffff",
  accent: "#f59e0b",
  muted: "#94a3b8",
  danger: "#ef4444",
  paper: "#efe6d2",
  ink: "#2b2118",
  fontHeading: "Oswald",
  fontBody: "Inter",
  fontMono: "SpecialElite",
};

const loaders: Record<string, () => string> = {
  Anton: () => anton("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  ArchivoBlack: () => archivo("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  InstrumentSerif: () => instrument("italic", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  PermanentMarker: () => marker("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  Montserrat: () => montserrat("normal", { weights: ["400", "800"], subsets: ["latin"] }).fontFamily,
  Mukta: () => mukta("normal", { weights: ["400", "700", "800"], subsets: ["latin", "devanagari"] }).fontFamily,
  SpaceMono: () => spaceMono("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  BebasNeue: () => bebas("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  Caveat: () => caveat("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  CourierPrime: () => courier("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  Inter: () => inter("normal", { weights: ["400", "600", "800"], subsets: ["latin"] }).fontFamily,
  Lora: () => lora("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  Oswald: () => oswald("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  PlayfairDisplay: () => playfair("normal", { weights: ["700", "900"], subsets: ["latin"] }).fontFamily,
  SpecialElite: () => specialElite("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
};
const loaded: Record<string, string> = {};

const load = (name: string): string => {
  const key = loaders[name] ? name : "Inter";
  if (!loaded[key]) loaded[key] = loaders[key]();
  return loaded[key];
};

export const font = (name: string): string => `${load(name)}, ${load("Mukta")}`;

export type BaseProps = { theme?: Partial<Theme>; durationInFrames?: number };

export const useTheme = (theme?: Partial<Theme>): Theme & { heading: string; body: string; mono: string } => {
  const t = { ...defaultTheme, ...(theme ?? {}) };
  return { ...t, heading: font(t.fontHeading), body: font(t.fontBody), mono: font(t.fontMono) };
};

export const src = (path?: string): string | undefined => {
  if (!path) return undefined;
  return /^(https?:|data:)/.test(path) ? path : staticFile(path);
};

export const useProgress = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();
  return { frame, fps, duration: durationInFrames, t: frame / Math.max(1, durationInFrames - 1) };
};

export const pop = (frame: number, fps: number, delay = 0, damping = 14) =>
  spring({ frame: frame - delay, fps, config: { damping, stiffness: 160, mass: 0.6 } });

export const ease = (frame: number, from: number, to: number, a = 0, b = 1) =>
  interpolate(frame, [from, to], [a, b], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.33, 1, 0.68, 1),
  });

export const Background: React.FC<{ theme: Theme; image?: string; dim?: number; blur?: number }> = ({
  theme,
  image,
  dim = 0.65,
  blur = 0,
}) => {
  const { frame, duration } = useProgress();
  const scale = interpolate(frame, [0, duration], [1.05, 1.15]);
  return (
    <AbsoluteFill style={{ backgroundColor: theme.bg }}>
      {image ? (
        <>
          <Img
            src={src(image)!}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${scale})`,
              filter: blur ? `blur(${blur}px)` : undefined,
            }}
          />
          <AbsoluteFill style={{ backgroundColor: theme.bg, opacity: dim }} />
        </>
      ) : (
        <AbsoluteFill
          style={{
            background: `radial-gradient(ellipse at 50% 40%, ${shade(theme.bg, 18)} 0%, ${theme.bg} 70%)`,
          }}
        />
      )}
    </AbsoluteFill>
  );
};

export function shade(hex: string, amount: number): string {
  const n = parseInt(hex.replace("#", ""), 16);
  const c = (v: number) => Math.max(0, Math.min(255, v + amount));
  const r = c((n >> 16) & 255), g = c((n >> 8) & 255), b = c(n & 255);
  return `#${((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1)}`;
}

export const SAFE = { bottom: 230, cornerW: 470, cornerH: 470 };
