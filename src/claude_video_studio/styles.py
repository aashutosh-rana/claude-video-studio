import json
from copy import deepcopy
from pathlib import Path

STYLES_DIR = Path(__file__).resolve().parents[2] / "styles"

DEFAULTS: dict = {
    "name": "default",
    "description": "",
    "host": "professor",
    "host_defaults": {"first": "full", "last": "full", "default": "corner", "first_fx": [], "last_fx": ["wave_out"]},
    "voice": {"voice": "Charon", "style": "calm, confident narrator; clear and engaging, natural pacing"},
    "theme": {},
    "look": "none",
    "photo_sources": ["pexels", "openverse", "wikimedia"],
    "captions": {"mode": "outline", "size": 60},
    "transitions": {"default": "cut", "section": "fade"},
    "auto_sfx": True,
    "progress_bar": False,
    "chapter_titles": True,
    "music": {"default_mood": "none", "volume": 0.22, "file": None},
    "ambience": "none",
    "wpm": 150,
}


def _merge(base: dict, over: dict) -> dict:
    out = deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def available() -> list[dict]:
    out = []
    for d in sorted(STYLES_DIR.glob("*/style.json")):
        data = json.loads(d.read_text())
        out.append({"name": d.parent.name, "description": data.get("description", "")})
    return out


def load(name: str | None) -> dict:
    if not name:
        return deepcopy(DEFAULTS)
    path = STYLES_DIR / name / "style.json"
    if not path.exists():
        names = ", ".join(s["name"] for s in available())
        raise ValueError(f"Unknown style '{name}'. Available: {names}")
    style = _merge(DEFAULTS, json.loads(path.read_text()))
    style["name"] = name
    guide = STYLES_DIR / name / "guide.md"
    style["guide_path"] = str(guide) if guide.exists() else None
    return style
