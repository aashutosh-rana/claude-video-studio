import React from "react";
import { AbsoluteFill, CalculateMetadataFunction, Composition, getInputProps, Sequence, Still, useVideoConfig } from "remotion";
import { defaultTheme, Theme } from "./theme";
import { BarChart, LineChart, PieChart, ProcessFlow, Timeline } from "./components/charts";
import { BlueprintReveal, ChalkBoard, DrawSVG, ForceDiagram, LastNormalMoment, Parallax, PhotoAnnotate, SplitCompare } from "./components/diagram";
import {
  BackdropWord, BeforeAfter, Checklist, CrayonWrite, DotReveal, FlipClock, GlassStat, HeadlineMontage, HugeStrike, LedSign,
  MagazineCover, Messages, Receipt, SelectResize, Stamp, TapeLabel, TierList, Tunnel,
} from "./components/fx";
import {
  BigEmoji, BrandOutro, FilmFinish, HighlightText, KeyPhrase, LogoReveal, Leaderboard, PaperNote, PhoneMock, Quiz, ScoreRing, StatRoll, TrailerTitle, Versus,
} from "./components/cards";
import { GlobeZoom, MapScene } from "./components/maps";
import { ChapterTitle, FactPop, FailureClock, LocationStamp, LowerThird, Thumbnail } from "./components/overlays";
import { CaseFile, DocumentReveal, Headline, VerdictCard, WarningLedger } from "./components/paper";
import { BlastWave, FloodFront, ScaleIt } from "./components/physics";
import { ChapterCard, KineticText, LessonPlaque, QuoteCard, StatCounter } from "./components/text";

type AnyFC = React.FC<Record<string, unknown>>;

const SVG_SAMPLE =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080"><rect x="460" y="300" width="1000" height="420" fill="none" stroke="#f59e0b" stroke-width="8"/><line x1="460" y1="510" x2="1460" y2="510" stroke="#fff" stroke-width="6"/><circle cx="960" cy="510" r="120" fill="#ef4444"/><text x="960" y="250" fill="#fff" font-size="64" text-anchor="middle" font-family="Helvetica">LOAD PATH</text></svg>';

