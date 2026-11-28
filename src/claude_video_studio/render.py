import math
import re
import subprocess
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import Settings
from .effects import look_filter, transition
from .engines import ROOT

MOTIONS = [
    ("1+0.12*on/{n}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    ("1.12-0.12*on/{n}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    ("1.12", "(iw-iw/zoom)*on/{n}", "ih/2-(ih/zoom/2)"),
    ("1.12", "(iw-iw/zoom)*(1-on/{n})", "ih/2-(ih/zoom/2)"),
]
BOARD = (1100, 619, 760, 110)
DESK_FRAME = (1060, 596, 760, 120)


@dataclass
class Layout:
    host_h: int
    board: tuple[int, int, int, int] | None
    caption_cx: int
    caption_y: str
    wrap: int


def is_landscape(settings: Settings) -> bool:
    return settings.width >= settings.height * 1.3


def layout(mode: str, settings: Settings) -> Layout:
    W, H = settings.width, settings.height
    if is_landscape(settings):
        k = H / 1080
        heights = {"full": 1000, "board": 1000, "corner": 430, "pop": 520, "desk": 900}
        board = BOARD if mode in ("full", "board") else DESK_FRAME if mode == "desk" else None
        if mode in ("full", "board", "desk"):
            cx = board[2] + board[0] // 2
        elif mode in ("corner", "pop"):
            cx = (W - 400) // 2
        else:
            cx = W // 2
        return Layout(int(heights.get(mode, 0) * k), board, cx, "H-h-90", 40)
    bw = int(W * (0.92 if H > W else 0.62))
    bh = int(bw * 9 / 16)
    board = (bw, bh, (W - bw) // 2, int(H * 0.09)) if mode in ("full", "board", "desk") else None
    heights = {"full": 0.46, "board": 0.46, "desk": 0.46, "corner": 0.2, "pop": 0.24}
    if mode in ("full", "board", "desk"):
        cap_y = f"{int(H * 0.5)}-h/2"
    elif mode == "none":
        cap_y = f"{int(H * 0.72)}-h/2"
    else:
        cap_y = f"{int(H * 0.58)}-h/2"
    return Layout(int(H * heights.get(mode, 0)), board, W // 2, cap_y, 24 if H > W else 30)


def host_height(mode: str, settings: Settings) -> int:
    return layout(mode, settings).host_h
SETS = ROOT / "assets" / "characters" / "sets"
CACHE = ROOT / ".cache" / "sets"


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({' '.join(cmd[:6])} ...):\n{proc.stderr[-3000:]}")


BUNDLED_FONT = ROOT / "assets" / "fonts" / "Mukta-Bold.ttf"
COMPLEX_SCRIPT = re.compile(r"[\u0900-\u0DFF]")


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    from PIL import features

    engine = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    for candidate in (path, str(BUNDLED_FONT)):
        try:
            return ImageFont.truetype(candidate, size, layout_engine=engine)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _caption_font(text: str, settings: Settings, size: int) -> ImageFont.FreeTypeFont:
    return _font(str(BUNDLED_FONT) if COMPLEX_SCRIPT.search(text) else settings.caption_font, size)


def set_png(name: str, width: int = 1920, height: int = 1080) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    src = SETS / f"{name}.svg"
    out = CACHE / f"{name}-{int(src.stat().st_mtime)}.png"
    if not out.exists():
        run(["rsvg-convert", "-w", str(width), "-h", str(height), "-o", str(out), str(src)])
    return out


def caption_chunks(text: str, duration: float, max_words: int = 7,
                   words: list[tuple[str, float, float]] | None = None) -> list[tuple[float, float, str]]:
    if words:
        groups: list[list[tuple[str, float, float]]] = [[]]
        for w in words:
            groups[-1].append(w)
            if len(groups[-1]) >= max_words or (len(groups[-1]) >= 3 and re.search(r"[.!?;:,]$", w[0])):
                groups.append([])
        groups = [g for g in groups if g]
        out = []
        for k, g in enumerate(groups):
            start = 0.0 if k == 0 else g[0][1]
            end = groups[k + 1][0][1] if k + 1 < len(groups) else duration
            out.append((start, max(start + 0.2, end), " ".join(x[0] for x in g)))
        return out
    words = text.split()
    chunks: list[list[str]] = [[]]
    for word in words:
        chunks[-1].append(word)
        if len(chunks[-1]) >= max_words or (len(chunks[-1]) >= 3 and re.search(r"[.!?;:,]$", word)):
            chunks.append([])
    chunks = [c for c in chunks if c]
    merged: list[list[str]] = []
    for c in chunks:
        if merged and len(c) <= 2 and len(merged[-1]) + len(c) <= max_words + 2 and not re.search(r"[.!?]$", merged[-1][-1]):
            merged[-1].extend(c)
        else:
            merged.append(c)
    weights = [sum(len(w) + 1 for w in c) for c in merged]
    total = sum(weights) or 1
    out, t = [], 0.0
    for chunk, weight in zip(merged, weights):
        span = duration * weight / total
        out.append((t, t + span, " ".join(chunk)))
        t += span
    return out


def render_caption_png(text: str, out: Path, settings: Settings, mode: str = "outline", size: int = 60,
                       highlight: int | None = None, accent: str = "#f59e0b", wrap: int = 40) -> None:
    font = _caption_font(text, settings, size)
    lines = textwrap.wrap(text, width=wrap)
    dummy = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    stroke = 0 if mode == "box" else 5
    boxes = [dummy.textbbox((0, 0), line, font=font, stroke_width=stroke) for line in lines]
    line_h = max(b[3] - b[1] for b in boxes) + 12
    pad = 28 if mode == "box" else 20
    w = max(b[2] - b[0] for b in boxes) + pad * 2
    h = line_h * len(lines) + pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if mode == "box":
        draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=16, fill=(0, 0, 0, 175))
    word_i = 0
    space = draw.textlength(" ", font=font)
    for i, (line, box) in enumerate(zip(lines, boxes)):
        x = (w - (box[2] - box[0])) // 2 - box[0]
        y = pad // 2 + i * line_h - box[1]
        for word in line.split(" "):
            color = accent if highlight is not None and word_i == highlight else "white"
            draw.text((x, y), word, font=font, fill=color, stroke_width=stroke, stroke_fill="black")
            x += draw.textlength(word, font=font) + space
            word_i += 1
    img.save(out)


def caption_layers(narration: str, duration: float, work: Path, key: str, settings: Settings, cap: dict,
                   accent: str, wrap: int = 40, words: list[tuple[str, float, float]] | None = None) -> list[tuple[float, float, Path]]:
    mode = cap.get("mode", "outline")
    if mode == "none":
        return []
    size = int(int(cap.get("size", 60)) * (1.0 if is_landscape(settings) else 1.15))
    max_words = 7 if wrap >= 30 else 5
    out = []
    timed = list(words) if words else None
    cursor = 0
    for n, (a, b, text) in enumerate(caption_chunks(narration, duration, max_words, words)):
        if mode == "karaoke":
            parts = text.split()
            if timed:
                starts = [timed[cursor + k][1] for k in range(len(parts))]
                starts[0] = a
                cursor += len(parts)
                spans = [(starts[k], starts[k + 1] if k + 1 < len(parts) else b) for k in range(len(parts))]
            else:
                weights = [len(w) + 1 for w in parts]
                total, t, spans = sum(weights), a, []
                for wt in weights:
                    d = (b - a) * wt / total
                    spans.append((t, t + d))
                    t += d
            for k, (sa, sb) in enumerate(spans):
                png = work / f"{key}-{n:02d}-{k:02d}.png"
                if not png.exists():
                    render_caption_png(text, png, settings, "outline", size, highlight=k, accent=accent, wrap=wrap)
                out.append((sa, max(sa + 0.05, sb), png))
        else:
            png = work / f"{key}-{n:02d}.png"
            if not png.exists():
                render_caption_png(text, png, settings, mode, size, wrap=wrap)
            out.append((a, b, png))
    return out


def scene_duration(seconds: float, fps: int) -> tuple[float, int]:
    frames = math.ceil(seconds * fps)
    return frames / fps, frames


def slice_audio(src: Path, start: float, end: float, out: Path, duration: float) -> None:
    run([
        "ffmpeg", "-y", "-v", "error", "-i", str(src),
        "-af", f"atrim=start={start:.4f}:end={end:.4f},asetpts=PTS-STARTPTS,apad=whole_dur={duration:.4f}",
        "-t", f"{duration:.4f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out),
    ])


def silence(out: Path, duration: float) -> None:
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{duration:.4f}",
         "-c:a", "pcm_s16le", str(out)])


