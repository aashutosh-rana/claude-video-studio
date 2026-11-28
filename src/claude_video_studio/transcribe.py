import difflib
import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from .engines import ROOT

MODEL_NAME = "ggml-large-v3-turbo-q5_0.bin"
MODEL_URL = f"https://huggingface.co/ggerganov/whisper.cpp/resolve/main/{MODEL_NAME}"
MODEL = ROOT / ".cache" / "whisper" / MODEL_NAME
LOW_CONFIDENCE = 0.5


@dataclass
class Word:
    text: str
    start: float
    end: float
    p: float = 1.0
    source: str = "whisper"


def available() -> bool:
    return bool(shutil.which("whisper-cli")) and MODEL.exists()


def _norm(token: str) -> str:
    t = token.lower().replace("’", "'")
    t = re.sub(r"[^\w']+", "", t)
    for a, b in (("our", "or"), ("ise", "ize"), ("tre", "ter")):
        if t.endswith(a) and len(t) > len(a) + 2:
            t = t[: -len(a)] + b
    return t


def _split(text: str) -> list[str]:
    return [w for w in re.split(r"\s+", text.strip()) if w]


def transcribe(audio: Path, cache_dir: Path, language: str = "auto", prompt: str = "") -> list[Word]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(audio.read_bytes() + f"{language}|{prompt}|{MODEL_NAME}".encode()).hexdigest()[:12]
    cached = cache_dir / f"{audio.stem}-{key}.json"
    if cached.exists():
        return [Word(**w) for w in json.loads(cached.read_text())]
    if not available():
        raise RuntimeError("Whisper is not set up. Run `studio doctor --fix` (installs whisper-cpp and the model).")
    wav16 = cache_dir / f"{audio.stem}-{key}.16k.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(audio), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav16)], check=True)
    base = cache_dir / f"{audio.stem}-{key}.raw"
    cmd = ["whisper-cli", "-m", str(MODEL), "-f", str(wav16), "-l", language, "-ojf", "-of", str(base), "-ml", "1", "-sow", "-np"]
    if prompt:
        cmd += ["--prompt", prompt[:800]]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"whisper failed: {proc.stderr[-800:]}")
    raw = Path(f"{base}.json")
    data = json.loads(raw.read_text())
    words: list[Word] = []
    for seg in data.get("transcription", []):
        text = seg.get("text", "").strip()
        toks = [t for t in seg.get("tokens", []) if not t.get("text", "").startswith("[")]
        if not text or not toks:
            continue
        p = min(t.get("p", 1.0) for t in toks)
        start, end = seg["offsets"]["from"] / 1000, seg["offsets"]["to"] / 1000
        if words and not text[0].isalnum() and not text.startswith(("'", "’")) and len(text) <= 2:
            words[-1].text += text
            words[-1].end = end
            continue
        words.append(Word(text, start, end, round(p, 3)))
    cached.write_text(json.dumps([asdict(w) for w in words]))
    wav16.unlink(missing_ok=True)
    raw.unlink(missing_ok=True)
    return words


def apply_vocabulary(words: list[Word], vocabulary: list[str]) -> list[Word]:
    if not vocabulary:
        return words
    vocab = {_norm(v.replace("-", "")): v for v in vocabulary}
    multi = {tuple(_norm(x) for x in re.split(r"[\s-]+", v)): v for v in vocabulary if re.search(r"[\s-]", v)}
    out: list[Word] = []
    i = 0
    while i < len(words):
        merged = False
        for parts, term in multi.items():
            n = len(parts)
            window = [_norm(w.text) for w in words[i : i + n]]
            if n > 1 and len(window) == n and difflib.SequenceMatcher(None, "".join(window), "".join(parts)).ratio() > 0.85:
                tail = re.sub(r"^[\w'’-]+", "", words[i + n - 1].text)
                out.append(Word(term + tail, words[i].start, words[i + n - 1].end, 1.0, "vocabulary"))
                i += n
                merged = True
                break
        if merged:
            continue
        w = words[i]
        key = _norm(w.text)
        match = difflib.get_close_matches(key, list(vocab), n=1, cutoff=0.8)
        if match and key != match[0]:
            tail = re.sub(r"^[\w'’-]+", "", w.text)
            out.append(Word(vocab[match[0]] + tail, w.start, w.end, 1.0, "vocabulary"))
        else:
            out.append(w)
        i += 1
    return out


