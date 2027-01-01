"""Eigenes Sounddesign: Effekte und Musik werden synthetisiert (keine fremden Lizenzen)."""
import wave

import numpy as np

SR = 48000
_rng = np.random.default_rng(42)


def t_(d):
    return np.arange(int(d * SR)) / SR


def noise(d):
    return _rng.standard_normal(int(d * SR))


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X = np.fft.rfft(x)
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    y = np.fft.irfft(X, len(x))
    return y / (np.max(np.abs(y)) + 1e-9)


def env(x, a=0.005, r=0.05):
    n = len(x)
    e = np.ones(n)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[n - nr:] *= np.linspace(1, 0, nr)
    return x * e


def sweep(f0, f1, d):
    t = t_(d)
    f = f0 * (f1 / f0) ** (t / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def whoosh():
    d = 0.5
    shape = np.sin(np.pi * t_(d) / d) ** 2
    return (band(noise(d), 300, 1500) * (1 - t_(d) / d) + band(noise(d), 1500, 7000) * t_(d) / d) * shape * 0.6


def pop():
    return env(sweep(280, 950, 0.11) * np.exp(-t_(0.11) * 22), 0.002) * 0.8


def boing():
    t = t_(0.55)
    return env(np.sin(2 * np.pi * np.cumsum(190 + 110 * np.sin(2 * np.pi * 13 * t) * np.exp(-t * 5)) / SR) * np.exp(-t * 4)) * 0.6


def drip():
    return env(sweep(500, 1500, 0.09) * np.exp(-t_(0.09) * 30), 0.002) * 0.5


def splash():
    d = 1.4
    t = t_(d)
    x = band(noise(d), 250, 6000) * np.exp(-t * 4) + band(noise(d), 40, 220) * np.exp(-t * 6)
    return env(x, 0.004, 0.3) * 0.8


def bubbles():
    out = np.zeros(int(1.6 * SR))
    for _ in range(30):
        f, at = _rng.uniform(250, 900), _rng.uniform(0, 1.4)
        b = env(sweep(f, f * 1.9, 0.07), 0.01, 0.03) * _rng.uniform(0.15, 0.5)
        i = int(at * SR)
        out[i:i + len(b)] += b[:len(out) - i]
    return out * 0.6


def sonar():
    t = t_(1.2)
    return env(np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 4), 0.003) * 0.25


def creak():
    t = t_(0.9)
    saw = 2 * ((np.cumsum(70 + 35 * np.sin(2 * np.pi * 1.7 * t) + 8 * _rng.standard_normal(len(t))) / SR) % 1) - 1
    return env(band(saw, 250, 1600), 0.1, 0.2) * 0.35


def hit():
    t = t_(0.9)
    return env(sweep(140, 45, 0.9) * np.exp(-t * 4) + band(noise(0.9), 50, 400) * np.exp(-t * 12) * 0.5, 0.002) * 0.9


def spray():
    d = 1.6
    return env(band(noise(d), 1800, 9000) * (0.8 + 0.2 * np.sin(2 * np.pi * 19 * t_(d))), 0.03, 0.4) * 0.35


def thud():
    t = t_(0.35)
    return env(sweep(150, 50, 0.35) * np.exp(-t * 11) + band(noise(0.35), 100, 900) * np.exp(-t * 30) * 0.4, 0.002) * 0.9


def ding():
    t = t_(1.2)
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1318, 1), (2637, 0.35), (3951, 0.12)))
    return env(x * np.exp(-t * 3.5), 0.002, 0.2) * 0.25


def siren():
    t = t_(4.0)
    f = 520 + 260 * np.sin(2 * np.pi * 0.45 * t - np.pi / 2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return env(np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph), 0.5, 0.9) * 0.22


def knock():
    out = np.zeros(int(1.2 * SR))
    for i in range(3):
        t = t_(0.3)
        put(out, env(sweep(190, 80, 0.3) * np.exp(-t * 16) + band(noise(0.3), 300, 2500) * np.exp(-t * 40) * 0.6, 0.002), i * 0.33)
    return out * 0.95


def heartbeat():
    out = np.zeros(int(0.9 * SR))
    for at, gain in ((0.0, 1.0), (0.22, 0.65)):
        t = t_(0.2)
        put(out, env(sweep(85, 45, 0.2) * np.exp(-t * 18), 0.004), at, gain)
    return out * 0.9


def alert():
    out = np.zeros(int(1.4 * SR))
    for i in range(6):
        put(out, env(np.sin(2 * np.pi * (960 if i % 2 else 760) * t_(0.18)), 0.005, 0.02), i * 0.22, 0.35)
    return out


