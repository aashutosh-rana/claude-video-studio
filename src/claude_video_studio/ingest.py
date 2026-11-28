import json
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

from . import transcribe as tr
from .engines import ROOT

VISION_SRC = ROOT / "tools" / "vision.swift"
VISION_BIN = ROOT / ".cache" / "vision"
FILLERS = {"um", "umm", "uh", "uhh", "er", "erm", "ah", "hmm", "mm"}


def _vision() -> Path:
    if not VISION_BIN.exists():
        VISION_BIN.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(["swiftc", "-O", str(VISION_SRC), "-o", str(VISION_BIN)], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Could not build the vision tool (needs Xcode command line tools): {proc.stderr[-800:]}")
    return VISION_BIN


def _cache_dir(video: Path) -> Path:
    st = video.stat()
    d = ROOT / ".cache" / "footage" / f"{video.stem}-{int(st.st_mtime)}-{st.st_size}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def probe(video: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                          "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    num, den = d["streams"][0]["r_frame_rate"].split("/")
    return {"width": d["streams"][0]["width"], "height": d["streams"][0]["height"], "fps": float(num) / float(den),
            "duration": float(d["format"]["duration"])}


def faces(video: Path) -> list[dict]:
    out = _cache_dir(video) / "faces.json"
    if not out.exists():
        subprocess.run([str(_vision()), "faces", str(video), str(out), "3"], check=True, capture_output=True)
    return json.loads(out.read_text())["faces"]


def face_center(video: Path, start: float, end: float) -> tuple[float, float] | None:
    rows = [f for f in faces(video) if start <= f["t"] <= end] or faces(video)
    if not rows:
        return None
    xs = sorted(f["x"] for f in rows)
    ys = sorted(f["y"] for f in rows)
    return xs[len(xs) // 2], ys[len(ys) // 2]


def person_matte(video: Path) -> Path:
    d = _cache_dir(video)
    out = d / "matte.mp4"
    if out.exists():
        return out
    frames = d / "matte_frames"
    subprocess.run([str(_vision()), "segment", str(video), str(frames)], check=True, capture_output=True)
    info = probe(video)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", f"{info['fps']:.5f}", "-i", str(frames / "m_%05d.png"),
                    "-vf", f"scale={info['width']}:{info['height']},format=gray", "-c:v", "libx264", "-crf", "16",
                    "-pix_fmt", "yuv420p", str(out)], check=True)
    for f in frames.glob("*.png"):
        f.unlink()
    frames.rmdir()
    return out


def ingest(project_root: Path, video_rel: str, vocabulary: list[str], language: str = "auto",
           max_gap: float = 0.6, drop_fillers: bool = True) -> dict:
    video = project_root / video_rel
    work = project_root / "work" / "ingest"
    work.mkdir(parents=True, exist_ok=True)
    audio = work / f"{video.stem}.wav"
    if not audio.exists():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "48000", str(audio)], check=True)
    words = tr.transcribe(audio, project_root / "work" / "transcripts", language, ", ".join(vocabulary))
    words = tr.apply_vocabulary(words, vocabulary)
    fixes_file = project_root / "transcript_fixes.json"
    fixes = json.loads(fixes_file.read_text()) if fixes_file.exists() else []
    words = tr.apply_fixes(words, fixes)
    flagged = tr.flagged(words)
    kept = [w for w in words if not (drop_fillers and re.sub(r"[^\w]", "", w.text.lower()) in FILLERS)]
    sentences: list[list[tr.Word]] = [[]]
    for w in kept:
        sentences[-1].append(w)
        if re.search(r"[.!?]$", w.text):
            sentences.append([])
    sentences = [s for s in sentences if s]
    scenes = []
    for n, sent in enumerate(sentences, start=1):
        ranges: list[list[float]] = [[max(0.0, sent[0].start - 0.08), sent[0].end]]
        for a, b in zip(sent, sent[1:]):
            if b.start - a.end > max_gap:
                ranges[-1][1] = a.end + 0.12
                ranges.append([b.start - 0.08, b.end])
            else:
                ranges[-1][1] = b.end
        ranges[-1][1] += 0.12
        scenes.append({
            "id": f"t{n:03d}",
            "narration": " ".join(w.text for w in sent),
            "visual": {"kind": "footage", "path": video_rel, "ranges": [[round(a, 3), round(b, 3)] for a, b in ranges]},
        })
    result = {"video": video_rel, "words": [asdict(w) for w in words], "flagged": flagged, "scenes": scenes,
              "removed_fillers": len(words) - len(kept)}
    (work / f"{video.stem}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def words_in_ranges(project_root: Path, video_rel: str, ranges: list[list[float]]) -> list[tuple[str, float, float]]:
    data = json.loads((project_root / "work" / "ingest" / f"{Path(video_rel).stem}.json").read_text())
    out, offset = [], 0.0
    for a, b in ranges:
        for w in data["words"]:
            if w["start"] >= a - 0.01 and w["end"] <= b + 0.05 and re.sub(r"[^\w]", "", w["text"].lower()) not in FILLERS:
                out.append((w["text"], round(w["start"] - a + offset, 3), round(w["end"] - a + offset, 3)))
        offset += b - a
    return out
