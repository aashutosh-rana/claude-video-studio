import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _env(name: str, default: str) -> str:
    return os.environ.get(name) or default


FORMATS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}


@dataclass
class Settings:
    voice: str = field(default_factory=lambda: _env("VOICE", "Charon"))
    tts_model: str = field(default_factory=lambda: _env("TTS_MODEL", "gemini-3.8-flash-tts"))
    voice_style: str = field(
        default_factory=lambda: _env(
            "VOICE_STYLE", "warm, wise elderly professor telling a gripping true story; measured pace, gentle gravitas, a hint of dry humour"
        )
    )
    pexels_api_key: str = field(default_factory=lambda: os.environ.get("PEXELS_API_KEY", ""))
    caption_font: str = field(
        default_factory=lambda: _env("CAPTION_FONT", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    )
    thumbnail_font: str = field(
        default_factory=lambda: _env("THUMBNAIL_FONT", "/System/Library/Fonts/Supplemental/Impact.ttf")
    )
    video_encoder: str = field(default_factory=lambda: _env("VIDEO_ENCODER", "libx264"))
    width: int = 1920
    height: int = 1080
    fps: int = 30
    workers: int = field(default_factory=lambda: int(_env("WORKERS", "4")))
    projects_dir: Path = field(default_factory=lambda: Path(_env("PROJECTS_DIR", "projects")))
