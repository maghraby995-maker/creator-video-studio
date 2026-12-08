"""Synthesize the house SFX pack into assets/sfx/ (original, royalty-free, no downloads).

Names match presets/*/sfx.json. Each file is 48 kHz stereo, normalized so its loudest 100 ms
sits at REF_RMS_DB (peak capped at -1 dBFS); the level against speech is applied later from sfx.json.
Usage: python workflows/synth-sfx.py [--force]
"""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
REF_RMS_DB = -15.0
OUT = Path(__file__).resolve().parents[1] / "assets" / "sfx"
rng = np.random.default_rng(7)


def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def sweep_lowpass(x, f0, f1):
    """One-pole low-pass whose cutoff glides f0 -> f1 (log), sample by sample."""
    fc = np.geomspace(f0, f1, len(x))
    a = np.exp(-2 * np.pi * fc / SR)
    y, prev = np.empty_like(x), 0.0
    for i in range(len(x)):
        prev = (1 - a[i]) * x[i] + a[i] * prev
        y[i] = prev
    return y


def env(n, attack, release, curve=2.0):
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    e[:a] = np.linspace(0, 1, a) ** curve
    e[n - r:] = np.linspace(1, 0, r) ** curve
    return e


def pan(mono, start, end):
    """Constant-power pan glide, -1 = left, +1 = right."""
    p = np.linspace(start, end, len(mono))
    ang = (p + 1) * np.pi / 4
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1)


def whoosh(dur, rise):
    n = int(SR * dur)
    noise = rng.standard_normal(n)
    f0, f1 = (300, 6000) if rise else (6000, 300)
    body = sweep_lowpass(noise, f0, f1) - 0.6 * sweep_lowpass(noise, f0 / 4, f1 / 4)
    e = env(n, dur * (0.75 if rise else 0.15), dur * (0.25 if rise else 0.85))
    return pan(body * e, -0.6, 0.4) if rise else pan(body * e, 0.4, -0.6)


def pop():
    t = t_axis(0.12)
    f = 1100 * np.exp(-t * 18) + 380
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38)
    click = rng.standard_normal(len(t)) * np.exp(-t * 900) * 0.3
    return pan(tone + click, 0, 0)


def hit_soft():
    t = t_axis(0.9)
    sub = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t * 5) + 45) / SR) * np.exp(-t * 5.5)
    air = sweep_lowpass(rng.standard_normal(len(t)), 5000, 400) * np.exp(-t * 9) * 0.5
    return pan(sub + air, 0, 0)


def tick_rise():
    dur, ticks = 0.6, 9
    out = np.zeros(int(SR * dur))
    for k in range(ticks):
        start = int(k / ticks * dur * SR * (1 - 0.15 * k / ticks))
        tt = t_axis(0.03)
        blip = np.sin(2 * np.pi * (900 + 110 * k) * tt) * np.exp(-tt * 160)
        out[start:start + len(tt)] += blip[: len(out) - start] * (0.55 + 0.45 * k / ticks)
    return pan(out, 0, 0)


def swipe():
    n = int(SR * 0.28)
    body = rng.standard_normal(n)
    body = body - sweep_lowpass(body, 2500, 800)          # high-passed noise
    return pan(body * env(n, 0.05, 0.2), -0.8, 0.8)


def switch():
    """A wall light switch: a plastic snap, then the rocker landing ~18 ms later."""
    out = np.zeros(int(SR * 0.12))
    for at, gain, f in ((0.0, 1.0, 2400), (0.018, 0.6, 1700)):
        tt = t_axis(0.04)
        snap = rng.standard_normal(len(tt)) * np.exp(-tt * 420)
        snap = snap - sweep_lowpass(snap, 900, 900)           # thin and plasticky, no thump
        body = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 260) * 0.5
        s = int(at * SR)
        out[s:s + len(tt)] += (snap + body) * gain
    return pan(out, 0, 0)


def boom():
    """Cinematic sub drop with a dark air tail, for a reveal (the room lights changing)."""
    t = t_axis(2.2)
    sub = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 2.2) + 32) / SR) * np.exp(-t * 2.0)
    knock = np.sin(2 * np.pi * 140 * t) * np.exp(-t * 30) * 0.6
    air = sweep_lowpass(rng.standard_normal(len(t)), 3000, 150) * np.exp(-t * 2.6) * 0.35
    return pan(sub + knock + air, 0, 0)


def riser():
    """Noise and a gliding tone that swell into the cut; the peak is the last sample."""
    dur = 1.4
    n = int(SR * dur)
    t = t_axis(dur)
    noise = sweep_lowpass(rng.standard_normal(n), 400, 9000)
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(180, 900, n)) / SR) * 0.35
    e = (t / dur) ** 2.5
    return pan((noise + tone) * e, -0.3, 0.3)


def atmos():
    """A low pad under a no-speech intro: soft fifth with slow breathing, fades both ends."""
    dur = 10.0
    n = int(SR * dur)
    t = t_axis(dur)
    pad = sum(np.sin(2 * np.pi * f * t + p) * a for f, a, p in ((55, 1.0, 0), (82.4, 0.5, 1), (110, 0.35, 2)))
    pad = pad * (0.8 + 0.2 * np.sin(2 * np.pi * 0.25 * t))
    hiss = sweep_lowpass(rng.standard_normal(n), 1200, 1200) * 0.08
    return pan((pad + hiss) * env(n, 1.0, 1.5, 1.0), 0, 0)


def loudest_rms(x):
    win = int(0.1 * SR)
    m = x.mean(1)
    return max(np.sqrt(np.mean(m[i:i + win] ** 2)) for i in range(0, max(1, len(m) - win), win // 4))


def write(name, x):
    x = x * 10 ** (REF_RMS_DB / 20) / (loudest_rms(x) + 1e-12)
    x = x * min(1.0, 10 ** (-1 / 20) / (np.abs(x).max() + 1e-12))
    pcm = (x * 32767).astype("<i2")
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"{name:16} {len(x) / SR:4.2f}s")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pack = {
        "whoosh-in.wav": lambda: whoosh(0.55, True),
        "whoosh-out.wav": lambda: whoosh(0.45, False),
        "pop.wav": pop,
        "hit-soft.wav": hit_soft,
        "tick-rise.wav": tick_rise,
        "swipe.wav": swipe,
        "switch.wav": switch,
        "boom.wav": boom,
        "riser.wav": riser,
        "atmos.wav": atmos,
    }
    for name, make in pack.items():
        if (OUT / name).exists() and "--force" not in sys.argv:
            print(f"{name:16} exists (use --force)")
            continue
        write(name, make())


if __name__ == "__main__":
    main()
