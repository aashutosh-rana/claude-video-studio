import wave
from pathlib import Path

import numpy as np

SR = 48000


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _env(n: int, attack: float, release: float) -> np.ndarray:
    a, r = max(1, int(attack * SR)), max(1, int(release * SR))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, min(a, n))[: min(a, n)]
    if r < n:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 / np.sqrt(1 + (freqs / max(cutoff, 1)) ** 4)
    return np.fft.irfft(spec, n=len(x))


def highpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 / np.sqrt(1 + (max(cutoff, 1) / np.maximum(freqs, 1e-3)) ** 4)
    return np.fft.irfft(spec, n=len(x))


def bandsweep(noise: np.ndarray, f0: float, f1: float, width: float = 0.35) -> np.ndarray:
    n = len(noise)
    block = 2048
    out = np.zeros(n)
    window = np.hanning(block)
    hop = block // 2
    for start in range(0, n, hop):
        seg = noise[start : start + block]
        if len(seg) < block:
            seg = np.pad(seg, (0, block - len(seg)))
        pos = min(1.0, start / max(1, n - 1))
        fc = f0 * (f1 / f0) ** pos
        spec = np.fft.rfft(seg * window)
        freqs = np.fft.rfftfreq(block, 1 / SR)
        gain = np.exp(-0.5 * (np.log(np.maximum(freqs, 1) / fc) / width) ** 2)
        y = np.fft.irfft(spec * gain, n=block)
        end = min(n, start + block)
        out[start:end] += y[: end - start]
    return out


def _norm(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def _stereo(mono: np.ndarray, pan: np.ndarray | float = 0.0) -> np.ndarray:
    pan = np.broadcast_to(pan, mono.shape)
    left = mono * np.cos((pan + 1) * np.pi / 4)
    right = mono * np.sin((pan + 1) * np.pi / 4)
    return np.stack([left, right], axis=1)


def whoosh(seed: int = 0, dur: float = 0.7) -> np.ndarray:
    n = int(dur * SR)
    x = bandsweep(_rng(seed).standard_normal(n), 300, 4000, 0.5)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return _stereo(_norm(x * env, 0.7), np.linspace(-0.7, 0.7, n))


def riser(seed: int = 0, dur: float = 2.5) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 120 * (8 ** (t / dur))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    air = bandsweep(_rng(seed).standard_normal(n), 400, 8000, 0.6)
    env = (t / dur) ** 2.2
    return _stereo(_norm((0.5 * tone + 0.8 * _norm(air)) * env, 0.75))


def boom(seed: int = 0, dur: float = 3.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 30 + 45 * np.exp(-t * 3)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    crack = lowpass(_rng(seed).standard_normal(n), 900) * np.exp(-t * 6)
    return _stereo(_norm(sub + 0.6 * _norm(crack), 0.95))


def impact(seed: int = 0) -> np.ndarray:
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (60 + 80 * np.exp(-t * 20)) * t) * np.exp(-t * 5)
    click = _rng(seed).standard_normal(n) * np.exp(-t * 60)
    return _stereo(_norm(body + 0.5 * click, 0.9))


def tick(dur: float, rate: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    t = np.arange(int(0.03 * SR)) / SR
    click = np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 300) + 0.5 * np.sin(2 * np.pi * 1200 * t) * np.exp(-t * 200)
    k = 0
    while True:
        i = int(k / rate * SR)
        if i >= n:
            break
        seg = click * (1.0 if k % 2 == 0 else 0.7)
        out[i : i + len(seg)] += seg[: n - i]
        k += 1
    return _stereo(out * 0.5)


def typewriter(seed: int = 0, dur: float = 3.0) -> np.ndarray:
    n = int(dur * SR)
    rng = _rng(seed)
    out = np.zeros(n)
    t = np.arange(int(0.04 * SR)) / SR
    pos = 0.0
    while pos < dur - 0.05:
        i = int(pos * SR)
        f = rng.uniform(1800, 3200)
        c = (np.sin(2 * np.pi * f * t) * 0.3 + rng.standard_normal(len(t))) * np.exp(-t * 180)
        out[i : i + len(c)] += c[: n - i] * rng.uniform(0.5, 1.0)
        pos += rng.uniform(0.07, 0.16) + (0.25 if rng.random() < 0.08 else 0)
    return _stereo(_norm(highpass(out, 600), 0.45))


def glitch(seed: int = 0, dur: float = 0.6) -> np.ndarray:
    n = int(dur * SR)
    rng = _rng(seed)
    x = rng.standard_normal(n)
    hold = rng.integers(20, 200)
    x = np.repeat(x[::hold], hold)[:n]
    gate = (np.sin(np.arange(n) / SR * 2 * np.pi * rng.uniform(12, 30)) > 0).astype(float)
    return _stereo(_norm(np.round(x * 4) / 4 * gate * _env(n, 0.01, 0.1), 0.5))


def flash(seed: int = 0, dur: float = 1.2) -> np.ndarray:
    n = int(dur * SR)
    x = highpass(_rng(seed).standard_normal(n), 3000)
    env = np.linspace(0, 1, n) ** 3
    env[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
    return _stereo(_norm(x * env, 0.5))


def heartbeat(seed: int = 0, dur: float = 2.4, bpm: float = 72) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    beat = 60 / bpm
    t = np.arange(int(0.25 * SR)) / SR
    thump = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 22)
    b = 0.0
    while b < dur:
        for off, g in ((0.0, 1.0), (0.18, 0.7)):
            i = int((b + off) * SR)
            out[i : i + len(thump)] += g * thump[: max(0, n - i)]
        b += beat
    return _stereo(_norm(lowpass(out, 200), 0.9))


def stinger(seed: int = 0, dur: float = 2.5) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    hit = boom(seed, dur)[:, 0] * 0.8
    cluster = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((440, 466, 494, 523, 554)))
    screech = highpass(cluster, 300) * np.exp(-t * 1.8) * (1 + 0.3 * np.sin(2 * np.pi * 6 * t))
    return _stereo(_norm(hit + 0.35 * _norm(screech), 0.9))