export const scenes: Record<string, { component: AnyFC; defaults: Record<string, unknown> }> = {
  KineticText: { component: KineticText as AnyFC, defaults: { lines: ["Two ships.", "One mistake.", "A city erased."], emphasis: ["mistake."] } },
  StatCounter: { component: StatCounter as AnyFC, defaults: { value: 1963, label: "People killed", sublabel: "Halifax, 6 December 1917", icon: "people" } },
  QuoteCard: { component: QuoteCard as AnyFC, defaults: { quote: "The whole harbour seemed to lift into the air.", author: "Survivor", role: "Halifax, 1917" } },
  ChapterCard: { component: ChapterCard as AnyFC, defaults: { number: 2, title: "The collision", subtitle: "8:45 AM, The Narrows" } },
  LessonPlaque: { component: LessonPlaque as AnyFC, defaults: { lesson: "Ships carrying explosives must fly a warning flag and never enter a busy harbour unescorted.", year: "1917" } },
  MapScene: {
    component: MapScene as AnyFC,
    defaults: {
      from: { center: [-40, 40], spanKm: 9000 },
      view: { center: [-63.58, 44.66], spanKm: 60 },
      points: [{ lon: -63.58, lat: 44.66, label: "Halifax", at: 0.4, pulse: true }],
      rings: [{ lon: -63.6, lat: 44.67, radiusKm: 2.6, label: "Total destruction", start: 0.55, end: 0.8 }],
      title: "Halifax Harbour",
    },
  },
  GlobeZoom: { component: GlobeZoom as AnyFC, defaults: { target: [-63.58, 44.66], label: "Halifax", endSpanKm: 400 } },
  Headline: { component: Headline as AnyFC, defaults: { paper: "The Daily Record", date: "Friday, 7 December 1917", headline: "City in ruins", subhead: "Thousands feared dead after harbour blast" } },
  DocumentReveal: {
    component: DocumentReveal as AnyFC,
    defaults: { title: "Inquiry findings", date: "1918", lines: ["The vessel entered without a warning flag.", "Both pilots misjudged the passage.", "No escort was provided."], highlight: [0], stamp: "NEGLIGENCE" },
  },
  WarningLedger: { component: WarningLedger as AnyFC, defaults: { entries: [{ date: "1915", text: "Harbour rules called unsafe" }, { date: "1916", text: "Request for escorts" }] } },
  CaseFile: { component: CaseFile as AnyFC, defaults: { items: [{ caption: "The ship", note: "Mont-Blanc" }, { caption: "The pilot", note: "?" }, { caption: "The cargo", note: "2,925 t" }], connections: [[0, 1], [1, 2]] } },
  VerdictCard: {
    component: VerdictCard as AnyFC,
    defaults: { subject: "Halifax Explosion", rows: [{ label: "Cause", value: "Collision in the Narrows" }, { label: "Lives lost", value: "~1,950" }], score: { label: "Preventability", value: 9, max: 10 } },
  },
  BarChart: { component: BarChart as AnyFC, defaults: { title: "Largest accidental explosions", unit: " kt", bars: [{ label: "Halifax", value: 2.9 }, { label: "Beirut", value: 1.1 }, { label: "Texas City", value: 3.2 }], highlight: 0 } },
  LineChart: { component: LineChart as AnyFC, defaults: { title: "Harbour traffic", points: [{ x: "1914", y: 2 }, { x: "1915", y: 5 }, { x: "1916", y: 9 }, { x: "1917", y: 17 }] } },
  PieChart: { component: PieChart as AnyFC, defaults: { title: "Cargo", slices: [{ label: "Picric acid", value: 2366 }, { label: "TNT", value: 250 }, { label: "Benzol", value: 246 }] } },
  Timeline: { component: Timeline as AnyFC, defaults: { title: "6 December 1917", events: [{ date: "7:30", label: "Mont-Blanc waits" }, { date: "8:45", label: "Collision" }, { date: "9:04", label: "Explosion" }], highlight: 2 } },
  ProcessFlow: { component: ProcessFlow as AnyFC, defaults: { title: "Chain of failure", steps: ["Wrong side of channel", "Late signals", "Collision", "Fire"], failAt: 2 } },
  DrawSVG: { component: DrawSVG as AnyFC, defaults: { svg: SVG_SAMPLE } },
  ChalkBoard: { component: ChalkBoard as AnyFC, defaults: { svg: SVG_SAMPLE, title: "Why it exploded" } },
  BlueprintReveal: { component: BlueprintReveal as AnyFC, defaults: { image: "sample.jpg", annotations: [{ points: [[0.3, 0.7], [0.5, 0.4]], label: "Blast cloud" }], stress: [[0.2, 0.8], [0.5, 0.5], [0.8, 0.8]], crack: [0.5, 0.5] } },
  PhotoAnnotate: { component: PhotoAnnotate as AnyFC, defaults: { image: "sample.jpg", marks: [{ type: "circle", x: 0.5, y: 0.4, label: "Ground zero" }] } },
  SplitCompare: { component: SplitCompare as AnyFC, defaults: { title: "Design vs reality", left: { label: "Design", text: "One continuous rod" }, right: { label: "As built", text: "Two separate rods" }, diverge: { at: 0.6, text: "Load doubled here" } } },
  LastNormalMoment: { component: LastNormalMoment as AnyFC, defaults: { image: "sample.jpg", time: "8:45 AM", remaining: "19 minutes left", place: "Halifax" } },
  Parallax: { component: Parallax as AnyFC, defaults: { image: "sample.jpg", foreground: "sample.jpg" } },
  ForceDiagram: {
    component: ForceDiagram as AnyFC,
    defaults: {
      title: "Walkway hanger load",
      nodes: { a: [0.2, 0.75], b: [0.5, 0.75], c: [0.8, 0.75], d: [0.35, 0.35], e: [0.65, 0.35] },
      members: [{ a: "a", b: "b", stress: 0.6 }, { a: "b", b: "c", stress: 0.6 }, { a: "a", b: "d", stress: -0.7 }, { a: "d", b: "e", stress: -0.9, label: "Max compression" }, { a: "e", b: "c", stress: -0.7 }, { a: "d", b: "b", stress: 0.3 }, { a: "b", b: "e", stress: 0.3 }],
      loads: [{ node: "b", dx: 0, dy: 1, magnitude: "180 kN" }],
      supports: [{ node: "a", type: "pin" }, { node: "c", type: "roller" }],
      failAt: 3,
    },
  },
  BlastWave: { component: BlastWave as AnyFC, defaults: { metersPerPixel: 4, energyKtTNT: 2.9, realSeconds: 3, zones: [{ radiusM: 800, label: "Total destruction" }] } },
  FloodFront: { component: FloodFront as AnyFC, defaults: { path: [[0.1, 0.3], [0.4, 0.5], [0.7, 0.45], [0.9, 0.7]], depthM: 60, lengthKm: 20, realMinutes: 20, label: "Flood front" } },
  ScaleIt: { component: ScaleIt as AnyFC, defaults: { title: "How tall was the blast cloud?", subject: { name: "Blast cloud", height: 3600, shape: "cloud", width: 1500 }, compare: ["Empire State Building", "Eiffel Tower"] } },
  Receipt: { component: Receipt as AnyFC, defaults: { title: "The cost of Halifax", subtitle: "6 December 1917", items: [{ label: "Lives lost", value: "~1,950" }, { label: "Injured", value: "~9,000" }, { label: "Homeless", value: "~25,000" }, { label: "Damage (1917 CAD)", value: "$35M" }], total: { label: "Warnings heeded", value: "0" }, footer: "THANK YOU FOR NOTHING" } },
  TierList: { component: TierList as AnyFC, defaults: { title: "Most preventable disasters", tiers: [{ label: "S", items: ["Hyatt"] }, { label: "A", items: ["Sampoong", "Teton"] }, { label: "B", items: ["Vajont"] }, { label: "C", items: ["Banqiao"] }], highlight: { item: "Halifax", tier: 0 } } },
  Messages: { component: Messages as AnyFC, defaults: { variant: "telegram", title: "8:45 AM", messages: [{ from: "Vince Coleman", time: "8:58", text: "Hold up the train. Ammunition ship afire in harbor. Guess this will be my last message. Good-bye boys." }] } },
  BeforeAfter: { component: BeforeAfter as AnyFC, defaults: { before: "sample.jpg", after: "sample.jpg" } },
  SelectResize: { component: SelectResize as AnyFC, defaults: { value: "2.9 kt", label: "Yield of the Halifax blast" } },
  DotReveal: { component: DotReveal as AnyFC, defaults: { image: "sample.jpg" } },
  Tunnel: { component: Tunnel as AnyFC, defaults: { image: "sample.jpg" } },
  MagazineCover: { component: MagazineCover as AnyFC, defaults: { masthead: "PROFILE", image: "sample.jpg", headline: "The keeper of the light", coverlines: ["Inside the harbour", "100 years later"], issue: "No. 42" } },
  HeadlineMontage: { component: HeadlineMontage as AnyFC, defaults: { word: "Halifax", pages: [{ paper: "The Daily Record", date: "7 Dec 1917", headline: "Halifax in ruins" }, { paper: "Evening Courier", date: "7 Dec 1917", headline: "Halifax burns" }, { paper: "The Morning Post", date: "8 Dec 1917", headline: "Help for Halifax" }] } },
  Checklist: { component: Checklist as AnyFC, defaults: { title: "What went wrong", items: ["No warning flag", "Wrong side of channel", "No escort", "Crowds at the shore"] } },
  GlassStat: { component: GlassStat as AnyFC, defaults: { value: 2.9, decimals: 1, suffix: " kt", label: "Blast yield (TNT equivalent)" } },
  HighlightText: { component: HighlightText as AnyFC, defaults: { text: "The ship entered the harbour without flying the red flag that warned of explosives.", highlight: "without flying the red flag", source: "Inquiry report, 1918" } },
  KeyPhrase: { component: KeyPhrase as AnyFC, defaults: { text: "Reading is not [remembering]" } },
  PaperNote: { component: PaperNote as AnyFC, defaults: { title: "Notes", lines: ["Collision at 8:45", "Fire on deck", "Explosion at 9:04"], circle: 2, tick: [0, 1], sticky: "19 minutes!", label: "Key fact" } },
  Quiz: { component: Quiz as AnyFC, defaults: { question: "What cargo made the blast so big?", options: ["Coal", "Picric acid", "Timber", "Grain"], answer: 1 } },
  Versus: { component: Versus as AnyFC, defaults: { left: "Design", right: "As built", symbol: "≠" } },
  ScoreRing: { component: ScoreRing as AnyFC, defaults: { value: 9, max: 10, label: "Preventability" } },
  Leaderboard: { component: Leaderboard as AnyFC, defaults: { title: "Biggest blasts", rows: [{ name: "Texas City", before: 3200 }, { name: "Halifax", before: 2900, after: 3400 }, { name: "Beirut", before: 1100 }], highlight: "Halifax", unit: " t" } },
  StatRoll: { component: StatRoll as AnyFC, defaults: { value: "1,782", label: "Lives lost" } },
  BigEmoji: { component: BigEmoji as AnyFC, defaults: { emoji: "🤯", text: "In 19 minutes" } },
  LogoReveal: { component: LogoReveal as AnyFC, defaults: { logo: "sample.jpg", name: "Your Brand", tagline: "Made with Claude" } },
  BrandOutro: { component: BrandOutro as AnyFC, defaults: { name: "Your Product", tagline: "The one-line promise", cta: "Download now", url: "example.com" } },
  PhoneMock: { component: PhoneMock as AnyFC, defaults: { screen: "sample.jpg", title: "Your app", caption: "Show any screen or screenshot", scroll: true } },
};

