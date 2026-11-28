import io
import re
import subprocess
import threading
import time
from pathlib import Path

import httpx
from PIL import Image

from .config import Settings
from .media import retry

USER_AGENT = "claude-video-studio/0.1 (https://github.com/; open-source YouTube video tool)"
MIN_WIDTH = 1600


class NoPhotoFound(Exception):
    pass


class PhotoFetcher:
    def __init__(self, settings: Settings, used: set[str] | None = None):
        self.settings = settings
        self.http = httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": USER_AGENT})
        self.used = used or set()
        self.lock = threading.Lock()
        self.commons_lock = threading.Lock()

    def _claim(self, candidates: list[dict]) -> dict | None:
        with self.lock:
            for c in candidates:
                if c["id"] not in self.used:
                    self.used.add(c["id"])
                    return c
        return None

    def _pexels(self, query: str) -> list[dict]:
        if not self.settings.pexels_api_key:
            return []
        r = self.http.get(
            "https://api.pexels.com/v1/search",
            params={"query": query, "orientation": "landscape", "size": "large", "per_page": 30},
            headers={"Authorization": self.settings.pexels_api_key},
        )
        r.raise_for_status()
        return [
            {
                "id": f"pexels:{p['id']}",
                "url": p["src"]["original"],
                "credit": f"Photo by {p['photographer']} on Pexels ({p['url']})",
                "attribution_required": False,
            }
            for p in r.json().get("photos", [])
            if p["width"] >= MIN_WIDTH and p["width"] > p["height"]
        ]

    def _openverse(self, query: str) -> list[dict]:
        r = self.http.get(
            "https://api.openverse.org/v1/images/",
            params={
                "q": query, "license_type": "commercial,modification", "aspect_ratio": "wide",
                "size": "large", "mature": "false", "page_size": 20,
            },
        )
        r.raise_for_status()
        out = []
        for p in r.json().get("results", []):
            if (p.get("width") or 0) < MIN_WIDTH:
                continue
            license_name = f"{p['license'].upper()} {p.get('license_version') or ''}".strip()
            out.append({
                "id": f"openverse:{p['id']}",
                "url": p["url"],
                "credit": f"\"{p.get('title') or 'Untitled'}\" by {p.get('creator') or 'unknown'}, "
                          f"{license_name} ({p.get('foreign_landing_url') or p['url']})",
                "attribution_required": p["license"] not in ("cc0", "pdm"),
            })
        return out

    def _commons(self, params: dict) -> list[dict]:
        query = {"action": "query", "format": "json", "prop": "imageinfo",
                 "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 3840, **params}
        with self.commons_lock:
            for attempt in range(6):
                r = self.http.get("https://commons.wikimedia.org/w/api.php", params=query)
                if r.status_code != 429:
                    break
                time.sleep(float(r.headers.get("retry-after", 2 + attempt * 3)))
            time.sleep(0.5)
        r.raise_for_status()
        out = []
        for page in (r.json().get("query", {}).get("pages") or {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            if info.get("mime") not in ("image/jpeg", "image/png", "image/webp", "image/tiff"):
                continue
            meta = info.get("extmetadata", {})
            license_name = re.sub("<[^>]+>", "", meta.get("LicenseShortName", {}).get("value", "")).strip()
            if not re.search(r"public domain|no restrictions|cc0|cc[- ]by|pd|godl|ogl", license_name, re.I):
                continue
            if re.search(r"\bnc\b|\bnd\b|non-?commercial|no-?deriv", license_name, re.I):
                continue
            artist = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "unknown")).strip()
            out.append({
                "id": f"commons:{page.get('pageid')}",
                "url": info.get("thumburl") or info.get("url"),
                "width": info.get("width", 0),
                "credit": f"\"{page.get('title', '').removeprefix('File:')}\" by {artist[:80]}, {license_name} "
                          f"(Wikimedia Commons: {info.get('descriptionurl', '')})",
                "attribution_required": not re.search(r"public domain|no restrictions|cc0|^pd", license_name, re.I),
            })
        return out

    def _wikimedia(self, query: str) -> list[dict]:
        found = self._commons({
            "generator": "search", "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 20,
        })
        return [c for c in found if c["width"] >= 1000]

    def commons_file(self, title: str, out: Path) -> dict:
        title = title if title.startswith("File:") else f"File:{title}"
        found = self._commons({"titles": title})
        if not found:
            raise NoPhotoFound(title)
        pick = found[0]
        with self.lock:
            self.used.add(pick["id"])
        retry(lambda: self._download(pick["url"], out), attempts=3)
        return {k: pick[k] for k in ("id", "credit", "attribution_required")}

    def _download(self, url: str, out: Path) -> None:
        for attempt in range(5):
            r = self.http.get(url)
            if r.status_code != 429:
                break
            time.sleep(float(r.headers.get("retry-after", 2 + attempt * 3)))
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        if img.width > 3840:
            img = img.resize((3840, round(img.height * 3840 / img.width)), Image.LANCZOS)
        tmp = out.with_suffix(".part")
        img.save(tmp, format="JPEG", quality=92)
        tmp.rename(out)

    def photo(self, query: str, out: Path, sources: list[str] | None = None) -> dict:
        words = query.split()
        queries = [query] + ([" ".join(words[:2])] if len(words) > 2 else [])
        table = {"pexels": self._pexels, "openverse": self._openverse, "wikimedia": self._wikimedia}
        order = [table[s] for s in (sources or ["pexels", "openverse", "wikimedia"]) if s in table]
        for q in queries:
            for source in order:
                try:
                    candidates = retry(lambda: source(q), attempts=3)
                except httpx.HTTPError:
                    continue
                while (pick := self._claim(candidates)) is not None:
                    try:
                        retry(lambda: self._download(pick["url"], out), attempts=2)
                        return {k: pick[k] for k in ("id", "credit", "attribution_required")}
                    except Exception:
                        candidates = [c for c in candidates if c["id"] != pick["id"]]
        raise NoPhotoFound(query)


def rasterize_svg(svg: Path, out: Path, width: int, height: int) -> None:
    tmp = out.with_suffix(".part")
    proc = subprocess.run(
        ["rsvg-convert", "-w", str(width), "-h", str(height), "-f", "png", "-o", str(tmp), str(svg)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{svg.name} failed to render: {proc.stderr.strip()[-500:]}")
    tmp.rename(out)
