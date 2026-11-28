import shutil
import subprocess
import sys
from pathlib import Path

from .engines import REMOTION, ROOT
from .media import api_keys
from .transcribe import MODEL, MODEL_URL

FFMPEG_FILTERS = ("zoompan", "xfade", "sidechaincompress", "loudnorm", "alphamerge", "colorchannelmixer")


def _ok(cmd: list[str]) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return (out.stdout or out.stderr).strip().splitlines()[0] if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return None


def checks() -> list[dict]:
    rows = []

    def add(name: str, ok: bool, detail: str, required: bool, fix: str = ""):
        rows.append({"check": name, "ok": ok, "detail": detail, "required": required, "fix": fix})

    add("python", sys.version_info >= (3, 13), sys.version.split()[0], True, "install Python 3.13+ (uv python install 3.13)")
    ff = _ok(["ffmpeg", "-version"])
    filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout if ff else ""
    missing = [f for f in FFMPEG_FILTERS if f" {f} " not in filters]
    add("ffmpeg", bool(ff) and not missing, ff or "not found" if not missing else f"missing filters: {missing}", True, "brew install ffmpeg")
    add("rsvg-convert", bool(shutil.which("rsvg-convert")), _ok(["rsvg-convert", "--version"]) or "not found", True, "brew install librsvg")
    node = _ok(["node", "--version"])
    add("node", bool(node) and int(node.lstrip("v").split(".")[0]) >= 18, node or "not found", True, "brew install node")
    add("remotion packages", (REMOTION / "node_modules" / "remotion").exists(), str(REMOTION / "node_modules"), True,
        "npm --prefix remotion install")
    add("whisper-cli", bool(shutil.which("whisper-cli")), _ok(["whisper-cli", "--help"]) and "found" or "not found", False,
        "brew install whisper-cpp  (word timing, captions, talking-head)")
    add("whisper model", MODEL.exists(), f"{MODEL.name} (~574 MB)" if MODEL.exists() else "not downloaded", False,
        "studio doctor --fix downloads it")
    add("blender", bool(shutil.which("blender") or Path("/Applications/Blender.app").exists()), "3D scenes", False,
        "brew install --cask blender")
    if sys.platform == "darwin":
        add("swiftc (Mac Vision)", bool(shutil.which("swiftc")), "parallax cut-outs, talking-head mask and face tracking", False,
            "xcode-select --install")
        add("libraqm (Hindi shaping)", Path("/opt/homebrew/lib/libraqm.dylib").exists(), "correct Devanagari captions", False,
            "brew install libraqm")
    add("Gemini API key", bool(api_keys()), "voice via API (else browser flow with Claude in Chrome)", False,
        "add GEMINI_API_KEY to .env and run: uv sync --extra api")
    import os

    add("Pexels API key", bool(os.environ.get("PEXELS_API_KEY")), "extra stock photos (Openverse/Wikimedia work without it)", False,
        "free key at pexels.com/api, add PEXELS_API_KEY to .env")
    return rows


def fix(with_blender: bool = False) -> list[str]:
    done = []
    if sys.platform == "darwin" and shutil.which("brew"):
        pkgs = ["ffmpeg", "librsvg", "node", "whisper-cpp", "libraqm"]
        subprocess.run(["brew", "install", *pkgs], check=False)
        done.append(f"brew install {' '.join(pkgs)}")
        if with_blender:
            subprocess.run(["brew", "install", "--cask", "blender"], check=False)
            done.append("brew install --cask blender")
    if shutil.which("npm") and not (REMOTION / "node_modules" / "remotion").exists():
        subprocess.run(["npm", "--prefix", str(REMOTION), "install"], check=False)
        done.append("npm --prefix remotion install")
    if not MODEL.exists():
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        tmp = MODEL.with_suffix(".part")
        subprocess.run(["curl", "-L", "--fail", "-o", str(tmp), MODEL_URL], check=False)
        if tmp.exists() and tmp.stat().st_size > 500_000_000:
            tmp.rename(MODEL)
            done.append(f"downloaded {MODEL.name}")
    return done


EXAMPLES = ROOT / "examples"