export const overlays: Record<string, { component: AnyFC; defaults: Record<string, unknown> }> = {
  FilmFinish: { component: FilmFinish as AnyFC, defaults: { leakAt: 0.5 } },
  TrailerTitle: { component: TrailerTitle as AnyFC, defaults: { text: "Nineteen minutes" } },
  BackdropWord: { component: BackdropWord as AnyFC, defaults: { word: "Negligence" } },
  HugeStrike: { component: HugeStrike as AnyFC, defaults: { word: "Safe" } },
  CrayonWrite: { component: CrayonWrite as AnyFC, defaults: { word: "Why?" } },
  LedSign: { component: LedSign as AnyFC, defaults: { text: "Danger" } },
  FlipClock: { component: FlipClock as AnyFC, defaults: { values: ["3", "2", "1"], label: "Seconds left" } },
  TapeLabel: { component: TapeLabel as AnyFC, defaults: { text: "Declared safe" } },
  Stamp: { component: Stamp as AnyFC, defaults: { text: "Rejected" } },
  FailureClock: { component: FailureClock as AnyFC, defaults: { label: "Until the explosion", start: "00:19:00" } },
  LowerThird: { component: LowerThird as AnyFC, defaults: { name: "Vince Coleman", role: "Train dispatcher" } },
  LocationStamp: { component: LocationStamp as AnyFC, defaults: { lines: ["6 DECEMBER 1917", "HALIFAX, NOVA SCOTIA"] } },
  ChapterTitle: { component: ChapterTitle as AnyFC, defaults: { number: 3, title: "The collision" } },
  FactPop: { component: FactPop as AnyFC, defaults: { text: "The blast was the largest man-made explosion before the atomic bomb.", source: "Halifax Explosion Memorial" } },
};

