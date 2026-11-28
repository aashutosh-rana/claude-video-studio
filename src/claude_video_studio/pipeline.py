import hashlib
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import audio, dialogue as dlg, ingest as ing, render, styles
from .config import FORMATS, Settings
from .effects import LOOKS, TRANSITION_SFX, TRANSITIONS, transition
from .engines import EngineError, blender_version, code_version, cutout, motion_version, render_blender, render_motion
from .host import ASSETS as CHARACTERS, EXPRESSIONS, PROPS, Rig, find_character, render_host_clip
from . import transcribe as tr
from .media import ApiVoice, QuotaExhausted, api_keys, audio_duration, silences, to_wav
from .visuals import NoPhotoFound, PhotoFetcher, rasterize_svg

CHUNK_WORDS = 200
CHUNK_GAP = 0.45
AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac", ".webm", ".aiff", ".aif")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
KINDS = ("photo", "image", "svg", "draw", "chalk", "motion", "parallax", "blender", "video", "footage", "dialogue")
LINE_GAP = 0.3
HOST_MODES = ("full", "corner", "none", "pop", "desk", "board")
HOST_FX = ("walk_in", "walk_out", "wave_in", "wave_out")
SCENE_COMPONENTS = (
    "KineticText", "StatCounter", "QuoteCard", "ChapterCard", "LessonPlaque", "MapScene", "GlobeZoom", "Headline",
    "DocumentReveal", "WarningLedger", "CaseFile", "VerdictCard", "BarChart", "LineChart", "PieChart", "Timeline",
    "ProcessFlow", "DrawSVG", "ChalkBoard", "ForceDiagram", "BlueprintReveal", "PhotoAnnotate", "SplitCompare", "LastNormalMoment",
    "Parallax", "BlastWave", "FloodFront", "ScaleIt", "Receipt", "TierList", "Messages", "BeforeAfter", "SelectResize",
    "DotReveal", "Tunnel", "MagazineCover", "HeadlineMontage", "Checklist", "GlassStat", "HighlightText", "KeyPhrase",
    "PaperNote", "Quiz", "Versus", "ScoreRing", "Leaderboard", "StatRoll", "BigEmoji", "PhoneMock", "LogoReveal",
    "BrandOutro",
)
OVERLAY_COMPONENTS = (
    "FailureClock", "LowerThird", "LocationStamp", "ChapterTitle", "FactPop", "BackdropWord", "HugeStrike",
    "CrayonWrite", "LedSign", "FlipClock", "TapeLabel", "Stamp", "FilmFinish", "TrailerTitle",
)
SCENE_COMPONENTS = SCENE_COMPONENTS + tuple(c for c in OVERLAY_COMPONENTS if c not in ("ChapterTitle", "FilmFinish"))
AUTO_SFX = {
    "DocumentReveal": [{"type": "typewriter", "at": 0.4}],
    "WarningLedger": [{"type": "typewriter", "at": 0.3}],
    "LocationStamp": [{"type": "typewriter", "at": 0.3}],
    "BlastWave": [{"type": "boom", "at": 0.0}],
    "LastNormalMoment": [{"type": "impact", "at_frac": 0.35}],
    "Stamp": [{"type": "impact", "at_frac": 0.15}],
    "Receipt": [{"type": "typewriter", "at": 0.2}],
    "HugeStrike": [{"type": "whoosh", "at_frac": 0.5, "gain": -4}],
    "BackdropWord": [{"type": "impact", "at": 0.05, "gain": -6}],
    "TapeLabel": [{"type": "impact", "at": 0.0, "gain": -8}],
    "FlipClock": [{"type": "tick", "at": 0.0}],
    "LedSign": [{"type": "glitch", "at": 0.3, "gain": -8}],
    "TrailerTitle": [{"type": "impact", "at": 0.0, "gain": -4}],
    "StatRoll": [{"type": "tick", "at": 0.0, "rate": 8, "gain": -10}],
    "Quiz": [{"type": "impact", "at_frac": 0.65, "gain": -6}],
    "PaperNote": [{"type": "whoosh", "at": 0.0, "gain": -6}],
    "KineticText": [{"type": "impact", "at": 0.1, "gain": -6}],
    "FailureClock": [{"type": "tick", "at": 0.0, "gain": -4}],
}


def _hash(*parts) -> str:
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:8]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "video"


def normalize_visual(sc: dict) -> dict:
    v = sc.get("visual", "photo")
    if isinstance(v, str):
        v = {"kind": v, "query": sc.get("query", ""), "svg_brief": sc.get("svg_brief", "")}
    return dict(v)


@dataclass
class Scene:
    id: str
    section: int
    narration: str
    visual: dict
    raw: dict

    @property
    def words(self) -> int:
        return len(self.narration.split())

    @property
    def kind(self) -> str:
        return self.visual.get("kind", "photo")


@dataclass
class Chunk:
    id: str
    scenes: list[Scene]
    line_text: str | None = None
    who: str | None = None
    voice: str | None = None
    style: str | None = None
    line: dict | None = None

    @property
    def text(self) -> str:
        if self.line_text is not None:
            return self.line_text
        return "\n\n".join(s.narration.strip() for s in self.scenes)


@dataclass
class Report:
    script_errors: list[str] = field(default_factory=list)
    missing_svgs: list[dict] = field(default_factory=list)
    broken_svgs: list[dict] = field(default_factory=list)
    missing_blender: list[dict] = field(default_factory=list)
    photo_misses: list[dict] = field(default_factory=list)
    asset_errors: list[dict] = field(default_factory=list)
    missing_voice: list[str] = field(default_factory=list)
    voice_issues: list[dict] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def blocked(self) -> bool:
        return bool(self.script_errors or self.missing_svgs or self.broken_svgs or self.missing_blender
                    or self.photo_misses or self.asset_errors or self.missing_voice)


def _asset_refs(value) -> list[str]:
    if isinstance(value, str):
        return [value[6:]] if value.startswith("asset:") else []
    if isinstance(value, dict):
        return [r for v in value.values() for r in _asset_refs(v)]
    if isinstance(value, list):
        return [r for v in value for r in _asset_refs(v)]
    return []


