import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REMOTION = ROOT / "remotion"
BLENDER_RUNNER = ROOT / "assets" / "blender" / "runner.py"
CUTOUT_SRC = ROOT / "tools" / "cutout.swift"
CUTOUT_BIN = ROOT / ".cache" / "cutout"


class EngineError(RuntimeError):
    pass


def motion_version() -> str:
    h = hashlib.sha1()
    for f in sorted((REMOTION / "src").rglob("*.ts*")):
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


def blender_version() -> str:
    h = hashlib.sha1()
    for f in sorted(BLENDER_RUNNER.parent.glob("*.py")):
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


def code_version() -> str:
    h = hashlib.sha1()
    pkg = Path(__file__).parent
    for name in ("render.py", "host.py", "effects.py", "audio.py", "dialogue.py"):
        h.update((pkg / name).read_bytes())
    for f in sorted((ROOT / "assets" / "characters").rglob("*.svg")):
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


def remotion_ready() -> bool:
    return (REMOTION / "node_modules" / "remotion").exists()


def render_motion(jobs: list[dict], public_dir: Path, work: Path, log=print) -> list[dict]:
    if not jobs:
        return []
    if not remotion_ready():
        raise EngineError("Remotion is not installed. Run: npm --prefix remotion install")
    work.mkdir(parents=True, exist_ok=True)
    jobs_file = work / "motion_jobs.json"
    jobs_file.write_text(json.dumps({"publicDir": str(public_dir.resolve()), "jobs": jobs}, indent=2))
    log(f"Rendering {len(jobs)} motion clip(s) with Remotion...")
    proc = subprocess.run(["node", str(REMOTION / "render.mjs"), str(jobs_file.resolve())], cwd=REMOTION, capture_output=True, text=True)
    errors_file = jobs_file.with_suffix(".errors.json")
    if proc.returncode != 0:
        if errors_file.exists():
            return json.loads(errors_file.read_text())
        raise EngineError(f"Remotion failed:\n{proc.stderr[-3000:]}")
    errors_file.unlink(missing_ok=True)
    return []


def render_blender(script: Path, out: Path, frames: int, fps: int, samples: int = 32, width: int = 1920, height: int = 1080) -> None:
    blender = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    if not Path(blender).exists() and not shutil.which("blender"):
        raise EngineError("Blender not found. Install it from blender.org or `brew install --cask blender`.")
    frames_dir = out.with_suffix("")
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True)
    proc = subprocess.run(
        [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(BLENDER_RUNNER), "--",
         str(script.resolve()), str(frames_dir), str(frames), str(fps), str(samples), str(width), str(height)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        tail = "\n".join(line for line in proc.stdout.splitlines()[-40:] + proc.stderr.splitlines()[-20:])
        raise EngineError(f"Blender failed for {script.name}:\n{tail}")
    tmp = out.with_suffix(".part.mp4")
    proc = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(frames_dir / "f_%04d.png"),
         "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
         "-frames:v", str(frames), "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(tmp)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise EngineError(f"Could not encode Blender frames: {proc.stderr[-800:]}")
    tmp.rename(out)
    shutil.rmtree(frames_dir)


def cutout(image: Path, out: Path) -> None:
    if not CUTOUT_BIN.exists():
        CUTOUT_BIN.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(["swiftc", "-O", str(CUTOUT_SRC), "-o", str(CUTOUT_BIN)], capture_output=True, text=True)
        if proc.returncode != 0:
            raise EngineError(f"Could not build the cutout tool (needs Xcode command line tools): {proc.stderr[-800:]}")
    tmp = out.with_suffix(".part.png")
    proc = subprocess.run([str(CUTOUT_BIN), str(image), str(tmp)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise EngineError(f"No subject found in {image.name}: {proc.stderr.strip()}")
    tmp.rename(out)