def prepare_footage(src: Path, out: Path, duration: float, W: int, H: int, fps: int, start: float, speed: float,
                    fit: str, audio_out: Path | None, audio_duration: float, volume: float) -> None:
    need = duration * speed
    if fit == "contain":
        vf = (f"setpts=PTS/{speed},fps={fps},split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.25[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p")
    else:
        vf = f"setpts=PTS/{speed},fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=yuv420p"
    tmp = out.with_suffix(".part.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{need:.3f}",
         "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-t", f"{duration:.3f}", "-an",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(tmp)])
    tmp.rename(out)
    if audio_out:
        atempo = f",atempo={speed}" if abs(speed - 1) > 0.01 and 0.5 <= speed <= 2 else ""
        run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", f"{start:.3f}", "-i", str(src),
             "-af", f"volume={volume}{atempo},apad", "-t", f"{audio_duration:.3f}", "-ar", "48000", "-ac", "2",
             "-c:a", "pcm_s16le", str(audio_out)])


def cut_footage(src: Path, ranges: list[list[float]], out: Path, audio_out: Path, W: int, H: int, fps: int,
                src_size: tuple[int, int], face: tuple[float, float] | None, total: float, audio_len: float,
                matte_src: Path | None = None, matte_out: Path | None = None) -> None:
    sw, sh = src_size
    if sw / sh > W / H:
        scaled_w, scaled_h = round(sw * H / sh / 2) * 2, H
        cx = (face[0] if face else 0.5) * scaled_w - W / 2
        crop = f"crop={W}:{H}:{max(0, min(scaled_w - W, cx)):.0f}:0"
    else:
        scaled_w, scaled_h = W, round(sh * W / sw / 2) * 2
        cy = (face[1] if face else 0.4) * scaled_h - H / 2
        crop = f"crop={W}:{H}:0:{max(0, min(scaled_h - H, cy)):.0f}"
    n = len(ranges)

    def video_graph(label: str) -> str:
        parts = [f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[{label}{i}]" for i, (a, b) in enumerate(ranges)]
        joined = "".join(f"[{label}{i}]" for i in range(n))
        parts.append(f"{joined}concat=n={n}:v=1:a=0,fps={fps},scale={scaled_w}:{scaled_h},{crop},"
                     f"tpad=stop_mode=clone:stop_duration={total:.3f},format=yuv420p[vout]")
        return ";".join(parts)

    tmp = out.with_suffix(".part.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", video_graph("v"), "-map", "[vout]",
         "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(tmp)])
    tmp.rename(out)
    if matte_src and matte_out:
        tmp = matte_out.with_suffix(".part.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", str(matte_src), "-filter_complex", video_graph("m"), "-map", "[vout]",
             "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", str(tmp)])
        tmp.rename(matte_out)
    aparts = [f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,"
              f"afade=t=out:st={max(0.0, b - a - 0.015):.3f}:d=0.015[a{i}]" for i, (a, b) in enumerate(ranges)]
    joined = "".join(f"[a{i}]" for i in range(n))
    aparts.append(f"{joined}concat=n={n}:v=0:a=1,apad=whole_dur={audio_len:.3f}[aout]")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", ";".join(aparts), "-map", "[aout]",
         "-t", f"{audio_len:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(audio_out)])


@dataclass
class SceneLayers:
    background: Path
    background_is_video: bool
    frames: int
    index: int
    look: str = "none"
    host_mode: str = "none"
    host_clip: Path | None = None
    host_fx: tuple[str, ...] = ()
    pop_hold: float = 3.5
    overlays: list[Path] = field(default_factory=list)
    behind: list[Path] = field(default_factory=list)
    punches: list[dict] = field(default_factory=list)
    handheld: float = 0.0
    visual_size: tuple[int, int] | None = None
    matte: Path | None = None
    caption_y: str | None = None
    captions: list[tuple[float, float, Path]] = field(default_factory=list)


def compose_scene(layers: SceneLayers, out: Path, settings: Settings) -> None:
    W, H, fps = settings.width, settings.height, settings.fps
    VW, VH = layers.visual_size or (W, H)
    n = layers.frames
    T = n / fps
    inputs: list[str] = []
    if layers.background_is_video:
        inputs += ["-i", str(layers.background)]
        base = (f"[0:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH},fps={fps},setpts=PTS-STARTPTS,"
                f"tpad=stop_mode=clone:stop_duration={T:.3f}")
    else:
        z, x, y = (e.format(n=n) for e in MOTIONS[layers.index % len(MOTIONS)])
        inputs += ["-i", str(layers.background)]
        base = (f"[0:v]scale={VW * 2}:{VH * 2}:force_original_aspect_ratio=increase,crop={VW * 2}:{VH * 2},"
                f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={VW}x{VH}:fps={fps}")
    geometry_start = len(base)
    look = look_filter(layers.look)
    if layers.punches:
        env = "+".join(
            f"{float(pu.get('scale', 1.15)) - 1:.3f}*min(1,max(0,(t-{float(pu['at']):.3f})/0.12))"
            f"*min(1,max(0,({float(pu['at']) + float(pu.get('hold', 0.9)):.3f}-t)/0.25))"
            for pu in layers.punches
        )
        cx = "0.5" + "".join(
            f"+({float(pu.get('x', 0.5)) - 0.5:.3f})*min(1,max(0,(t-{float(pu['at']):.3f})/0.12))"
            f"*min(1,max(0,({float(pu['at']) + float(pu.get('hold', 0.9)):.3f}-t)/0.25))" for pu in layers.punches)
        cy = "0.5" + "".join(
            f"+({float(pu.get('y', 0.5)) - 0.5:.3f})*min(1,max(0,(t-{float(pu['at']):.3f})/0.12))"
            f"*min(1,max(0,({float(pu['at']) + float(pu.get('hold', 0.9)):.3f}-t)/0.25))" for pu in layers.punches)
        base += (f",scale=w='trunc({VW}*(1+{env})/2)*2':h='trunc({VH}*(1+{env})/2)*2':eval=frame,"
                 f"crop={VW}:{VH}:'min(iw-{VW},max(0,iw*({cx})-{VW}/2))':'min(ih-{VH},max(0,ih*({cy})-{VH}/2))'")
    if layers.handheld:
        a = 6 * layers.handheld
        base += (f",scale={VW + 4 * int(a) + 4}:-2,crop={VW}:{VH}:"
                 f"'(iw-{VW})/2+{a:.1f}*sin(t*1.3)+{a * 0.6:.1f}*sin(t*3.7)':"
                 f"'(ih-{VH})/2+{a * 0.8:.1f}*sin(t*1.7+1)+{a * 0.5:.1f}*sin(t*4.3)'")
    geometry = base[geometry_start:]
    if look:
        base += f",{look}"
    graph = [f"{base},format=yuv420p[base]"]
    idx = 1
    matte_idx = None
    if layers.matte and layers.behind:
        inputs += ["-i", str(layers.matte)]
        matte_idx = idx
        idx += 1
        mchain = base[: geometry_start].replace("[0:v]", f"[{matte_idx}:v]") + geometry
        graph = [f"{base},format=yuv420p,split[base][pbase]", f"{mchain},format=gray[pmatte]",
                 "[pbase][pmatte]alphamerge[person]"]
    mode = layers.host_mode if layers.host_clip else "none"
    if mode == "desk" and not is_landscape(settings):
        mode = "full"
    lay = layout(mode, settings)
    if mode in ("full", "board"):
        bw, bh, bx, by = lay.board
        color = "0x3b2a1a" if mode == "board" else "0x6b4423"
        border = 14 if mode == "board" else 8
        graph += [
            "[base]split[a][b]",
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.2:saturation=0.6[bg]",
            f"[b]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},"
            f"pad={bw + border * 2}:{bh + border * 2}:{border}:{border}:color={color}[board]",
            f"[bg][board]overlay={bx - border}:{by - border}[stage]",
        ]
    elif mode == "desk":
        fw, fh, fx, fy = DESK_FRAME
        inputs += ["-loop", "1", "-t", f"{T:.3f}", "-i", str(set_png("study"))]
        graph += [
            f"[base]scale={fw}:{fh},pad={fw + 36}:{fh + 36}:18:18:color=0xb08d57[pic]",
            f"[{idx}:v]fps={fps},format=yuv420p[room]",
            f"[room][pic]overlay={fx - 18}:{fy - 18}[stage]",
        ]
        idx += 1
    elif (VW, VH) != (W, H):
        graph.append(f"[base]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[stage]")
    else:
        graph.append("[base]null[stage]")
    last = "stage"
    for k, ov in enumerate(layers.behind):
        inputs += ["-i", str(ov)]
        graph.append(f"[{last}][{idx}:v]overlay=0:0:eof_action=pass[b{k}]")
        last = f"b{k}"
        idx += 1
    if matte_idx is not None:
        graph.append(f"[{last}][person]overlay=0:0[pfront]")
        last = "pfront"
    if mode != "none":
        inputs += ["-i", str(layers.host_clip)]
        hi = idx
        idx += 1
        if mode == "corner":
            pos = "x=W-w+20:y=H-h" if is_landscape(settings) else f"x=-20:y={int(H * 0.86)}-h"
        elif mode == "pop":
            hold = min(layers.pop_hold, max(0.6, T - 0.4))
            f = f"min(1,t/0.3)*(1-min(1,max(0,(t-{hold:.2f})/0.3)))"
            if is_landscape(settings):
                pos = f"x=W-w+20:y='H-h*{f}':eval=frame"
            else:
                pos = f"x=-20:y='{int(H * 0.86)}-h*{f}':eval=frame"
        elif mode == "desk":
            pos = "x=40:y=H-h+40"
        else:
            rest = -130 if is_landscape(settings) else int(-W * 0.12)
            x = str(rest)
            if "walk_in" in layers.host_fx:
                x += f"-(w+{rest})*(1-min(1,t/1.2))"
            if "walk_out" in layers.host_fx:
                x += f"-w*max(0,(t-{T - 1.2:.2f})/1.2)"
            pos = f"x='{x}':y=H-h:eval=frame"
        graph.append(f"[{last}][{hi}:v]overlay={pos}[h]")
        last = "h"
        if mode == "desk":
            inputs += ["-loop", "1", "-t", f"{T:.3f}", "-i", str(set_png("desk"))]
            graph.append(f"[{last}][{idx}:v]overlay=0:0[d]")
            last = "d"
            idx += 1
    for k, ov in enumerate(layers.overlays):
        inputs += ["-i", str(ov)]
        graph.append(f"[{last}][{idx}:v]overlay=0:0:eof_action=pass[o{k}]")
        last = f"o{k}"
        idx += 1
    for k, (start, end, png) in enumerate(layers.captions):
        inputs += ["-i", str(png)]
        graph.append(
            f"[{last}][{idx}:v]overlay=x={lay.caption_cx}-w/2:y={layers.caption_y or lay.caption_y}:enable='between(t,{start:.3f},{end:.3f})'[c{k}]"
        )
        last = f"c{k}"
        idx += 1
    script = out.with_suffix(".graph.txt")
    script.write_text(";".join(graph) + f";[{last}]format=yuv420p[vout]")
    tmp = out.with_suffix(".part.mp4")
    run([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex_script", str(script), "-map", "[vout]",
        "-frames:v", str(n), "-r", str(fps), *_codec(settings), "-pix_fmt", "yuv420p", "-an", str(tmp),
    ])
    script.unlink(missing_ok=True)
    tmp.rename(out)


def _codec(settings: Settings) -> list[str]:
    if settings.video_encoder == "h264_videotoolbox":
        return ["-c:v", "h264_videotoolbox", "-b:v", "12M"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]


def chapter_ticks_png(chapters: list[float], total: float, out: Path, settings: Settings, accent: str) -> None:
    img = Image.new("RGBA", (settings.width, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 8, settings.width, 16), fill=(255, 255, 255, 60))
    for t in chapters[1:]:
        x = int(settings.width * t / total)
        d.rectangle((x - 2, 0, x + 2, 16), fill=accent)
    img.save(out)


def assemble_video(clips: list[Path], frames: list[int], transitions: list[str], audio: Path, out: Path,
                   settings: Settings, work: Path, progress: tuple[list[float], str] | None = None,
                   watermark: tuple[Path, str] | None = None) -> None:
    fps = settings.fps
    inputs: list[str] = []
    graph: list[str] = []
    for i, clip in enumerate(clips):
        inputs += ["-i", str(clip)]
        graph.append(f"[{i}:v]settb=AVTB,fps={fps},format=yuv420p[v{i}]")
    last = "v0"
    start = 0.0
    for i in range(1, len(clips)):
        start += frames[i - 1] / fps
        kind, expr, dur = transition(transitions[i])
        dur = max(1 / fps, round(dur * fps) / fps)
        extra = f":expr='{expr}'" if expr else ""
        graph.append(f"[{last}][v{i}]xfade=transition={kind}:duration={dur:.4f}:offset={start:.4f}{extra}[x{i}]")
        last = f"x{i}"
    total = sum(frames) / fps
    n = len(clips)
    inputs += ["-i", str(audio)]
    if progress:
        chapters, accent = progress
        ticks = work / "chapter_ticks.png"
        chapter_ticks_png(chapters, total, ticks, settings, accent)
        inputs += ["-loop", "1", "-t", f"{total:.3f}", "-i", str(ticks)]
        graph += [
            f"[{n + 1}:v]format=rgba[ticks]",
            f"color=c=0x{accent.lstrip('#')}:s={settings.width}x8:r={fps}:d={total:.3f},format=rgba[bar]",
            f"[{last}][ticks]overlay=0:H-16[pt]",
            f"[pt][bar]overlay=x='-w+w*t/{total:.3f}':y=H-8:eval=frame[vout]",
        ]
    else:
        graph.append(f"[{last}]null[vout]")
    if watermark:
        logo, corner = watermark
        inputs += ["-i", str(logo)]
        li = n + (2 if progress else 1)
        lw = int(settings.width * 0.09)
        pad = int(min(settings.width, settings.height) * 0.035)
        xy = {"top-left": f"{pad}:{pad}", "top-right": f"W-w-{pad}:{pad}", "bottom-left": f"{pad}:H-h-{pad}",
              "bottom-right": f"W-w-{pad}:H-h-{pad}"}.get(corner, f"W-w-{pad}:{pad}")
        graph[-1] = graph[-1].replace("[vout]", "[prelogo]")
        graph += [f"[{li}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa=0.85[logo]", f"[prelogo][logo]overlay={xy}[vout]"]
    script = work / "assemble.graph.txt"
    script.write_text(";".join(graph))
    tmp = out.with_suffix(".part.mp4")
    run([
        "ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex_script", str(script),
        "-map", "[vout]", "-map", f"{n}:a", *_codec(settings), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(tmp),
    ])
    tmp.rename(out)


def concat_wavs(paths: list[Path], out: Path, work: Path) -> None:
    lst = work / f"{out.stem}.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in paths))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)])


def mix_audio(narration: Path, fx: Path, music: Path | None, out: Path, music_volume: float, looped: bool) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(narration), "-i", str(fx)]
    loudnorm = "loudnorm=I=-14:TP=-1.5:LRA=11"
    if music:
        cmd += (["-stream_loop", "-1"] if looped else []) + ["-i", str(music)]
        graph = (
            f"[0:a]asplit=2[n1][n2];[2:a]aresample=48000,aformat=channel_layouts=stereo,volume={music_volume}[m];"
            "[m][n1]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=500[duck];"
            f"[n2][duck][1:a]amix=inputs=3:duration=first:normalize=0,{loudnorm}[a]"
        )
    else:
        graph = f"[0:a][1:a]amix=inputs=2:duration=first:normalize=0,{loudnorm}[a]"
    cmd += ["-filter_complex", graph, "-map", "[a]", "-ar", "48000", "-c:a", "pcm_s16le", str(out)]
    run(cmd)


def srt_time(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def chapter_time(seconds: float) -> str:
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def make_thumbnail(background: Path, text: str, out: Path, settings: Settings) -> None:
    img = Image.open(background).convert("RGB")
    img = img.resize((1280, int(img.height * 1280 / img.width)))
    if img.height < 720:
        img = img.resize((int(img.width * 720 / img.height), 720))
    left, top = (img.width - 1280) // 2, (img.height - 720) // 2
    img = img.crop((left, top, left + 1280, top + 720))
    shade = Image.new("L", (1280, 720))
    sd = ImageDraw.Draw(shade)
    for xpos in range(1280):
        sd.line([(xpos, 0), (xpos, 720)], fill=int(190 * max(0.0, 1 - xpos / 800)))
    img.paste(Image.new("RGB", img.size, "black"), mask=shade.filter(ImageFilter.GaussianBlur(20)))
    draw = ImageDraw.Draw(img)
    words = text.upper()
    size = 150
    while size > 60:
        font = _font(settings.thumbnail_font, size)
        lines = textwrap.wrap(words, width=max(6, int(14 * 150 / size)))
        widths = [draw.textbbox((0, 0), ln, font=font, stroke_width=8)[2] for ln in lines]
        if max(widths) <= 740 and len(lines) * size * 1.05 <= 620:
            break
        size -= 8
    y = (720 - len(lines) * size * 1.05) / 2
    for i, line in enumerate(lines):
        fill = "#FFD400" if i == len(lines) - 1 and len(lines) > 1 else "white"
        draw.text((50, y + i * size * 1.05), line, font=font, fill=fill, stroke_width=8, stroke_fill="black")
    img.save(out, quality=92)


def make_short(final: Path, start: float, end: float, title: str, out: Path, settings: Settings, work: Path) -> None:
    title_png = work / "short_title.png"
    font = _font(settings.thumbnail_font, 92)
    lines = textwrap.wrap(title.upper(), width=18)
    img = Image.new("RGBA", (1080, 140 * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        w = d.textlength(line, font=font)
        d.text(((1080 - w) / 2, 20 + i * 140), line, font=font, fill="white", stroke_width=8, stroke_fill="black")
    img.save(title_png)
    run([
        "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(final), "-i", str(title_png),
        "-filter_complex",
        "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:2,"
        "eq=brightness=-0.15[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2+80[v1];[v1][1:v]overlay=0:180[v]",
        "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out),
    ])