def validate_script(script: dict) -> list[str]:
    errors = []
    for key in ("title", "description", "tags", "sections"):
        if key not in script:
            errors.append(f"missing top-level key: {key}")
    assets = script.get("assets", {})
    ids = set()
    for si, sec in enumerate(script.get("sections", [])):
        if not sec.get("heading"):
            errors.append(f"sections[{si}] has no heading")
        if sec.get("mood") and sec["mood"] not in (*audio.MOODS, "none"):
            errors.append(f"sections[{si}]: unknown mood {sec['mood']}")
        for ci, sc in enumerate(sec.get("scenes", [])):
            where = f"sections[{si}].scenes[{ci}]"
            sid = sc.get("id")
            if not sid or not re.fullmatch(r"[a-z0-9_]+", sid):
                errors.append(f"{where}: id must be lowercase letters/digits/underscore")
            elif sid in ids:
                errors.append(f"{where}: duplicate id {sid}")
            ids.add(sid)
            v = normalize_visual(sc)
            if not sc.get("narration", "").strip() and not sc.get("duration") and v.get("kind") not in ("footage", "dialogue"):
                errors.append(f"{where}: needs narration (or a duration for videos without voice-over)")
            v = normalize_visual(sc)
            kind = v.get("kind")
            if kind not in KINDS:
                errors.append(f"{where}: visual.kind must be one of {KINDS}")
            if kind == "photo" and not (v.get("query") or v.get("asset")):
                errors.append(f"{where}: photo needs query or asset")
            if kind == "motion" and v.get("component") not in SCENE_COMPONENTS:
                errors.append(f"{where}: unknown motion component {v.get('component')}")
            if kind == "dialogue":
                cast = script.get("cast", {})
                lines = sc.get("lines") or []
                if not lines:
                    errors.append(f"{where}: dialogue needs lines: [{{who, text}}]")
                for li, ln in enumerate(lines):
                    if not ln.get("text", "").strip():
                        errors.append(f"{where}.lines[{li}]: empty text")
                    if ln.get("who") not in cast:
                        errors.append(f"{where}.lines[{li}]: who '{ln.get('who')}' is not in the script's cast")
                    if ln.get("mood", "neutral") not in EXPRESSIONS:
                        errors.append(f"{where}.lines[{li}]: mood must be one of {tuple(EXPRESSIONS)}")
            if kind == "footage" and not (v.get("path") and v.get("ranges")):
                errors.append(f"{where}: footage needs a path and ranges (run `studio ingest` to create them)")
            if kind == "video" and not v.get("path"):
                errors.append(f"{where}: video needs a path to your footage")
            if kind == "parallax" and not v.get("asset"):
                errors.append(f"{where}: parallax needs an asset")
            for ref in _asset_refs(v) + ([v["asset"]] if v.get("asset") else []):
                if ref not in assets:
                    errors.append(f"{where}: unknown asset '{ref}'")
            if sc.get("host", "") not in ("", *HOST_MODES):
                errors.append(f"{where}: host must be one of {HOST_MODES}")
            if sc.get("expression", "neutral") not in EXPRESSIONS:
                errors.append(f"{where}: expression must be one of {tuple(EXPRESSIONS)}")
            if sc.get("prop") not in (None, "", *PROPS):
                errors.append(f"{where}: prop must be one of {PROPS}")
            for fx in sc.get("host_fx", []):
                if fx not in HOST_FX:
                    errors.append(f"{where}: host_fx {fx} not in {HOST_FX}")
            if sc.get("transition") and sc["transition"] not in TRANSITIONS:
                errors.append(f"{where}: transition must be one of {tuple(TRANSITIONS)}")
            look = sc.get("look") or v.get("look")
            if look and look not in LOOKS:
                errors.append(f"{where}: look must be one of {tuple(LOOKS)}")
            for ev in sc.get("sfx", []):
                if ev.get("type") not in (*audio.SFX, "tick"):
                    errors.append(f"{where}: sfx type {ev.get('type')} unknown")
            for ov in sc.get("overlays", []):
                if ov.get("component") not in OVERLAY_COMPONENTS:
                    errors.append(f"{where}: overlay component {ov.get('component')} unknown")
                if ov.get("layer", "front") not in ("front", "behind"):
                    errors.append(f"{where}: overlay layer must be 'front' or 'behind'")
                for ref in _asset_refs(ov.get("props", {})):
                    if ref not in assets:
                        errors.append(f"{where}: unknown asset '{ref}' in overlay")
        if not sec.get("scenes"):
            errors.append(f"sections[{si}] has no scenes")
    return errors