def creak(seed: int = 0, dur: float = 1.6) -> np.ndarray:
    n = int(dur * SR)
    rng = _rng(seed)
    out = np.zeros(n)
    pos = 0.0
    while pos < dur:
        prog = pos / dur
        rate = 30 + 60 * np.sin(np.pi * prog) + rng.uniform(-8, 8)
        i = int(pos * SR)
        if i < n:
            out[i] += rng.uniform(0.6, 1.0)
        pos += 1 / max(5, rate)
    body = sum(bandsweep(out, f, f * 1.05, 0.12) for f in (420, 900, 1700))
    return _stereo(_norm(body * _env(n, 0.05, 0.2), 0.7))


def thunder(seed: int = 0, dur: float = 5.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    rng = _rng(seed)
    crack = highpass(rng.standard_normal(n), 1500) * np.exp(-t * 9)
    roll = lowpass(rng.standard_normal(n), 120) * np.exp(-t * 0.7) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 0.9 * t)))
    return _stereo(_norm(0.5 * _norm(crack) + _norm(roll), 0.95))


def drone(seed: int = 0, dur: float = 8.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 55 * t) + np.sin(2 * np.pi * 55.7 * t) + 0.3 * np.sin(2 * np.pi * 880.5 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.1 * t))
    return _stereo(_norm(x * _env(n, 2.0, 2.0), 0.6))


def musicbox(seed: int = 0, dur: float = 4.0) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    notes = [1318.5, 1174.7, 1046.5, 987.8, 1046.5, 880.0, 987.8]
    nt = np.arange(int(1.2 * SR)) / SR
    for k, f in enumerate(notes):
        i = int(k * dur / len(notes) * SR)
        tone = (np.sin(2 * np.pi * f * 1.003 * nt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * nt)) * np.exp(-nt * 3.5)
        out[i : i + len(tone)] += tone[: max(0, n - i)]
    return _stereo(_norm(out, 0.45))


SFX = {
    "whoosh": whoosh, "riser": riser, "boom": boom, "impact": impact, "typewriter": typewriter, "glitch": glitch,
    "flash": flash, "heartbeat": heartbeat, "stinger": stinger, "creak": creak, "thunder": thunder, "drone": drone,
    "musicbox": musicbox,
}
LEAD_IN = {"riser": 2.5, "flash": 1.2}


def ambience(kind: str, dur: float, seed: int = 0) -> np.ndarray:
    n = int(dur * SR)
    rng = _rng(seed)
    t = np.arange(n) / SR
    if kind == "wind":
        x = lowpass(rng.standard_normal(n), 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t + rng.random() * 6))
    elif kind == "rain":
        x = highpass(rng.standard_normal(n), 2500) * 0.5
        drops = np.zeros(n)
        idx = rng.integers(0, n, size=int(dur * 40))
        drops[idx] = rng.uniform(0.3, 1, size=len(idx))
        x += lowpass(drops, 3000) * 2
    elif kind == "sea":
        x = lowpass(rng.standard_normal(n), 700) * (0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * t)) ** 2)
    elif kind == "fire":
        x = lowpass(rng.standard_normal(n), 300) * 0.6
        crackle = np.zeros(n)
        idx = rng.integers(0, n, size=int(dur * 25))
        crackle[idx] = rng.uniform(0.3, 1, size=len(idx)) * rng.choice([-1, 1], size=len(idx))
        x += highpass(crackle, 1500) * 3
    elif kind == "rumble":
        x = lowpass(rng.standard_normal(n), 90) * 2
    else:
        return np.zeros((n, 2))
    return _stereo(_norm(x, 0.35) * _env(n, 1.0, 1.0))


NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def _hz(name: str) -> float:
    pitch, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[pitch] + 12 * (octave - 4) - 9) / 12)


