import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .host import HostState, Rig, _read_mono, timeline_from_samples
from .render import CACHE, SETS, run

STAGE = (2880, 1620)
SHOTS = {"wide": 1.0, "two": 1.3, "close": 1.8}


@dataclass
class Line:
    who: str
    audio: Path
    start: int
    end: int
    mood: str = "neutral"
    shot: str | None = None


def set_layers(name: str) -> tuple[Image.Image, Image.Image | None]:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for suffix in ("", "_front"):
        src = SETS / f"{name}{suffix}.svg"
        if not src.exists():
            out.append(None)
            continue
        png = CACHE / f"{name}{suffix}-{int(src.stat().st_mtime)}-{STAGE[0]}.png"
        if not png.exists():
            run(["rsvg-convert", "-w", str(STAGE[0]), "-h", str(STAGE[1]), "-o", str(png), str(src)])
        out.append(Image.open(png).convert("RGBA"))
    if out[0] is None:
        raise FileNotFoundError(f"set '{name}' not found in {SETS}")
    return out[0], out[1]


def available_sets() -> list[str]:
    return sorted(p.stem for p in SETS.glob("*.svg") if not p.stem.endswith("_front") and p.stem != "desk")


def _positions(n: int) -> list[float]:
    return {1: [0.5], 2: [0.33, 0.67], 3: [0.2, 0.5, 0.8], 4: [0.16, 0.39, 0.61, 0.84]}.get(n, [(i + 1) / (n + 1) for i in range(n)])


def plan_shots(lines: list[Line], frames: int, fps: int, camera: str) -> list[tuple[int, int, str, str | None]]:
    shots: list[tuple[int, int, str, str | None]] = []
    cursor = 0
    for i, ln in enumerate(lines):
        if camera in SHOTS:
            kind = camera
        elif ln.shot:
            kind = ln.shot
        elif i == 0:
            kind = "wide"
        elif (ln.end - ln.start) / fps >= 2.2 and i % 3 != 2:
            kind = "close"
        else:
            kind = "two"
        start = cursor if i == 0 else ln.start - int(0.15 * fps)
        if shots:
            shots[-1] = (shots[-1][0], start, shots[-1][2], shots[-1][3])
        shots.append((start, frames, kind, ln.who))
        cursor = start
    return shots or [(0, frames, "wide", None)]


def render_dialogue(cast: dict[str, str], search: list[Path], lines: list[Line], set_name: str, frames: int, fps: int,
                    size: tuple[int, int], out: Path, camera: str = "auto", order: list[str] | None = None) -> None:
    W, H = size
    SW, SH = STAGE
    back, front = set_layers(set_name)
    names = order or list(dict.fromkeys(ln.who for ln in lines))
    char_h = int(SH * 0.84)
    rigs = {n: Rig(cast[n], char_h, search) for n in names}
    xs = {n: SW * x for n, x in zip(names, _positions(len(names)))}
    y_top = SH - char_h + int(SH * 0.1)
    head_y = y_top + char_h * 0.39

    states: dict[str, list[HostState]] = {}
    for k, n in enumerate(names):
        seq: list[HostState] = []
        cursor = 0
        for ln in lines:
            if ln.start > cursor:
                seq += timeline_from_samples(np.zeros(1), 24000, ln.start - cursor, fps, seed=k * 97 + cursor, poses_allowed=("rest",))
                cursor = ln.start
            seg = ln.end - ln.start
            if ln.who == n:
                samples, rate = _read_mono(ln.audio)
                seq += timeline_from_samples(samples, rate, seg, fps, seed=k * 31 + ln.start, expression=ln.mood)
            else:
                listen = timeline_from_samples(np.zeros(1), 24000, seg, fps, seed=k * 53 + ln.start, poses_allowed=("rest",))
                look = "left" if xs[ln.who] < xs[n] else "right"
                for st in listen:
                    if st.eyes == "open":
                        st.eyes = look
                seq += listen
            cursor = ln.end
        if cursor < frames:
            seq += timeline_from_samples(np.zeros(1), 24000, frames - cursor, fps, seed=k * 7 + cursor, poses_allowed=("rest",))
        states[n] = seq[:frames]

    aspect = W / H
    shots = plan_shots(lines, frames, fps, camera)
    center_x = sum(xs.values()) / len(xs)

    def rect(kind: str, who: str | None, t: float) -> tuple[int, int, int, int]:
        z = (SHOTS[kind] if aspect >= 1 else max(1.35, SHOTS[kind])) * (1 + 0.035 * t)
        ch = SH / z
        cw = ch * aspect
        if cw > SW:
            cw, ch = SW, SW / aspect
        if kind == "wide" and aspect >= 1:
            cx = SW / 2
        elif kind == "two" and who is not None and aspect >= 1:
            others = [xs[n] for n in names if n != who] or [xs[who]]
            nearest = min(others, key=lambda x: abs(x - xs[who]))
            cx = (xs[who] + nearest) / 2
        elif who is not None:
            cx = xs[who]
        else:
            cx = center_x
        cy = head_y + ch * 0.12 if kind != "wide" else SH - ch / 2
        x0 = int(max(0, min(SW - cw, cx - cw / 2)))
        y0 = int(max(0, min(SH - ch, cy - ch / 2)))
        return x0, y0, int(cw), int(ch)

    tmp = out.with_suffix(".part.mp4")
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(tmp)],
        stdin=subprocess.PIPE,
    )
    sizes = {n: rigs[n].size for n in names}
    for f in range(frames):
        shot = next(s for s in shots if s[0] <= f < s[1]) if any(s[0] <= f < s[1] for s in shots) else shots[-1]
        t = (f - shot[0]) / max(1, shot[1] - shot[0])
        x0, y0, cw, ch = rect(shot[2], shot[3], t)
        frame = back.crop((x0, y0, x0 + cw, y0 + ch))
        for n in names:
            st = states[n][f]
            w, h = sizes[n]
            px, py = int(xs[n] - w / 2) - x0, y_top - y0
            if px + w < 0 or px > cw or py > ch:
                continue
            _paste_clipped(frame, rigs[n].frame(st.pose, st.eyes, st.brows, st.mouth, st.angle, st.dy, st.breath), px, py)
        if front is not None:
            frame.alpha_composite(front.crop((x0, y0, x0 + cw, y0 + ch)))
        proc.stdin.write(frame.convert("RGB").resize((W, H), Image.BILINEAR).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding the dialogue scene")
    tmp.rename(out)


def _paste_clipped(base: Image.Image, img: Image.Image, x: int, y: int) -> None:
    left, top = max(0, -x), max(0, -y)
    if left >= img.width or top >= img.height:
        return
    piece = img.crop((left, top, img.width, img.height))
    base.alpha_composite(piece, (max(0, x), max(0, y)))


def dialogue_audio(parts: list[tuple[Path, float]], out: Path, duration: float) -> None:
    inputs, graph = [], []
    for i, (path, offset) in enumerate(parts):
        inputs += ["-i", str(path)]
        ms = int(offset * 1000)
        graph.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(parts)))
    graph.append(f"{mix}amix=inputs={len(parts)}:normalize=0:duration=longest,apad=whole_dur={duration:.3f}[out]")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(graph), "-map", "[out]",
         "-t", f"{duration:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out)])
