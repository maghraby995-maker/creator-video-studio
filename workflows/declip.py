"""Repair a clipped recording -> <media>.declipped.wav (float, same rate and channels), before denoise.py and the bake.

long-03: the creator's mic drove the phone into clipping all through the talk and the intro (~4000 clipped peaks a
minute); the creator heard it as crackle, «طقطقة ... زي ما يكون في مشكلة في المايك». The phone's AAC then smeared each
clipped top into a rippled plateau (1.1-1.45 instead of a flat 1.0), so ffmpeg's adeclip found nothing to repair.

Here a clipped top is a run of samples above THR that lasts at least MIN_RUN samples (a real speech peak is narrower at
48 kHz). Each run is redrawn as a cubic Hermite dome from the slopes just outside it, with its height capped at MAX_GAIN
times the plateau, so the waveform rises and falls through the peak instead of sitting flat. Then the whole file is
scaled to a -1 dBFS peak (the house chain sets the level afterwards).

  python workflows/declip.py <media> [--thr 0.9]   -> <media stem>.declipped.wav, and prints how many tops were redrawn
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

THR, MIN_RUN, EDGE, MAX_GAIN = 0.9, 6, 3, 2.2


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate,channels",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    sr, ch = r.stdout.strip().split(",")[:2]
    return int(sr), int(ch)


def declip(x, thr):
    y = x.copy()
    hot = np.abs(x) > thr
    edges = np.flatnonzero(np.diff(np.concatenate([[0], hot.astype(np.int8), [0]])))
    n = 0
    for a, b in zip(edges[::2], edges[1::2]):  # run [a, b)
        if b - a < MIN_RUN or a < EDGE + 1 or b + EDGE + 1 >= len(x):
            continue
        sign = np.sign(x[a:b].mean())
        p0, p1 = x[a - 1], x[b]
        m0 = (x[a - 1] - x[a - 1 - EDGE]) / EDGE      # slope going in
        m1 = (x[b + EDGE] - x[b]) / EDGE              # slope coming out
        L = b - a + 1
        t = np.arange(1, L) / L
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        dome = h00 * p0 + h10 * L * m0 + h01 * p1 + h11 * L * m1
        plateau = np.abs(x[a:b])
        dome = sign * np.clip(np.abs(dome), plateau, plateau.max() * MAX_GAIN)  # never below the recorded top
        y[a:b] = dome
        n += 1
    return y, n


def main():
    src = Path(sys.argv[1])
    thr = float(sys.argv[sys.argv.index("--thr") + 1]) if "--thr" in sys.argv else THR
    sr, ch = probe(src)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, ch).astype(np.float64)
    out, total = np.empty_like(x), 0
    for c in range(ch):
        out[:, c], n = declip(x[:, c], thr)
        total += n
    out *= 10 ** (-1 / 20) / max(1e-9, np.abs(out).max())
    dst = src.with_name(src.stem + ".declipped.wav")
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-i", "-",
                        "-c:a", "pcm_f32le", str(dst)], input=out.astype(np.float32).tobytes(), check=True)
    mins = len(x) / sr / 60
    print(f"declipped: {dst} ({total} clipped tops redrawn, {total / ch / mins:.0f} a minute per channel)")


if __name__ == "__main__":
    main()