def boom():
    d = 3.0
    t = t_(d)
    return env(band(noise(d), 20, 160) * np.exp(-t * 1.1) + sweep(70, 25, d) * np.exp(-t * 1.5), 0.03, 0.8) * 0.9


def tick():
    t = t_(0.06)
    return env(np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 90) + band(noise(0.06), 2000, 8000) * np.exp(-t * 140) * 0.6, 0.001) * 0.5


def riser(d=1.1):
    k = t_(d) / d
    return env((sweep(180, 1400, d) * 0.35 + band(noise(d), 800, 6000) * 0.65) * k ** 2.5, 0.05, 0.02) * 0.55


def impact():
    t = t_(1.1)
    return env(sweep(110, 32, 1.1) * np.exp(-t * 4.5) + band(noise(1.1), 60, 900) * np.exp(-t * 18) * 0.5, 0.002, 0.2) * 0.9


def tension(plan, n):
    """Spannungsspur: tickende Uhr, Anschwellen vor und Schlag auf jedem Schnitt."""
    buf = np.zeros(n)
    cuts = [s["start"] for s in plan["scenes"]]
    for s in plan["scenes"]:
        d = s["frames"] / plan["fps"]
        if s["shot"] in ("teaser", "follow"):
            continue
        urgent = s["shot"] in ("choice", "vote", "latch", "vote_door")
        for at in np.arange(0.0, d - 0.05, 0.5 if urgent else 1.0):
            put(buf, tick(), s["start"] + at, 0.85 if urgent else 0.5)
    for c in cuts[1:]:
        put(buf, riser(), c - 1.1, 0.7)
        put(buf, impact(), c, 0.65)
    return buf


SFX = {f.__name__: f for f in (tick, riser, impact, siren, knock, heartbeat, alert, boom, whoosh, pop, boing, drip, splash, bubbles, sonar, creak, hit, spray, thud, ding)}


def note(semitone):
    return 220.0 * 2 ** (semitone / 12)


def pluck(f, d=0.35):
    t = t_(d)
    x = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (7 + 5 * k)) / k for k in range(1, 6))
    return env(x, 0.003, 0.05)


def pad(freqs, d):
    t = t_(d)
    x = sum(np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.004 * t) for f in freqs)
    return env(x / (len(freqs) * 1.5), min(0.6, d / 3), min(0.8, d / 3))


def put(buf, x, at, gain=1.0):
    i = int(at * SR)
    if 0 <= i < len(buf):
        n = min(len(x), len(buf) - i)
        buf[i:i + n] += x[:n] * gain