const RESPONSIVE = new Set([
  "KineticText", "StatCounter", "QuoteCard", "ChapterCard", "MapScene", "GlobeZoom", "LastNormalMoment", "Parallax",
  "DrawSVG", "ChalkBoard", "BackdropWord", "HugeStrike", "CrayonWrite", "LedSign", "FlipClock", "TapeLabel", "Stamp",
  "Receipt", "TierList", "Messages", "BeforeAfter", "SelectResize", "DotReveal", "Tunnel", "MagazineCover",
  "HeadlineMontage", "Checklist", "GlassStat", "FilmFinish", "TrailerTitle", "HighlightText", "KeyPhrase", "PaperNote",
  "Quiz", "Versus", "ScoreRing", "Leaderboard", "StatRoll", "BigEmoji", "PhoneMock", "LogoReveal", "BrandOutro", "FailureClock", "LowerThird",
  "LocationStamp", "ChapterTitle", "FactPop",
]);

const withDelay = (Inner: AnyFC): AnyFC => {
  const Delayed: AnyFC = (props) => {
    const { fps } = useVideoConfig();
    const delay = Math.round(Number(props.delaySec ?? 0) * fps);
    const content = delay <= 0 ? <Inner {...props} /> : (
      <Sequence from={delay}>
        <Inner {...props} />
      </Sequence>
    );
    if (!props.asScene) return content;
    const th = { ...defaultTheme, ...((props.theme as Partial<Theme>) ?? {}) };
    return (
      <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 40%, ${th.bg} 0%, #05070d 100%)` }}>
        {content}
      </AbsoluteFill>
    );
  };
  return Delayed;
};

