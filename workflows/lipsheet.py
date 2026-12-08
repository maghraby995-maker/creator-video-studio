"""Lip-sync check sheet: mouth close-ups around ب/م stop closures, early, middle and late in the take.

Automatic lip-sync meters failed on a bearded, backlit face (short-02: correlations near zero), but reading the frames
works: on a ب or م the lips must be shut while the sound has its stop gap. The sheet labels each frame with its time
on the raw and marks the frames inside the gap in red, so you can read "lips shut N ms after the gap" by eye, at
several points, and tell a fixed offset from a drift. Write the result to the job's sync.json (camera.py reads it).

  python workflows/lipsheet.py projects/<job> [picks=5]   -> projects/<job>/camera/lipsheet.jpg (+ the times printed)
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

W, H = 1080, 1920


def stop_gaps(raw):
    """(start, end) of dips >= 14 dB under both sides, 50-140 ms long, inside loud speech (100 Hz envelope)."""
    den = Path(raw).with_name(Path(raw).stem + ".denoised.wav")  # workflows/denoise.py: a rumble fills the stop gaps (short-08)
    src, af = (den, "highpass=f=150,volume=13dB") if den.exists() else (raw, "highpass=f=150")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-af", af,
                        "-f", "s16le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.int16).astype(np.float32)
    e = 20 * np.log10(np.array([np.sqrt(np.mean(x[i:i + 160] ** 2)) + 1 for i in range(0, len(x) - 160, 160)]))
    out, i = [], 20
    while i < len(e) - 20:
        if e[i] < min(e[i - 15:i - 5].max(), e[i + 5:i + 15].max()) - 14 and e[i - 15:i + 15].max() > 70:
            j = i
            while j < len(e) - 1 and e[j + 1] < e[i] + 6:
                j += 1
            k = i
            while k > 0 and e[k - 1] < e[i] + 6:
                k -= 1
            if 5 <= j - k <= 14:
                depth = min(e[max(0, k - 12):k].max(), e[j:j + 12].max()) - e[k:j + 1].min()
                out.append((k / 100, j / 100, depth))
            i = j + 10
        else:
            i += 1
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    picks_n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    raw = job / json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["source"]
    words = json.loads((job / "transcript" / "words.json").read_text(encoding="utf-8-sig"))["words"]
    track = json.loads((job / "camera" / "faces.json").read_text(encoding="utf-8"))["track"]  # from camera.py

    def bilabial(rel):  # the released word starts with ب/م, or has one inside around the release
        for w in words:
            if w["start"] - 0.12 <= rel <= w["end"]:
                t = w["word"].lstrip("و")
                if abs(rel - w["start"]) < 0.12 and t[:1] in "بم":
                    return w["word"]
                if w["start"] + 0.1 < rel and any(c in "بم" for c in t[1:]):
                    return w["word"]
        return None

    gaps = [(a, b, d, bilabial(b)) for a, b, d in stop_gaps(raw)]
    gaps = [g for g in gaps if g[3] and words[0]["start"] < g[0] < words[-1]["end"]]
    span = (words[0]["start"], words[-1]["end"])
    edges = np.linspace(*span, picks_n + 1)
    picks = []
    for lo, hi in zip(edges, edges[1:]):
        inside = sorted([g for g in gaps if lo <= g[0] < hi], key=lambda g: -g[2])
        picks += inside[:1]
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "default=nw=1:nk=1", str(raw)], capture_output=True, text=True)
    a, b = r.stdout.split()[0].split("/")
    fps = float(a) / float(b)
    rows = []
    for k0, j0, depth, word in picks:
        near = [t for t in track if k0 - 1 < t[0] < k0 + 1] or track
        cx, cy, fh = (float(np.median([t[i] for t in near])) for i in (1, 2, 4))
        mx, my = int(cx), int(cy + fh * 0.30)
        tiles = []
        step = max(1, round(fps / 30))  # a 60 fps raw (short-08): every other frame, so 16 tiles still span the gap
        for i in range(int(np.ceil((k0 - 0.25) * fps)), int((j0 + 0.3) * fps) + 1, step):
            rr = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{i / fps + 0.001:.4f}", "-i", str(raw), "-frames:v", "1",
                                 "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
            im = np.frombuffer(rr.stdout, np.uint8).reshape(H, W, 3)
            crop = cv2.resize(im[max(0, my - 60):my + 60, max(0, mx - 100):mx + 100].copy(), (240, 144))
            t = i / fps
            cv2.putText(crop, f"{t:.2f}", (4, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255) if k0 <= t <= j0 else (0, 255, 255), 2)
            tiles.append(crop)
        tiles = (tiles + [np.zeros_like(tiles[0])] * 16)[:16]
        rows += [np.hstack(tiles[:8]), np.hstack(tiles[8:])]  # 8 a row: small enough tiles stay readable
        rows.append(np.zeros((6, 8 * 240, 3), np.uint8))
        print(f"gap {k0:6.2f}-{j0:6.2f} s ({depth:.0f} dB) in '{word}'")
    out = job / "camera" / "lipsheet.jpg"
    cv2.imwrite(str(out), np.vstack(rows))
    print(f"sheet: {out}  (red = the sound's stop gap; lips should be shut on those frames)")


if __name__ == "__main__":
    main()