def music(mood, dur, variant=0):
    """mood: mischief | build | wonder | ending | none"""
    buf = np.zeros(int(dur * SR))
    shift = (0, 2, -3, 5)[variant % 4]
    if mood == "mischief":
        beat = 0.28
        bass = [0, 7, 0, 7, -2, 5, -4, 3]
        mel = [12, None, 15, 16, None, 19, 15, None]
        for i in range(int(dur / beat) + 1):
            put(buf, pluck(note(bass[i % 8] - 12 + shift)), i * beat, 0.55)
            if mel[i % 8] is not None:
                put(buf, pluck(note(mel[i % 8] + shift), 0.25), i * beat + beat / 2, 0.22)
    elif mood == "build":
        beat = 0.2
        for i in range(int(dur / beat)):
            p = i * beat / dur
            put(buf, pluck(note([0, 4, 7, 12][i % 4] + shift + int(p * 3) * 2), 0.3), i * beat, 0.25 + 0.35 * p)
            if i % 2 == 0:
                put(buf, thud()[:SR // 5], i * beat, 0.25 + 0.2 * p)
    elif mood == "tense":
        put(buf, pad([note(n + shift) / 2 for n in (0, 1, 7)], dur), 0, 0.6)
        for i in range(int(dur / 0.5)):
            put(buf, pluck(note(-24 + shift + (1 if i % 8 >= 6 else 0)), 0.4), i * 0.5, 0.35 + 0.25 * i * 0.5 / dur)
    elif mood == "wonder":
        chords = ([0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 7])
        for i in range(int(dur / 2.2) + 1):
            c = chords[i % 4]
            put(buf, pad([note(n + shift) for n in c], 2.6), i * 2.2, 0.55)
            for k in range(4):
                put(buf, pluck(note(c[k] + 12 + shift), 0.7), i * 2.2 + k * 0.55, 0.16)
    elif mood == "ending":
        for i, n in enumerate((0, 4, 7, 12, 7, 12, 16)):
            put(buf, pluck(note(n + shift), 0.5), i * 0.22, 0.4)
        put(buf, pad([note(n + shift) for n in (0, 4, 7)], max(1.0, dur - 1.6)), 1.6, 0.4)
    return env(buf, 0.02, 0.15)


def ambience(setting, dur):
    if setting == "bunker":
        return env(band(noise(dur), 25, 180), 0.1, 0.1) * 0.12
    if setting == "city":
        return env(band(noise(dur), 60, 900), 0.2, 0.2) * 0.05
    if setting == "underwater":
        x = band(noise(dur), 30, 350) * 0.5
        x *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.4 * t_(dur))[:len(x)]
        return env(x, 0.1, 0.1) * 0.22
    if setting in ("garden", "pond"):
        buf = env(band(noise(dur), 200, 1200), 0.1, 0.1) * 0.025
        for at in np.arange(0.3, dur - 0.3, 1.15):
            f = _rng.uniform(2600, 4200)
            for k in range(int(_rng.integers(2, 4))):
                put(buf, env(sweep(f, f * _rng.uniform(1.1, 1.5), 0.07), 0.01, 0.02), at + k * 0.1, 0.035)
        return buf
    return np.zeros(int(dur * SR))


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) / SR, np.arange(len(x)) / sr, x)
    return x


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def duck_gain(voice, low=0.35):
    """Verstärkungskurve: Musik leiser, solange gesprochen wird."""
    win = int(0.25 * SR)
    loud = (np.abs(voice) > 0.02).astype(float)
    c = np.concatenate(([0.0], np.cumsum(loud)))
    idx = np.arange(len(voice))
    avg = (c[np.minimum(idx + win // 2, len(voice))] - c[np.maximum(idx - win // 2, 0)]) / win
    return 1 - (1 - low) * np.clip(avg * 2.5, 0, 1)


def mix(plan, voice_clips, out_path, variant=0, music_gain=0.28):
    """voice_clips: [(startsekunde, wav-pfad)]. Schreibt Gesamtmix und gibt Kennzahlen zurück."""
    total = sum(s["frames"] for s in plan["scenes"]) / plan["fps"]
    n = int(total * SR)
    voice, mus, fx = np.zeros(n), np.zeros(n), np.zeros(n)
    for at, path in voice_clips:
        put(voice, read_wav(path), at)
    # Aufeinanderfolgende Szenen gleicher Stimmung teilen sich ein Musikstück
    groups = []
    for s in plan["scenes"]:
        d = s["frames"] / plan["fps"]
        if groups and groups[-1][0] == s["mood"]:
            groups[-1][2] += d
        else:
            groups.append([s["mood"], s["start"], d])
    for mood, start, d in groups:
        put(mus, music(mood, d, variant), start)
    for s in plan["scenes"]:
        d = s["frames"] / plan["fps"]
        put(fx, ambience(s["set"], d), s["start"])
        for name, at in s.get("sfx", []):
            if name in SFX:
                put(fx, SFX[name](), s["start"] + at)
        if s.get("shot") == "transform":
            cues = s["cues"]
            for c in cues[2:]:
                put(fx, pop(), s["start"] + c)
            put(fx, whoosh(), s["start"] + cues[1])
    peak = np.max(np.abs(voice)) + 1e-9
    voice *= 0.8 / peak
    g = duck_gain(voice)
    total_mix = voice + mus * g * music_gain + fx * (0.55 + 0.45 * g) * 0.5
    if plan.get("drama"):
        total_mix = total_mix + tension(plan, n) * (0.35 + 0.65 * g) * 0.4
        for s in plan["scenes"]:  # Stille direkt vor dem Knall
            for name, at in s.get("sfx", []):
                if name == "boom":
                    a, b = int((s["start"] + at - 0.35) * SR), int((s["start"] + at) * SR)
                    quiet = total_mix[max(0, a):b] - voice[max(0, a):b]
                    total_mix[max(0, a):b] = voice[max(0, a):b] + quiet * 0.08
    total_mix = np.tanh(total_mix * 1.1) / 1.1
    write_wav(out_path, total_mix)

    def rms(x, mask):
        return float(np.sqrt(np.mean(x[mask] ** 2))) if mask.any() else 0.0

    speaking = np.abs(voice) > 0.02
    ratio = 20 * np.log10(rms(voice, speaking) / (rms(total_mix - voice, speaking) + 1e-9) + 1e-9)
    return {"voice_to_bed_db": float(ratio), "duration": total}
