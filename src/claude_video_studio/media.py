import random
import re
import subprocess
import time
import wave
from pathlib import Path


def retry(fn, attempts: int = 4):
    for attempt in range(attempts):
        try:
            return fn()
        except Exception:
            if attempt == attempts - 1:
                raise
            time.sleep(min(30, 2**attempt * 2) + random.random())


def to_wav(src: Path, out: Path) -> None:
    tmp = out.with_suffix(".part.wav")
    proc = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(tmp)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Could not convert {src.name}: {proc.stderr[-500:]}")
    tmp.rename(out)


def audio_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def silences(path: Path, noise_db: int = -35, min_len: float = 0.25) -> list[float]:
    proc = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(path), "-af", f"silencedetect=noise={noise_db}dB:d={min_len}",
         "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(m) for m in re.findall(r"silence_start: ([\d.]+)", proc.stderr)]
    ends = [float(m) for m in re.findall(r"silence_end: ([\d.]+)", proc.stderr)]
    return [(s + e) / 2 for s, e in zip(starts, ends)]


class QuotaExhausted(Exception):
    pass


def api_keys() -> list[str]:
    import os

    keys = [k.strip() for k in os.environ.get("GEMINI_API_KEYS", "").split(",") if k.strip()]
    if not keys and os.environ.get("GEMINI_API_KEY"):
        keys = [os.environ["GEMINI_API_KEY"].strip()]
    return keys


class ApiVoice:
    def __init__(self, voice: str, style: str, model: str):
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError("Install the API extra: uv sync --extra api") from exc
        import threading

        keys = api_keys()
        if not keys:
            raise RuntimeError("Set GEMINI_API_KEY (or GEMINI_API_KEYS=key1,key2) in .env")
        self.voice, self.style, self.model = voice, style, model
        self.clients = [genai.Client(api_key=k, http_options={"api_version": "v1beta"}) for k in keys]
        self.active = 0
        self.lock = threading.Lock()

    def _client(self):
        with self.lock:
            if self.active >= len(self.clients):
                raise QuotaExhausted("All Gemini API keys are out of quota")
            return self.active, self.clients[self.active]

    def speech(self, text: str, out: Path, voice: str | None = None, style: str | None = None) -> None:
        import base64
        import io

        voice, style = voice or self.voice, style or self.style

        def call():
            idx, client = self._client()
            try:
                interaction = client.interactions.create(
                    model=self.model,
                    input=[{"type": "user_input", "content": [{
                        "type": "text", "text": text,
                        "annotations": [{"type": "speech_metadata", "style": style}],
                    }]}],
                    response_format={"type": "audio"},
                    generation_config={"speech_config": [{"voice": voice}]},
                )
            except Exception as exc:
                code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
                if code == 429 or "RESOURCE_EXHAUSTED" in str(exc):
                    with self.lock:
                        if self.active == idx:
                            self.active += 1
                raise
            if getattr(interaction, "output_audio", None) is None:
                raise RuntimeError("TTS returned no audio")
            return base64.b64decode(interaction.output_audio.data)

        last: Exception | None = None
        for attempt in range(len(self.clients) + 4):
            try:
                data = call()
                break
            except QuotaExhausted:
                raise
            except Exception as exc:
                last = exc
                time.sleep(min(30, 2 ** attempt) + random.random())
        else:
            raise RuntimeError(f"TTS failed: {last}")
        if not data.startswith(b"RIFF"):
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(data)
            data = buf.getvalue()
        tmp = out.with_suffix(".part.wav")
        tmp.write_bytes(data)
        tmp.rename(out)
