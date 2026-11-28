import hashlib
import math
import random
import re
import subprocess
import wave
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "characters"
MOUTHS = ["X", "A", "B", "C", "D", "E", "F", "G", "H"]
POSES = ["rest", "explain", "point"]
PROPS = ["mug", "book", "magnifier"]
HEAD_PIVOT = (450, 610)
EXPRESSIONS = {
    "neutral": ("open", "normal", "X"),
    "shocked": ("wide", "raised", "E"),
    "sad": ("sad", "sad", "frown"),
    "skeptical": ("open", "skeptical", "X"),
    "smile": ("happy", "normal", "smile"),
    "thinking": ("up", "normal", "X"),
    "angry": ("open", "angry", "frown"),
}


def find_character(name: str, search: list[Path] | None = None) -> Path:
    for d in [*(search or []), ASSETS]:
        p = d / f"{name}.svg"
        if p.exists():
            return p
    raise FileNotFoundError(f"character '{name}' not found (looked in {[str(d) for d in [*(search or []), ASSETS]]})")


class Rig:
    def __init__(self, name: str, height: int, search: list[Path] | None = None):
        self.source = find_character(name, search)
        text = self.source.read_text()
        self.canvas = tuple(int(v) for v in re.search(r'viewBox="0 0 (\d+) (\d+)"', text).groups())
        self.height = height
        self.scale = height / self.canvas[1]
        self.size = (round(self.canvas[0] * self.scale), height)
        digest = hashlib.sha1(text.encode()).hexdigest()[:8]
        self.cache = ASSETS / ".cache" / f"{name}-{digest}-{height}"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.layers = {}
        defs = re.search(r"<defs>.*?</defs>", text, re.S)
        defs = defs.group(0) if defs else ""
        for gid, body in re.findall(r'<g id="([a-zA-Z_]+)">(.*?)</g>\n', text, re.S):
            png = self.cache / f"{gid}.png"
            if not png.exists():
                svg = self.cache / f"{gid}.svg"
                svg.write_text(
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.canvas[0]}" height="{self.canvas[1]}" '
                    f'viewBox="0 0 {self.canvas[0]} {self.canvas[1]}">{defs}<g>{body}</g></svg>'
                )
                subprocess.run(
                    ["rsvg-convert", "-w", str(self.size[0]), "-h", str(self.size[1]), "-o", str(png), str(svg)],
                    check=True,
                )
            self.layers[gid] = Image.open(png).convert("RGBA")
        self._head = lru_cache(maxsize=512)(self._head_uncached)

    def _head_uncached(self, eyes: str, brows: str, mouth: str, angle: float) -> Image.Image:
        img = self.layers["head_base"].copy()
        L = self.layers
        for layer in (
            f"mouth_{mouth}" if f"mouth_{mouth}" in L else "mouth_X",
            "face",
            f"eyes_{eyes}" if f"eyes_{eyes}" in L else "eyes_open",
            "glasses",
            f"brows_{brows}" if f"brows_{brows}" in L else "brows_normal",
            "hair_front",
        ):
            if layer in L:
                img.alpha_composite(L[layer])
        if angle:
            pivot = (HEAD_PIVOT[0] * self.scale, HEAD_PIVOT[1] * self.scale)
            img = img.rotate(angle, resample=Image.BICUBIC, center=pivot)
        return img

    def frame(self, pose: str, eyes: str, brows: str, mouth: str, angle: float, dy: float, breath: float) -> Image.Image:
        img = Image.new("RGBA", self.size, (0, 0, 0, 0))
        body = self.layers.get(f"body_{pose}", self.layers["body_rest"])
        if breath:
            bh = round(self.size[1] * (1 + breath))
            body = body.resize((self.size[0], bh), Image.BILINEAR)
            img.alpha_composite(body, (0, self.size[1] - bh))
        else:
            img.alpha_composite(body)
        head = self._head(eyes, brows, mouth, round(angle * 2) / 2)
        img.alpha_composite(head, (0, round(dy * self.scale)))
        front = self.layers.get(f"front_{pose}")
        if front is not None:
            img.alpha_composite(front)
        return img


def _read_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    dtype = {1: np.int8, 2: np.int16, 4: np.int32}[width]
    data = np.frombuffer(raw, dtype=dtype).astype(np.float32)
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data / float(np.iinfo(dtype).max), rate


@dataclass
class HostState:
    pose: str
    eyes: str
    brows: str
    mouth: str
    angle: float
    dy: float
    breath: float


def timeline(
    audio: Path, frames: int, fps: int, seed: int,
    expression: str = "neutral", prop: str | None = None, fx: tuple[str, ...] = (),
) -> list[HostState]:
    samples, rate = _read_mono(audio)
    return timeline_from_samples(samples, rate, frames, fps, seed, expression, prop, fx)