class Project:
    def __init__(self, root: Path, settings: Settings, log=print):
        self.root = root
        self.settings = settings
        self.log = log
        for d in ("svg", "images", "blender", "voice_jobs", "voice_inbox", "audio", "visuals/assets",
                  "work/scenes", "work/captions", "work/clips", "work/motion", "work/overlays", "work/host",
                  "work/blender", "work/fx", "shorts"):
            (root / d).mkdir(parents=True, exist_ok=True)
        self.credits_path = root / "visuals" / "credits.json"
        self._credits_lock = threading.Lock()
        self.style = styles.load(self.meta.get("style"))
        fmt = self.meta.get("format") or self.style.get("format", "16:9")
        if fmt not in FORMATS:
            raise ValueError(f"format must be one of {tuple(FORMATS)}")
        settings.width, settings.height = FORMATS[fmt]
        self.format = fmt
        if not os.environ.get("VOICE"):
            settings.voice = self.style["voice"].get("voice", settings.voice)
        if not os.environ.get("VOICE_STYLE"):
            settings.voice_style = self.style["voice"].get("style", settings.voice_style)

    @property
    def meta(self) -> dict:
        path = self.root / "project.json"
        return json.loads(path.read_text()) if path.exists() else {}

    @property
    def voice_mode(self) -> str:
        return self.meta.get("voice", "ai")

    @property
    def brand(self) -> dict:
        return self.meta.get("brand", {})

    @property
    def theme(self) -> dict:
        theme = dict(self.style.get("theme", {}))
        for key in ("bg", "fg", "accent", "muted", "danger", "fontHeading", "fontBody"):
            if self.brand.get(key):
                theme[key] = self.brand[key]
        return theme

    @property
    def accent(self) -> str:
        return self.theme.get("accent", "#f59e0b")

    def load_script(self) -> tuple[dict | None, list[str]]:
        path = self.root / "script.json"
        if not path.exists():
            return None, ["script.json does not exist yet"]
        try:
            script = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            return None, [f"script.json is not valid JSON: {exc}"]
        errors = validate_script(script)
        return (None if errors else script), errors

    def scenes(self, script: dict) -> list[Scene]:
        self.cast = script.get("cast", {})
        return [
            Scene(sc["id"], si, " ".join(ln["text"] for ln in sc["lines"]) if sc.get("lines") else sc.get("narration", ""),
                  normalize_visual(sc), sc)
            for si, sec in enumerate(script["sections"])
            for sc in sec["scenes"]
        ]

    def chunks(self, scenes: list[Scene]) -> list[Chunk]:
        groups: list[list[Scene] | Scene] = []
        for scene in scenes:
            if scene.kind == "dialogue":
                groups.append(scene)
                continue
            current = groups[-1] if groups and isinstance(groups[-1], list) else None
            if current and current[-1].section == scene.section and sum(s.words for s in current) + scene.words <= CHUNK_WORDS:
                current.append(scene)
            else:
                groups.append([scene])
        out, n = [], 0
        cast = getattr(self, "cast", {})
        for group in groups:
            if isinstance(group, Scene):
                for ln in group.raw["lines"]:
                    n += 1
                    member = cast.get(ln["who"], {})
                    voice = member.get("voice", self.settings.voice)
                    style = member.get("style", self.settings.voice_style) + (f"; {ln['direction']}" if ln.get("direction") else "")
                    who = re.sub(r"[^a-z0-9]+", "", ln["who"].lower())
                    out.append(Chunk(f"line_{n:02d}-{who}-{_hash(ln['text'], voice, style)}", [group], ln["text"], ln["who"], voice, style, ln))
                continue
            n += 1
            text = "\n\n".join(s.narration.strip() for s in group)
            out.append(Chunk(f"chunk_{n:02d}-{_hash(text, self.settings.voice, self.settings.voice_style)}", group))
        return out

    def audio_path(self, chunk: Chunk) -> Path:
        return self.root / "audio" / f"{chunk.id}.wav"

    def sync_voice(self, chunks: list[Chunk]) -> list[Chunk]:
        jobs, inbox = self.root / "voice_jobs", self.root / "voice_inbox"
        missing = []
        for chunk in chunks:
            if not self.audio_path(chunk).exists():
                dropped = [p for p in inbox.iterdir() if p.stem.startswith(chunk.id) and p.suffix.lower() in AUDIO_EXTS]
                if dropped:
                    to_wav(dropped[0], self.audio_path(chunk))
            if not self.audio_path(chunk).exists():
                missing.append(chunk)
        pending = {f"{c.id}.txt" for c in missing}
        for old in [*jobs.glob("chunk_*.txt"), *jobs.glob("line_*.txt")]:
            if old.name not in pending:
                old.unlink()
        for chunk in missing:
            (jobs / f"{chunk.id}.txt").write_text(chunk.text + "\n")
        how = (
            "Record yourself reading each pending file (phone voice memo or mic is fine), in a quiet room, "
            "and save each recording into `voice_inbox/` named after the job"
            if self.voice_mode == "own" else
            "Generate each pending file in Google AI Studio (speech generation) with the voice and style above, "
            "download the audio and save it into `voice_inbox/` named after the job"
        )
        (jobs / "INSTRUCTIONS.md").write_text(
            "# Voice jobs\n\n"
            + ("" if self.voice_mode == "own" else f"Voice: **{self.settings.voice}**  \nStyle instruction: _{self.settings.voice_style}_\n\n")
            + f"{how}, e.g. `chunk_01-abcd1234.wav` (mp3/m4a/ogg also work).\n\n"
            + ("Pending:\n\n" + "\n".join(
                f"- {c.id}.txt" + (f"  (speaker {c.who}: voice **{c.voice}**, style _{c.style}_)" if c.who else "")
                for c in missing) if missing else "All chunks voiced.")
            + "\n"
        )
        return missing

    def generate_voice(self, chunks: list[Chunk], script: dict | None = None) -> None:
        api = ApiVoice(self.settings.voice, self.settings.voice_style, self.settings.tts_model)
        self.log(f"Generating {len(chunks)} voice chunk(s) with the Gemini API ({self.settings.tts_model}, voice {self.settings.voice})...")

        def job(chunk: Chunk) -> None:
            for attempt in range(2):
                api.speech(chunk.text, self.audio_path(chunk), chunk.voice, chunk.style)
                if not tr.available():
                    break
                getattr(self, "_aligned", {}).pop(chunk.id, None)
                aligned = self.chunk_words(chunk, script)
                if not aligned or not aligned[1]["missing"] or attempt == 1:
                    break
                self.log(f"  {chunk.id}: voice skipped or misread {aligned[1]['missing'][:2]}; regenerating")
                self.audio_path(chunk).unlink(missing_ok=True)
            self.log(f"  voiced {chunk.id}")

        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(job, chunks))
        except QuotaExhausted:
            self.log("All Gemini API keys are out of quota; finish the remaining chunks in the browser (see voice_jobs/).")

    def _credits(self) -> dict:
        return json.loads(self.credits_path.read_text()) if self.credits_path.exists() else {}

    def _credit(self, file: Path, info: dict) -> None:
        with self._credits_lock:
            credits = self._credits()
            credits[file.name] = info
            self.credits_path.write_text(json.dumps(credits, indent=2))

    def _override(self, name: str) -> Path | None:
        for p in (self.root / "images").glob(f"{name}.*"):
            if p.suffix.lower() in IMAGE_EXTS:
                return p
        return None

    def resolve_assets(self, script: dict, fetcher: PhotoFetcher, report: Report) -> dict[str, Path]:
        specs = script.get("assets", {})
        out: dict[str, Path] = {}

        def fetch(name: str) -> None:
            spec = specs[name]
            override = self._override(name)
            if override:
                out[name] = override
                return
            if "path" in spec:
                p = self.root / spec["path"]
                if p.exists():
                    out[name] = p
                else:
                    report.asset_errors.append({"asset": name, "error": f"file not found: {spec['path']}"})
                return
            if "cutout_of" in spec:
                return
            dest = self.root / "visuals" / "assets" / f"{name}-{_hash(spec)}.jpg"
            if not dest.exists():
                try:
                    if "file" in spec:
                        info = fetcher.commons_file(spec["file"], dest)
                    else:
                        info = fetcher.photo(spec["query"], dest, [spec["source"]] if spec.get("source") else self.style["photo_sources"])
                    self._credit(dest, info)
                    self.log(f"  asset {name}")
                except NoPhotoFound as exc:
                    report.asset_errors.append({"asset": name, "error": f"nothing found for {exc}"})
                    return
                except Exception as exc:
                    report.asset_errors.append({"asset": name, "error": f"download failed: {str(exc)[:200]}"})
                    return
            out[name] = dest

        with ThreadPoolExecutor(max_workers=self.settings.workers) as pool:
            list(pool.map(fetch, [n for n in specs if "cutout_of" not in specs[n]]))
        for name, spec in specs.items():
            if "cutout_of" in spec and spec["cutout_of"] in out:
                dest = self.root / "visuals" / "assets" / f"{name}-{_hash(spec, out[spec['cutout_of']].name)}.png"
                if not dest.exists():
                    try:
                        cutout(out[spec["cutout_of"]], dest)
                    except EngineError as exc:
                        report.asset_errors.append({"asset": name, "error": str(exc)})
                        continue
                out[name] = dest
        return out

    def _rel(self, p: Path) -> str:
        return str(p.resolve().relative_to(self.root.resolve()))

    def substitute(self, value, assets: dict[str, Path]):
        if isinstance(value, str) and value.startswith("asset:"):
            return self._rel(assets[value[6:]])
        if isinstance(value, dict):
            return {k: self.substitute(v, assets) for k, v in value.items()}
        if isinstance(value, list):
            return [self.substitute(v, assets) for v in value]
        return value

    def stills(self, scenes: list[Scene], assets: dict[str, Path], fetcher: PhotoFetcher, report: Report) -> dict[str, Path]:
        W, H = self.settings.width * 2, self.settings.height * 2
        result: dict[str, Path] = {}

        def job(scene: Scene) -> None:
            v = scene.visual
            override = self._override(scene.id)
            if override:
                result[scene.id] = override
                return
            if scene.kind in ("svg", "draw", "chalk"):
                svg = self.root / "svg" / f"{scene.id}.svg"
                if not svg.exists():
                    report.missing_svgs.append({"id": scene.id, "kind": scene.kind, "brief": v.get("svg_brief", ""), "path": str(svg)})
                    return
                out = self.root / "visuals" / f"{scene.id}-{_hash(svg.read_text())}.png"
                if not out.exists():
                    try:
                        rasterize_svg(svg, out, W, H)
                    except RuntimeError as exc:
                        report.broken_svgs.append({"id": scene.id, "error": str(exc), "path": str(svg)})
                        return
                result[scene.id] = out
            elif scene.kind == "blender":
                script = self.root / (v.get("script") or f"blender/{scene.id}.py")
                if not script.exists():
                    report.missing_blender.append({"id": scene.id, "brief": v.get("brief", ""), "path": str(script)})
            elif scene.kind == "dialogue":
                if v.get("set", "living") not in dlg.available_sets():
                    report.asset_errors.append({"asset": scene.id, "error": f"set '{v.get('set')}' not found; available: {dlg.available_sets()}"})
                for who in {ln["who"] for ln in scene.raw["lines"]}:
                    char = getattr(self, "cast", {}).get(who, {}).get("character", who)
                    try:
                        find_character(char, [self.root / "characters"])
                    except FileNotFoundError as exc:
                        report.asset_errors.append({"asset": who, "error": f"{exc}. Create it with `studio character new {char} --project <slug>`"})
            elif scene.kind in ("video", "footage"):
                p = self.root / v.get("path", "")
                if not p.exists():
                    report.asset_errors.append({"asset": scene.id, "error": f"footage not found: {v.get('path')}"})
            elif scene.kind == "image":
                p = self.root / v.get("path", "")
                if p.exists():
                    result[scene.id] = p
                else:
                    report.asset_errors.append({"asset": scene.id, "error": f"image not found: {v.get('path')}"})
            elif scene.kind in ("photo", "parallax"):
                if v.get("asset"):
                    if v["asset"] in assets:
                        result[scene.id] = assets[v["asset"]]
                    return
                out = self.root / "visuals" / f"{scene.id}-{_hash(v.get('query'), v.get('source'))}.jpg"
                if not out.exists():
                    try:
                        sources = [v["source"]] if v.get("source") else self.style["photo_sources"]
                        self._credit(out, fetcher.photo(v["query"], out, sources))
                        self.log(f"  photo {scene.id}: {v['query']}")
                    except NoPhotoFound:
                        report.photo_misses.append({"id": scene.id, "query": v.get("query")})
                        return
                result[scene.id] = out

        with ThreadPoolExecutor(max_workers=self.settings.workers) as pool:
            list(pool.map(job, scenes))
        return result

    def check(self):
        report = Report()
        script, errors = self.load_script()
        if errors:
            report.script_errors = errors
            return report, None, [], {}, {}
        if not self.settings.pexels_api_key and "pexels" in self.style["photo_sources"]:
            self.log("PEXELS_API_KEY not set; using Openverse and Wikimedia Commons")
        fetcher = PhotoFetcher(self.settings, {v["id"] for v in self._credits().values()})
        scenes = self.scenes(script)
        assets = self.resolve_assets(script, fetcher, report)
        stills = self.stills(scenes, assets, fetcher, report)
        if self.voice_mode == "footage":
            chunks = []
        elif self.voice_mode == "none":
            chunks = []
            for sc in scenes:
                if not sc.raw.get("duration"):
                    report.script_errors.append(f"{sc.id}: voice is 'none', so every scene needs a duration in seconds")
        else:
            chunks = self.chunks(scenes)
        report.missing_voice = [c.id for c in self.sync_voice(chunks)] if chunks else []
        if report.missing_voice and self.voice_mode == "ai" and api_keys():
            self.generate_voice([c for c in chunks if c.id in report.missing_voice], script)
            report.missing_voice = [c.id for c in self.sync_voice(chunks)]
        if tr.available() and self.meta.get("word_timing", True) and chunks:
            for c in chunks:
                if c.id in report.missing_voice:
                    continue
                aligned = self.chunk_words(c, script)
                if aligned and aligned[1]["missing"]:
                    report.voice_issues.append({"chunk": c.id, "problems": aligned[1]["missing"],
                                                "action": "if a word was skipped or misread, regenerate this chunk"})
        words = sum(s.words for s in scenes)
        kinds: dict[str, int] = {}
        for s in scenes:
            key = s.visual.get("component", s.kind) if s.kind == "motion" else s.kind
            kinds[key] = kinds.get(key, 0) + 1
        report.stats = {
            "title": script["title"], "style": self.style["name"], "sections": len(script["sections"]),
            "scenes": len(scenes), "words": words, "estimated_minutes": round(words / self.style.get("wpm", 150), 1),
            "voice_chunks": len(chunks), "voiced": len(chunks) - len(report.missing_voice), "visuals": kinds,
        }
        return report, script, chunks, stills, assets

    def vocabulary(self, script: dict | None = None) -> list[str]:
        return list(dict.fromkeys(self.meta.get("vocabulary", []) + (script or {}).get("vocabulary", [])))

    def chunk_words(self, chunk: Chunk, script: dict | None = None) -> tuple[list, dict] | None:
        if not self.meta.get("word_timing", True) or not tr.available():
            return None
        cache = getattr(self, "_aligned", {})
        self._aligned = cache
        if chunk.id in cache:
            return cache[chunk.id]
        audio_file = self.audio_path(chunk)
        vocab = self.vocabulary(script)
        heard = tr.transcribe(audio_file, self.root / "work" / "transcripts", self.meta.get("language", "auto"), ", ".join(vocab))
        heard = tr.apply_vocabulary(heard, vocab)
        cache[chunk.id] = tr.align(chunk.text, heard, audio_duration(audio_file))
        return cache[chunk.id]

    def timings(self, chunk: Chunk, script: dict | None = None) -> list[tuple[float, float]]:
        audio_file = self.audio_path(chunk)
        total = audio_duration(audio_file)
        aligned = self.chunk_words(chunk, script)
        if aligned and aligned[0]:
            words = aligned[0]
            counts = [len(tr._split(sc.narration)) for sc in chunk.scenes]
            bounds, idx = [0.0], 0
            for c in counts[:-1]:
                idx += c
                if 0 < idx < len(words):
                    bounds.append(round((words[idx - 1].end + words[idx].start) / 2, 3))
                else:
                    bounds.append(bounds[-1])
            bounds.append(total)
            return list(zip(bounds[:-1], bounds[1:]))
        words = [s.words for s in chunk.scenes]
        pauses = silences(audio_file)
        bounds, acc = [0.0], 0
        for w in words[:-1]:
            acc += w
            estimate = total * acc / sum(words)
            near = [p for p in pauses if abs(p - estimate) <= 2.0 and p > bounds[-1] + 1.5]
            bounds.append(min(near, key=lambda p: abs(p - estimate)) if near else max(estimate, bounds[-1] + 1.5))
        bounds.append(total)
        return list(zip(bounds[:-1], bounds[1:]))

    def host_settings(self, index: int, total: int, scene: Scene) -> tuple[str, tuple[str, ...]]:
        if self.meta.get("host", self.style.get("host")) in (None, "none") or scene.kind == "dialogue":
            return "none", ()
        hd = self.style["host_defaults"]
        raw = scene.raw
        if raw.get("host"):
            mode = raw["host"]
        elif index == 0:
            mode = hd.get("first", "full")
        elif index == total - 1:
            mode = hd.get("last", "full")
        else:
            mode = hd.get("default", "corner")
        fx = list(raw.get("host_fx", []))
        if index == 0 and not raw.get("host_fx"):
            fx += hd.get("first_fx", [])
        if index == total - 1 and not raw.get("host_fx"):
            fx += hd.get("last_fx", [])
        return mode, tuple(fx)

    def build(self, script: dict, chunks: list[Chunk], stills: dict[str, Path], assets: dict[str, Path],
              music_override: Path | None = None) -> Path:
        s, style = self.settings, self.style
        work = self.root / "work"
        character = self.meta.get("host", style.get("host", "professor")) or "none"
        char_svg = CHARACTERS / f"{character}.svg"
        char_key = _hash(char_svg.read_text()) if character != "none" and char_svg.exists() else "none"
        theme = self.theme

        plan = []
        if self.voice_mode == "footage":
            for path in {sc.visual["path"] for sc in self.scenes(script) if sc.kind == "footage"}:
                if not (self.root / "work" / "ingest" / f"{Path(path).stem}.json").exists():
                    self.log(f"Transcribing {path}...")
                    ing.ingest(self.root, path, self.vocabulary(script), self.meta.get("language", "auto"))
            for scene in self.scenes(script):
                v = scene.visual
                if scene.kind == "footage":
                    dur = sum(b - a for a, b in v["ranges"])
                    words = ing.words_in_ranges(self.root, v["path"], v["ranges"])
                else:
                    dur, words = float(scene.raw.get("duration", 3.0)), None
                _, frames = render.scene_duration(dur, s.fps)
                plan.append({"scene": scene, "chunk": None, "start": 0.0, "end": dur, "frames": frames, "words": words})
        if self.voice_mode == "none":
            for scene in self.scenes(script):
                dur = float(scene.raw["duration"])
                _, frames = render.scene_duration(dur, s.fps)
                plan.append({"scene": scene, "chunk": None, "start": 0.0, "end": dur, "frames": frames, "words": None})
        done_dialogue: set[str] = set()
        for chunk in chunks:
            if chunk.who is not None:
                scene = chunk.scenes[0]
                if scene.id in done_dialogue:
                    continue
                done_dialogue.add(scene.id)
                parts, words, t = [], [], 0.25
                for lc in [c for c in chunks if c.who is not None and c.scenes[0].id == scene.id]:
                    dur = audio_duration(self.audio_path(lc))
                    parts.append({"chunk": lc, "start": t, "end": t + dur})
                    aligned = self.chunk_words(lc, script)
                    if aligned and aligned[0]:
                        words += [(w.text, round(w.start + t, 3), round(w.end + t, 3)) for w in aligned[0]]
                    t += dur + LINE_GAP
                total = t + 0.2
                _, frames = render.scene_duration(total, s.fps)
                plan.append({"scene": scene, "chunk": None, "start": 0.0, "end": total, "frames": frames,
                             "words": words or None, "dialogue": parts})
                continue
            spans = self.timings(chunk, script)
            aligned = self.chunk_words(chunk, script)
            offset = 0
            for i, (scene, (start, end)) in enumerate(zip(chunk.scenes, spans)):
                n_words = len(tr._split(scene.narration))
                scene_words = None
                if aligned and aligned[0]:
                    scene_words = [(w.text, max(0.0, w.start - start), max(0.0, w.end - start)) for w in aligned[0][offset : offset + n_words]]
                offset += n_words
                gap = CHUNK_GAP if i == len(chunk.scenes) - 1 else 0.0
                duration, frames = render.scene_duration(end - start + gap, s.fps)
                plan.append({"scene": scene, "chunk": chunk, "start": start, "end": end, "frames": frames, "words": scene_words})
        sections_seen: set[int] = set()
        for k, p in enumerate(plan):
            sc = p["scene"]
            first_in_section = sc.section not in sections_seen
            sections_seen.add(sc.section)
            p["first_in_section"] = first_in_section
            if k == 0:
                p["transition"] = "cut"
            else:
                p["transition"] = sc.raw.get("transition") or (
                    style["transitions"].get("section", "fade") if first_in_section else style["transitions"].get("default", "cut"))
        for k, p in enumerate(plan):
            nxt = plan[k + 1]["transition"] if k + 1 < len(plan) else "cut"
            p["ext"] = max(1, round(transition(nxt)[2] * s.fps)) if k + 1 < len(plan) else 0
            p["total"] = p["frames"] + p["ext"]
            p["mode"], p["fx"] = self.host_settings(k, len(plan), p["scene"]) if char_key != "none" else ("none", ())

        def word_time(p: dict, word: str, occurrence: int = 1) -> float | None:
            target = tr._norm(word)
            seen = 0
            for text, a, _b in p.get("words") or []:
                if tr._norm(text) == target or (len(target) > 3 and tr._norm(text).startswith(target)):
                    seen += 1
                    if seen == occurrence:
                        return a
            if p.get("words") is None:
                words = tr._split(p["scene"].narration)
                for k, w in enumerate(words):
                    if tr._norm(w) == target:
                        return (p["end"] - p["start"]) * k / max(1, len(words))
            return None

        for p in plan:
            raw = p["scene"].raw
            for coll in ("sfx", "punch"):
                for ev in raw.get(coll, []):
                    if "at_word" in ev:
                        t = word_time(p, ev["at_word"], int(ev.get("occurrence", 1)))
                        if t is not None:
                            ev["at"] = round(t + float(ev.get("offset", 0)), 3)
            for ov in raw.get("overlays", []):
                if "at_word" in ov:
                    t = word_time(p, ov["at_word"], int(ov.get("occurrence", 1)))
                    if t is not None:
                        ov.setdefault("props", {})["delaySec"] = round(t + float(ov.get("offset", 0)), 3)

        motion_jobs, blender_jobs = [], []
        mver = motion_version()
        for k, p in enumerate(plan):
            sc, v = p["scene"], p["scene"].visual
            p["video"] = None
            on_board = p["mode"] in ("full", "board", "desk") and not render.is_landscape(s)
            vw, vh = (1920, 1080) if on_board else (s.width, s.height)
            p["visual_size"] = (vw, vh)
            if sc.kind in ("motion", "draw", "chalk", "parallax"):
                if sc.kind == "motion":
                    component, props = v["component"], self.substitute(v.get("props", {}), assets)
                    if component in OVERLAY_COMPONENTS:
                        props = {**props, "asScene": True}
                elif sc.kind in ("draw", "chalk"):
                    component = "DrawSVG" if sc.kind == "draw" else "ChalkBoard"
                    props = {"svg": (self.root / "svg" / f"{sc.id}.svg").read_text(), "title": v.get("title")}
                else:
                    fg_name = f"{v['asset']}__cutout"
                    fg = self.root / "visuals" / "assets" / f"{fg_name}-{_hash(assets[v['asset']].name)}.png"
                    if not fg.exists():
                        try:
                            cutout(assets[v["asset"]], fg)
                        except EngineError as exc:
                            self.log(f"  parallax {sc.id}: {exc}; using a regular photo move instead")
                            continue
                    component = "Parallax"
                    props = {"image": self._rel(assets[v["asset"]]), "foreground": self._rel(fg), "motion": v.get("motion", "push")}
                key = _hash(component, props, p["total"], theme, mver, vw, vh)
                out = work / "motion" / f"{sc.id}-{key}.mp4"
                p["video"] = out
                if not out.exists():
                    motion_jobs.append({"component": component, "props": props, "theme": theme, "frames": p["total"],
                                        "width": vw, "height": vh, "out": str(out.resolve())})
            elif sc.kind == "blender":
                script_path = self.root / (v.get("script") or f"blender/{sc.id}.py")
                out = work / "blender" / f"{sc.id}-{_hash(script_path.read_text(), p['total'], blender_version(), vw, vh)}.mp4"
                p["video"] = out
                if not out.exists():
                    blender_jobs.append((script_path, out, p["total"], int(v.get("samples", 32)), vw, vh))
            if sc.kind == "dialogue":
                cast = getattr(self, "cast", {})
                chars = {who: cast.get(who, {}).get("character", who) for who in {ln["who"] for ln in sc.raw["lines"]}}
                search = [self.root / "characters"]
                char_keys = {w: find_character(c, search).read_text() for w, c in chars.items()}
                lines = [dlg.Line(pt["chunk"].who, self.audio_path(pt["chunk"]), int(pt["start"] * s.fps), int(pt["end"] * s.fps),
                                  pt["chunk"].line.get("mood", "neutral"), pt["chunk"].line.get("shot")) for pt in p["dialogue"]]
                order = v.get("order") or list(dict.fromkeys(ln["who"] for ln in sc.raw["lines"]))
                dkey = _hash([(ln.who, str(ln.audio), ln.start, ln.end, ln.mood, ln.shot) for ln in lines], v, char_keys,
                             p["total"], vw, vh, code_version(), order)
                (work / "dialogue").mkdir(exist_ok=True)
                out = work / "dialogue" / f"{sc.id}-{dkey}.mp4"
                p["video"] = out
                if not out.exists():
                    self.log(f"Rendering dialogue {sc.id} ({len(lines)} lines, set {v.get('set', 'living')})...")
                    dlg.render_dialogue(chars, search, lines, v.get("set", "living"), p["total"], s.fps, (vw, vh), out,
                                        v.get("camera", "auto"), order)
            if sc.kind == "footage":
                src_path = self.root / v["path"]
                info = ing.probe(src_path)
                ranges = v["ranges"]
                face = ing.face_center(src_path, ranges[0][0], ranges[-1][1]) if v.get("reframe", True) else None
                needs_matte = bool(v.get("matte")) or any(o.get("layer") == "behind" for o in sc.raw.get("overlays", []))
                fkey = _hash(str(src_path), src_path.stat().st_mtime, ranges, p["total"], vw, vh, face, needs_matte)
                (work / "footage").mkdir(exist_ok=True)
                out = work / "footage" / f"{sc.id}-{fkey}.mp4"
                p["video"] = out
                p["narration_audio"] = work / "footage" / f"{sc.id}-{fkey}.wav"
                p["matte"] = (work / "footage" / f"{sc.id}-{fkey}.matte.mp4") if needs_matte else None
                if not out.exists() or not p["narration_audio"].exists() or (p["matte"] and not p["matte"].exists()):
                    render.cut_footage(src_path, ranges, out, p["narration_audio"], vw, vh, s.fps,
                                       (info["width"], info["height"]), face, p["total"] / s.fps, p["frames"] / s.fps,
                                       ing.person_matte(src_path) if needs_matte else None, p["matte"])
                if face:
                    sw, sh = info["width"], info["height"]
                    if sw / sh > vw / vh:
                        scaled = sw * vh / sh
                        off = max(0, min(scaled - vw, face[0] * scaled - vw / 2))
                        fxy = ((face[0] * scaled - off) / vw, face[1])
                    else:
                        scaled = sh * vw / sw
                        off = max(0, min(scaled - vh, face[1] * scaled - vh / 2))
                        fxy = (face[0], (face[1] * scaled - off) / vh)
                    for pu in sc.raw.get("punch", []):
                        pu.setdefault("x", round(fxy[0], 3))
                        pu.setdefault("y", round(fxy[1], 3))
            if sc.kind == "video":
                src_path = self.root / v["path"]
                fkey = _hash(str(src_path), src_path.stat().st_mtime, v, p["total"], vw, vh)
                out = work / "footage" / f"{sc.id}-{fkey}.mp4"
                p["video"] = out
                p["footage_audio"] = (work / "footage" / f"{sc.id}-{fkey}.wav") if v.get("audio", "mute") != "mute" else None
                if not out.exists():
                    (work / "footage").mkdir(exist_ok=True)
                    render.prepare_footage(src_path, out, p["total"] / s.fps, vw, vh, s.fps, float(v.get("start", 0)),
                                           float(v.get("speed", 1)), v.get("fit", "cover"), p["footage_audio"],
                                           p["frames"] / s.fps, float(v.get("volume", 1.0)))
            p["overlays"], p["behind"] = [], []
            overlays = list(sc.raw.get("overlays", []))
            if style.get("chapter_titles") and p["first_in_section"] and k > 0:
                overlays.append({"component": "ChapterTitle", "props": {"number": sc.section + 1, "title": script["sections"][sc.section]["heading"]}})
            for j, ov in enumerate(overlays):
                props = self.substitute(ov.get("props", {}), assets)
                key = _hash(ov["component"], props, p["total"], theme, mver, s.width, s.height)
                out = work / "overlays" / f"{sc.id}-{j}-{key}.mov"
                p["behind" if ov.get("layer") == "behind" else "overlays"].append(out)
                if not out.exists():
                    motion_jobs.append({"component": ov["component"], "props": props, "theme": theme, "frames": p["total"],
                                        "width": s.width, "height": s.height, "out": str(out.resolve()), "transparent": True})
            p["overlay_specs"] = overlays

        failures = render_motion(motion_jobs, self.root, work, self.log)
        if failures:
            raise EngineError("Motion render failed:\n" + json.dumps(failures, indent=2)[:4000])
        for script_path, out, frames, samples, bw, bh in blender_jobs:
            self.log(f"Rendering 3D scene {script_path.name} ({frames} frames)...")
            render_blender(script_path, out, frames, s.fps, samples, bw, bh)

        cver = code_version()

        def job(k: int) -> tuple[Path, Path]:
            p = plan[k]
            sc = p["scene"]
            mode = p["mode"]
            photographic = sc.kind in ("photo", "image", "parallax")
            look = sc.raw.get("look") or sc.visual.get("look") or (style.get("look", "none") if photographic else "none")
            key = _hash(p["chunk"].id if p["chunk"] else [pt["chunk"].id for pt in p.get("dialogue") or []] or sc.raw.get("caption"), round(p["start"], 3), round(p["end"], 3), str(p["video"] or stills.get(sc.id)),
                        k % 4, s.caption_font, s.video_encoder, p["total"], s.width, s.height, cver, sc.narration, mode, p["fx"], char_key, look,
                        [str(o) for o in p["overlays"] + p["behind"]], style["captions"], sc.raw.get("expression"),
                        sc.raw.get("prop"), sc.raw.get("punch"), sc.raw.get("handheld"), p.get("words"), str(p.get("matte")))
            scene_audio = work / "scenes" / f"{sc.id}-{key}.wav"
            clip = work / "clips" / f"{sc.id}-{key}.mp4"
            if not scene_audio.exists():
                if p.get("dialogue"):
                    dlg.dialogue_audio([(self.audio_path(pt["chunk"]), pt["start"]) for pt in p["dialogue"]], scene_audio,
                                       p["frames"] / s.fps)
                elif p.get("narration_audio"):
                    render.run(["ffmpeg", "-y", "-v", "error", "-i", str(p["narration_audio"]), "-af",
                                f"apad=whole_dur={p['frames'] / s.fps:.4f}", "-t", f"{p['frames'] / s.fps:.4f}",
                                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(scene_audio)])
                elif p["chunk"] is None:
                    render.silence(scene_audio, p["frames"] / s.fps)
                else:
                    render.slice_audio(self.audio_path(p["chunk"]), p["start"], p["end"], scene_audio, p["frames"] / s.fps)
            if not clip.exists():
                host_clip = None
                if mode != "none":
                    host_clip = work / "host" / f"{sc.id}-{key}.mov"
                    if not host_clip.exists():
                        render_host_clip(character, render.host_height(mode, s), scene_audio, p["total"], s.fps, host_clip,
                                         seed=k, expression=sc.raw.get("expression", "neutral"), prop=sc.raw.get("prop"),
                                         fx=p["fx"])
                caps = render.caption_layers(sc.raw.get("caption", sc.narration) if p["chunk"] is None and not p.get("words") else sc.narration, p["end"] - p["start"], work / "captions", f"{sc.id}-{key}",
                                             s, style["captions"], self.accent, render.layout(mode, s).wrap, p.get("words"))
                bg = p["video"] or stills[sc.id]
                render.compose_scene(render.SceneLayers(
                    background=bg, background_is_video=p["video"] is not None, frames=p["total"], index=k, look=look,
                    host_mode=mode, host_clip=host_clip, host_fx=p["fx"], pop_hold=float(sc.raw.get("pop_hold", 3.5)),
                    overlays=p["overlays"], behind=p["behind"], punches=sc.raw.get("punch", []),
                    handheld=float(sc.raw.get("handheld", 0) or 0), visual_size=p["visual_size"], matte=p.get("matte"),
                    caption_y=(f"{int(s.height * 0.8)}-h/2" if sc.kind == "dialogue" and not render.is_landscape(s) else None),
                    captions=caps,
                ), clip, s)
                self.log(f"  rendered {sc.id} ({p['frames'] / s.fps:.1f}s, {sc.kind}, host {mode})")
            return clip, scene_audio

        self.log(f"Composing {len(plan)} scenes...")
        with ThreadPoolExecutor(max_workers=max(1, s.workers // 2)) as pool:
            results = list(pool.map(job, range(len(plan))))

        t, starts = 0.0, []
        for p in plan:
            starts.append(t)
            t += p["frames"] / s.fps
        total = t
        fx_paths = self._fx_tracks(script, plan, starts, work)
        music = self._music_track(script, plan, starts, work, music_override)

        srt, chapters = [], []
        for p, st in zip(plan, starts):
            if p["first_in_section"]:
                chapters.append((st, script["sections"][p["scene"].section]["heading"]))
            for a, b, text in render.caption_chunks(p["scene"].narration, p["end"] - p["start"], words=p.get("words")):
                srt.append(f"{len(srt) + 1}\n{render.srt_time(st + a)} --> {render.srt_time(st + b)}\n{text}\n")
        (self.root / "captions.srt").write_text("\n".join(srt))
        (work / "timeline.json").write_text(json.dumps(
            [{"id": p["scene"].id, "start": round(st, 3), "end": round(st + p["frames"] / s.fps, 3), "section": p["scene"].section}
             for p, st in zip(plan, starts)], indent=2))

        narration = work / "narration.wav"
        render.concat_wavs([r[1] for r in results], narration, work)
        fx_track = work / "fx.wav"
        render.concat_wavs(fx_paths, fx_track, work)
        mixed = work / "mix.wav"
        mvol = float(style["music"].get("volume", 0.22))
        render.mix_audio(narration, fx_track, music[0] if music else None, mixed, mvol, music[1] if music else False)

        final = self.root / "final.mp4"
        self.log("Assembling final video with transitions...")
        progress = ([c[0] for c in chapters], self.accent) if style.get("progress_bar") else None
        logo = self.root / self.brand["logo"] if self.brand.get("logo") and self.brand.get("watermark") else None
        render.assemble_video([r[0] for r in results], [p["frames"] for p in plan],
                              [p["transition"] for p in plan], mixed, final, s, work, progress,
                              watermark=(logo, self.brand.get("watermark")) if logo and logo.exists() else None)
        self._publish_files(script, chapters)
        self.thumbnail(script, stills, assets)
        self.log(f"Done: {final} ({render.chapter_time(total)})")
        return final

    def _fx_tracks(self, script: dict, plan: list[dict], starts: list[float], work: Path) -> list[Path]:
        style = self.style
        fps = self.settings.fps
        events: list[tuple[float, dict]] = []
        for p, st in zip(plan, starts):
            sc = p["scene"]
            dur = p["frames"] / fps
            evs = list(sc.raw.get("sfx", []))
            if style.get("auto_sfx", True):
                if p["transition"] in TRANSITION_SFX:
                    evs.append({"type": TRANSITION_SFX[p["transition"]], "at": 0.0, "gain": -3})
                comps = [sc.visual.get("component")] + [o["component"] for o in p["overlay_specs"]]
                for c in comps:
                    for ev in AUTO_SFX.get(c or "", []):
                        e = dict(ev)
                        if "at_frac" in e:
                            e["at"] = e.pop("at_frac") * dur
                        evs.append(e)
            for ev in evs:
                lead = audio.LEAD_IN.get(ev["type"], 0.0) if ev.get("lead", True) else 0.0
                events.append((st + float(ev.get("at", 0.0)) - lead, ev, st + dur))
        out = []
        for k, (p, st) in enumerate(zip(plan, starts)):
            dur = p["frames"] / fps
            sec = script["sections"][p["scene"].section]
            amb = p["scene"].raw.get("ambience") or sec.get("ambience") or style.get("ambience")
            local = []
            for abs_start, ev, scene_end in events:
                if ev["type"] == "tick":
                    if st <= abs_start < st + dur:
                        local.append({**ev, "at": abs_start - st})
                    continue
                if abs_start < st + dur and abs_start + 3.5 > st:
                    local.append({**ev, "at": abs_start - st})
            silence = 1.2 if k + 1 < len(plan) and plan[k + 1]["scene"].raw.get("silence_before") else 0.0
            extra = p.get("footage_audio")
            key = _hash(dur, local, amb, silence, code_version(), str(extra))
            path = work / "fx" / f"{p['scene'].id}-{key}.wav"
            if not path.exists():
                track = audio.scene_fx(dur, local, amb, silence, seed=k)
                if extra and extra.exists():
                    clip = audio.read_wav(extra)[: len(track)]
                    track[: len(clip)] += clip
                audio.write_wav(path, track)
            out.append(path)
        return out

    def _music_track(self, script: dict, plan: list[dict], starts: list[float], work: Path,
                     override: Path | None) -> tuple[Path, bool] | None:
        style = self.style
        file = override or (self.root / style["music"]["file"] if style["music"].get("file") else None)
        if file:
            return Path(file), True
        default = style["music"].get("default_mood", "none")
        fps = self.settings.fps
        segments: list[tuple[str, float, list[float]]] = []
        for p, st in zip(plan, starts):
            sec = script["sections"][p["scene"].section]
            mood = sec.get("mood") or default
            dur = p["frames"] / fps
            if segments and segments[-1][0] == mood and not p["first_in_section"]:
                segments[-1] = (mood, segments[-1][1] + dur, segments[-1][2])
            else:
                segments.append((mood, dur, []))
            if p["scene"].raw.get("silence_before"):
                seg_start = sum(x[1] for x in segments[:-1])
                segments[-1][2].append(st - seg_start)
        if all(m in ("none", None) for m, _, _ in segments):
            return None
        paths = []
        for i, (mood, dur, mutes) in enumerate(segments):
            key = _hash(mood, round(dur, 3), mutes)
            path = work / "fx" / f"music-{i:02d}-{key}.wav"
            if not path.exists():
                bed = audio.music_bed(mood, dur, seed=i)
                n = len(bed)
                for m in mutes:
                    a, b = int(max(0, m - 1.2) * audio.SR), int(m * audio.SR)
                    bed[a:b] *= np.linspace(1, 0, max(1, b - a))[:, None]
                    bed[b : min(n, b + int(1.5 * audio.SR))] *= 0
                audio.write_wav(path, bed)
            paths.append(path)
        music = work / "music.wav"
        render.concat_wavs(paths, music, work)
        return music, False

    def _publish_files(self, script: dict, chapters: list[tuple[float, str]]) -> None:
        credits = self._credits()
        lines = [script["description"].strip(), ""]
        if len(chapters) >= 3:
            lines += ["Chapters:"] + [f"{render.chapter_time(t)} {h}" for t, h in chapters] + [""]
        required = sorted({c["credit"] for c in credits.values() if c.get("attribution_required")})
        if required:
            lines += ["Image credits:"] + required + [""]
        if any(c["id"].startswith("pexels:") for c in credits.values()):
            lines += ["Stock photos from Pexels.", ""]
        if any(c["id"].startswith("commons:") for c in credits.values()):
            lines += ["Archive images via Wikimedia Commons.", ""]
        (self.root / "description.txt").write_text("\n".join(lines))
        (self.root / "metadata.json").write_text(json.dumps(
            {"title": script["title"], "tags": script["tags"],
             "chapters": [{"start": round(t, 2), "title": h} for t, h in chapters]},
            indent=2, ensure_ascii=False,
        ))

    def thumbnail(self, script: dict, stills: dict[str, Path], assets: dict[str, Path]) -> None:
        spec = script.get("thumbnail", {})
        text = spec.get("text") or script.get("thumbnail_text") or script["title"]
        out = self.root / "thumbnail.jpg"
        bg = self._override("thumbnail")
        if not bg and spec.get("asset") in assets:
            bg = assets[spec["asset"]]
        query = spec.get("query") or script.get("thumbnail_query")
        if not bg and query:
            dest = self.root / "visuals" / f"thumbnail-{_hash(query)}.jpg"
            if not dest.exists():
                try:
                    fetcher = PhotoFetcher(self.settings, {v["id"] for v in self._credits().values()})
                    self._credit(dest, fetcher.photo(query, dest, self.style["photo_sources"]))
                except NoPhotoFound:
                    dest = None
            bg = dest
        bg = bg or next(iter(stills.values()), None)
        if bg is None:
            return
        host_png = None
        character = self.meta.get("host", self.style.get("host", "professor"))
        if character not in (None, "none") and spec.get("host", True):
            rig = Rig(character, 1000)
            eyes, brows, mouth = EXPRESSIONS.get(spec.get("expression", "shocked"), EXPRESSIONS["shocked"])
            host_png = self.root / "work" / "thumb_host.png"
            rig.frame(spec.get("pose", "point"), eyes, brows, mouth, 0, 0, 0).save(host_png)
        props = {"image": self._rel(bg), "text": text, "highlight": spec.get("highlight", []), "marks": spec.get("marks", []),
                 "badge": spec.get("badge")}
        if host_png:
            props["host"] = self._rel(host_png)
        failures = render_motion([{"component": "Thumbnail", "props": props, "theme": self.theme, "frames": 1,
                                   "out": str(out.resolve()), "still": True}], self.root, self.root / "work", self.log)
        if failures:
            self.log(f"Remotion thumbnail failed, using simple thumbnail: {failures[0]['error'][:200]}")
            render.make_thumbnail(bg, text, out, self.settings)

    def short(self, start_id: str, end_id: str, title: str | None) -> Path:
        timeline = json.loads((self.root / "work" / "timeline.json").read_text())
        ids = [t["id"] for t in timeline]
        a, b = timeline[ids.index(start_id)], timeline[ids.index(end_id)]
        script, _ = self.load_script()
        out = self.root / "shorts" / f"{start_id}-{end_id}.mp4"
        render.make_short(self.root / "final.mp4", a["start"], b["end"], title or (script or {}).get("title", ""), out,
                          self.settings, self.root / "work")
        return out


def review_sheet(items: list[tuple[str, Path]], out: Path, font_path: str) -> Path:
    from PIL import Image, ImageDraw

    cell_w, cell_h, cols = 480, 300, 4
    rows = max(1, (len(items) + cols - 1) // cols)
    sheet = Image.new("RGB", (cell_w * cols, cell_h * rows), "#111111")
    draw = ImageDraw.Draw(sheet)
    font = render._font(font_path, 22)
    for i, (label, path) in enumerate(items):
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        try:
            img = Image.open(path).convert("RGB")
            img.thumbnail((cell_w - 10, cell_h - 40))
            sheet.paste(img, (x + (cell_w - img.width) // 2, y + 5))
        except Exception:
            draw.text((x + 10, y + 100), "unreadable", fill="#ef4444", font=font)
        draw.text((x + 10, y + cell_h - 32), label[:40], fill="#f59e0b", font=font)
    sheet.save(out, quality=88)
    return out