const fitStage = (Inner: AnyFC, transparent: boolean): AnyFC => {
  const Fitted: AnyFC = (props) => {
    const { width, height } = useVideoConfig();
    if (Math.abs(width / height - 16 / 9) < 0.01) return <Inner {...props} />;
    const scale = Math.min(width / 1920, height / 1080) * (height > width ? 1 : 0.98);
    const th = { ...defaultTheme, ...((props.theme as Partial<Theme>) ?? {}) };
    return (
      <AbsoluteFill style={{ background: transparent ? undefined : `radial-gradient(ellipse at 50% 40%, ${th.bg} 0%, #000 100%)` }}>
        <div style={{ position: "absolute", width: 1920, height: 1080, left: (width - 1920 * scale) / 2, top: (height - 1080 * scale) / 2 - (height > width ? height * 0.08 : 0), transform: `scale(${scale})`, transformOrigin: "0 0", overflow: "hidden", borderRadius: transparent ? 0 : 24 / scale, boxShadow: transparent ? undefined : "0 30px 80px #000c" }}>
          <Inner {...props} />
        </div>
      </AbsoluteFill>
    );
  };
  return Fitted;
};

const meta: CalculateMetadataFunction<Record<string, unknown>> = ({ props }) => ({
  durationInFrames: Math.max(1, Number(props.durationInFrames ?? 180)),
  width: Number(props.width ?? 1920),
  height: Number(props.height ?? 1080),
});

const preview = Object.keys(getInputProps() ?? {}).length === 0;

export const Root: React.FC = () => (
  <>
    {Object.entries({ ...scenes, ...overlays }).map(([id, s]) => (
      <Composition
        key={id}
        id={id}
        component={withDelay(RESPONSIVE.has(id) ? s.component : fitStage(s.component, id in overlays))}
        durationInFrames={180}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={preview ? s.defaults : {}}
        calculateMetadata={meta}
      />
    ))}
    <Still
      id="Thumbnail"
      component={Thumbnail as AnyFC}
      width={1280}
      height={720}
      defaultProps={preview ? { image: "sample.jpg", text: "The day Halifax was erased", highlight: ["Halifax"] } : {}}
    />
  </>
);