NUMBER_WORDS = set(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion and "
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth twentieth thirtieth hundredth "
    "point percent".split()
)


def _equivalent(script_part: list[str], heard_part: list[str]) -> bool:
    a, b = "".join(script_part), "".join(heard_part)
    if a and b and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8:
        return True
    has_digits = any(re.search(r"\d", w) for w in heard_part)
    numeric_script = [w for w in script_part if w in NUMBER_WORDS or re.search(r"\d", w)]
    if has_digits and numeric_script:
        rest_s = [w for w in script_part if w not in NUMBER_WORDS and not re.search(r"\d", w)]
        rest_h = [w for w in heard_part if not re.search(r"\d", w)]
        return difflib.SequenceMatcher(None, "".join(rest_s), "".join(rest_h)).ratio() >= 0.6 or not rest_s
    return False


def align(script_text: str, words: list[Word], total: float) -> tuple[list[Word], dict]:
    script = _split(script_text)
    if not script:
        return [], {"matched": 0, "script_words": 0, "missing": [], "extra": []}
    s_norm = [_norm(w) for w in script]
    h_norm = [_norm(w.text) for w in words]
    sm = difflib.SequenceMatcher(None, s_norm, h_norm, autojunk=False)
    times: list[tuple[float, float] | None] = [None] * len(script)
    missing, extra = [], []
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == "equal":
            for k in range(a1 - a0):
                times[a0 + k] = (words[b0 + k].start, words[b0 + k].end)
        elif op == "replace":
            span_s, span_h = a1 - a0, b1 - b0
            hs, he = words[b0].start, words[b1 - 1].end
            weights = [len(s_norm[a0 + k]) + 1 for k in range(span_s)]
            tot, t = sum(weights), hs
            for k in range(span_s):
                d = (he - hs) * weights[k] / tot
                times[a0 + k] = (t, t + d)
                t += d
            if not _equivalent(s_norm[a0:a1], h_norm[b0:b1]):
                missing.append({"script": " ".join(script[a0:a1]), "heard": " ".join(w.text for w in words[b0:b1]), "at": round(hs, 2)})
        elif op == "delete":
            missing.append({"script": " ".join(script[a0:a1]), "heard": "", "at": round(words[b0 - 1].end if b0 else 0.0, 2)})
        elif op == "insert":
            extra.append({"heard": " ".join(w.text for w in words[b0:b1]), "at": round(words[b0].start, 2)})
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        left = times[i - 1][1] if i > 0 else 0.0
        right = times[j][0] if j < len(times) else total
        weights = [len(s_norm[k]) + 1 for k in range(i, j)]
        tot, t = sum(weights), left
        for k in range(i, j):
            d = (right - left) * weights[k - i] / tot
            times[k] = (t, t + d)
            t += d
        i = j
    aligned = [Word(w, round(a, 3), round(b, 3), 1.0, "script") for w, (a, b) in zip(script, times)]
    report = {"matched": sum(1 for op in sm.get_opcodes() if op[0] == "equal" for _ in range(op[2] - op[1])),
              "script_words": len(script), "missing": missing, "extra": extra}
    return aligned, report


def apply_fixes(words: list[Word], fixes: list[dict]) -> list[Word]:
    out = [Word(**asdict(w)) for w in words]
    for fx in fixes:
        if "index" in fx and 0 <= fx["index"] < len(out):
            out[fx["index"]].text = fx["text"]
            out[fx["index"]].source = "claude"
            out[fx["index"]].p = 1.0
        elif "find" in fx:
            target = _split(fx["find"])
            repl = fx["replace"]
            n = len(target)
            i = 0
            while i + n <= len(out):
                if [_norm(w.text) for w in out[i : i + n]] == [_norm(t) for t in target]:
                    out[i : i + n] = [Word(repl, out[i].start, out[i + n - 1].end, 1.0, "claude")]
                i += 1
    return out


def flagged(words: list[Word], threshold: float = LOW_CONFIDENCE, context: int = 4) -> list[dict]:
    out = []
    for i, w in enumerate(words):
        if w.source == "whisper" and w.p < threshold:
            left = " ".join(x.text for x in words[max(0, i - context) : i])
            right = " ".join(x.text for x in words[i + 1 : i + 1 + context])
            out.append({"index": i, "word": w.text, "confidence": w.p, "at": w.start, "context": f"{left} [{w.text}] {right}".strip()})
    return out