def timeline_from_samples(
    samples: np.ndarray, rate: int, frames: int, fps: int, seed: int,
    expression: str = "neutral", prop: str | None = None, fx: tuple[str, ...] = (),
    poses_allowed: tuple[str, ...] = ("rest", "explain", "point"),
) -> list[HostState]:
    base_eyes, base_brows, rest_mouth = EXPRESSIONS.get(expression, EXPRESSIONS["neutral"])
    hop = rate / fps
    energy, centroid = np.zeros(frames), np.zeros(frames)
    freqs = np.fft.rfftfreq(int(hop * 2), 1 / rate)
    for i in range(frames):
        a, b = int(i * hop), int(i * hop + hop * 2)
        seg = samples[a:b]
        if len(seg) < 32:
            continue
        energy[i] = math.sqrt(float(np.mean(seg**2)))
        spec = np.abs(np.fft.rfft(seg, n=int(hop * 2)))
        if spec.sum() > 0:
            centroid[i] = float((spec * freqs).sum() / spec.sum())
    peak = np.percentile(energy[energy > 0], 95) if np.any(energy > 0) else 1.0
    level = np.clip(energy / (peak or 1.0), 0, 1)
    level = np.convolve(level, [0.25, 0.5, 0.25], mode="same")
    speaking = level > 0.12

    rng = random.Random(seed)
    mouths, last, hold = [], "X", 0
    for i in range(frames):
        lv, c = level[i], centroid[i]
        if lv < 0.08:
            target = rest_mouth
        elif lv < 0.2:
            target = rng.choice(["A", "B", "G"]) if last not in ("A", "B", "G") else last
        elif lv < 0.45:
            target = "E" if c < 900 else ("F" if c < 700 else rng.choice(["C", "H", "B"]))
        else:
            target = "E" if c < 800 else rng.choice(["D", "C", "D"])
        if target != last and hold < 2 and last != rest_mouth:
            target = last
        hold = hold + 1 if target == last else 0
        mouths.append(target)
        last = target

    eyes = [base_eyes] * frames
    i = rng.randint(int(fps * 1), int(fps * 3))
    while i < frames and base_eyes != "happy":
        for k, state in enumerate(("half", "closed", "closed", "half")):
            if i + k < frames:
                eyes[i + k] = state
        i += rng.randint(int(fps * 2.5), int(fps * 5.5))

    brows = [base_brows] * frames
    for i in range(1, frames):
        if base_brows == "normal" and level[i] > 0.85 and level[i - 1] <= 0.85 and rng.random() < 0.5:
            for k in range(min(int(fps * 0.6), frames - i)):
                brows[i + k] = "raised"

    poses, pose, since = [], "rest", 0
    for i in range(frames):
        since += 1
        quiet_ahead = not speaking[i : i + int(fps * 0.4)].any()
        if since > fps * 1.8 and (quiet_ahead or since > fps * 5):
            weights = {"rest": 0.45, "explain": 0.4, "point": 0.15} if speaking[i:].any() else {"rest": 1}
            weights = {k: v for k, v in weights.items() if k in poses_allowed} or {"rest": 1}
            choice = rng.choices(list(weights), list(weights.values()))[0]
            if choice != pose:
                pose, since = choice, 0
        poses.append(pose)
    if prop in PROPS:
        poses = [prop] * frames
    elif expression == "thinking":
        poses = ["thinking"] * frames
    if "wave_out" in fx:
        for k in range(max(0, frames - int(fps * 1.8)), frames):
            poses[k] = "wave"
    if "wave_in" in fx:
        for k in range(min(frames, int(fps * 1.5))):
            poses[k] = "wave"

    states = []
    phase = rng.random() * 6.28
    for i in range(frames):
        t = i / fps
        angle = 1.6 * math.sin(t * 1.3 + phase) + 2.2 * level[i] * math.sin(t * 7.0)
        dy = 3 * math.sin(t * 2.1 + phase) - 6 * level[i]
        breath = 0.004 * math.sin(t * 1.6 + phase)
        states.append(HostState(poses[i], eyes[i], brows[i], mouths[i], angle, dy, breath))
    return states


def render_host_clip(
    name: str, height: int, audio: Path, frames: int, fps: int, out: Path, seed: int = 0,
    expression: str = "neutral", prop: str | None = None, fx: tuple[str, ...] = (),
) -> None:
    rig = Rig(name, height)
    states = timeline(audio, frames, fps, seed, expression, prop, fx)
    tmp = out.with_suffix(".part.mov")
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{rig.size[0]}x{rig.size[1]}",
         "-r", str(fps), "-i", "-", "-c:v", "qtrle", str(tmp)],
        stdin=subprocess.PIPE,
    )
    for s in states:
        proc.stdin.write(rig.frame(s.pose, s.eyes, s.brows, s.mouth, s.angle, s.dy, s.breath).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding the host clip")
    tmp.rename(out)


def preview_sheet(name: str, out: Path, height: int = 500) -> None:
    rig = Rig(name, height)
    cells = [("rest", "open", "normal", m) for m in MOUTHS]
    cells += [("explain", "half", "raised", "C"), ("point", "closed", "normal", "D")]
    cells += [("rest", *EXPRESSIONS[e]) for e in ("shocked", "sad", "skeptical", "smile")]
    cells += [("thinking", *EXPRESSIONS["thinking"])]
    cells += [(p, "open", "normal", "X") for p in ("wave", "mug", "book", "magnifier")]
    cols = 6
    rows = math.ceil(len(cells) / cols)
    sheet = Image.new("RGBA", (rig.size[0] * cols, rig.size[1] * rows), (40, 46, 60, 255))
    for i, (pose, eyes, brows, mouth) in enumerate(cells):
        sheet.alpha_composite(rig.frame(pose, eyes, brows, mouth, 0, 0, 0),
                              ((i % cols) * rig.size[0], (i // cols) * rig.size[1]))
    sheet.convert("RGB").save(out)