def _pad(freqs: list[float], dur: float, bright: float = 0.3) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for k, amp in ((1, 1.0), (2, bright), (3, bright * 0.5), (4, bright * 0.25)):
            for det in (-0.003, 0.003):
                out += amp * np.sin(2 * np.pi * f * k * (1 + det) * t + k)
    return out / len(freqs) * _env(n, min(2.0, dur / 3), min(2.0, dur / 3))


MOODS = {
    "tension": {"chords": [["A1", "E2", "A#2"], ["A1", "E2", "B2"]], "len": 8.0, "bright": 0.45, "pulse": 1.15},
    "sorrow": {"chords": [["A2", "C3", "E3"], ["F2", "A2", "C3"], ["C3", "E3", "G3"], ["G2", "B2", "D3"]], "len": 6.0, "bright": 0.25, "pulse": 0},
    "resolve": {"chords": [["C3", "E3", "G3"], ["G2", "B2", "D3"], ["A2", "C3", "E3"], ["F2", "A2", "C3"]], "len": 5.0, "bright": 0.3, "pulse": 0},
    "wonder": {"chords": [["D3", "A3", "E4"], ["G2", "D3", "A3"], ["B2", "F#3", "C#4"], ["A2", "E3", "B3"]], "len": 6.0, "bright": 0.35, "pulse": 0, "arp": True},
    "investigation": {"chords": [["D2", "A2", "F3"], ["A#1", "F2", "D3"], ["C2", "G2", "E3"], ["A1", "E2", "C#3"]], "len": 5.0, "bright": 0.3, "pulse": 0.5},
}


def music_bed(mood: str, dur: float, seed: int = 0) -> np.ndarray:
    spec = MOODS.get(mood)
    n = int(dur * SR)
    if not spec:
        return np.zeros((n, 2))
    out = np.zeros(n)
    step = spec["len"]
    k, pos = 0, 0.0
    while pos < dur:
        chord = [_hz(c) for c in spec["chords"][k % len(spec["chords"])]]
        seg = _pad(chord, step + 2.0, spec["bright"])
        i = int(pos * SR)
        out[i : i + len(seg)] += seg[: max(0, n - i)]
        pos += step
        k += 1
    t = np.arange(n) / SR
    if spec["pulse"]:
        beat = spec["pulse"]
        thump_t = np.arange(int(0.4 * SR)) / SR
        thump = np.sin(2 * np.pi * 50 * thump_t) * np.exp(-thump_t * 12)
        b = 0.0
        while b < dur:
            i = int(b * SR)
            out[i : i + len(thump)] += 0.6 * thump[: max(0, n - i)]
            b += beat
    if spec.get("arp"):
        rng = _rng(seed)
        b = 0.0
        while b < dur:
            chord = spec["chords"][int(b // step) % len(spec["chords"])]
            f = _hz(chord[rng.integers(0, len(chord))]) * 4
            nt = np.arange(int(0.8 * SR)) / SR
            note = np.sin(2 * np.pi * f * nt) * np.exp(-nt * 4) * 0.25
            i = int(b * SR)
            out[i : i + len(note)] += note[: max(0, n - i)]
            b += 0.5
    out = lowpass(out, 2500)
    wobble = 1 + 0.05 * np.sin(2 * np.pi * 0.07 * t)
    return _stereo(_norm(out * wobble, 0.5) * _env(n, 0.05, 0.05))


def write_wav(path: Path, data: np.ndarray) -> None:
    data = np.clip(data, -1, 1)
    pcm = (data * 32767).astype("<i2")
    tmp = path.with_suffix(".part.wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    tmp.rename(path)


def scene_fx(duration: float, events: list[dict], ambience_kind: str | None, silence_tail: float, seed: int) -> np.ndarray:
    n = int(round(duration * SR))
    out = np.zeros((n, 2))
    if ambience_kind and ambience_kind != "none":
        amb = ambience(ambience_kind, duration, seed)
        out[: len(amb)] += amb[:n] * 0.6
    for k, ev in enumerate(events):
        kind = ev["type"]
        if kind == "tick":
            clip = tick(max(0.1, duration - ev.get("at", 0)), ev.get("rate", 1.0))
        elif kind in SFX:
            clip = SFX[kind](seed + k)
        else:
            continue
        gain = 10 ** (ev.get("gain", 0) / 20)
        start = int(ev.get("at", 0) * SR)
        if start < 0:
            clip = clip[-start:]
            start = 0
        end = min(n, start + len(clip))
        if end > start:
            out[start:end] += clip[: end - start] * gain
    if silence_tail > 0:
        m = int(silence_tail * SR)
        if m < n:
            fade = np.linspace(1, 0, min(int(0.3 * SR), n - m))
            out[n - m - len(fade) : n - m] *= fade[:, None]
        out[max(0, n - m) :] *= 0
    return out


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32767
    data = data.reshape(-1, ch)
    return data if ch == 2 else np.repeat(data, 2, axis=1)
