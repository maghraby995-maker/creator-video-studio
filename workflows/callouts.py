"""Callouts that stay on what they circle (short-010: "حط دواير او هايلايت في الاماكن الي بتكلم عليها").

A phone filming a monitor moves, and camera.py zooms into focus boxes, so a loop drawn at fixed frame pixels slides off
its target. In graphics-plan.src.json a callout names its target on the RAW frame instead: "raw_t" (raw seconds) and
"raw_box" [x, y, w, h] in 1080x1920 raw pixels, read off a gridded raw frame. This tool finds that patch in
camera/base.mp4 at the matching cut time (template matching over scales, since the camera layer zooms), tracks it
frame by frame through the callout, and writes into graphics-plan.json:
  "box": [x, y, w, h]  base pixels at the callout's first frame
  "kf":  [[t, dx, dy, scale, 1], ...]  per frame, seconds from the callout's start (kinetic.py's data-kf)
kinetic.py's callout moves and scales its loop and tag by kf. A weak match (score under MIN_SCORE) is printed: pick
the raw box again on a gridded frame at raw_t.

Run after camera.py and before kinetic.py:  python workflows/callouts.py projects/<job>
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

FPS, HALF = 30, 0.5          # base.mp4 is 30 fps; matching runs at half size
INNER = 0.7                  # the template is the inner 70% of the raw box: zoomed edges can fall off the frame
SCALES = np.arange(0.8, 2.01, 0.04)
SEARCH = 70                  # tracking search radius per frame, half-size pixels
MIN_SCORE, SMOOTH = 0.45, 5  # weakest believable match; moving-average frames on the track
FRAME, EDGE = (1080, 1920), 50   # the short-form frame, and how far inside it a loop's box is kept
HOLD = 0.6                       # under this a tracked frame keeps the last good position (short-010: 0.36 drifted)


def frames(src, t0, dur, scale=None):
    vf = [f"scale={scale[0]}:{scale[1]}"] if scale else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", str(src), "-t", f"{dur:.3f}", "-an",
                        "-vf", ",".join(vf + ["format=gray"]), "-f", "rawvideo", "-"], capture_output=True, check=True)
    w, h = scale if scale else (1080, 1920)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w)


def cut_time(segs, t):
    acc, best = 0.0, None
    for s in segs:
        if s["in"] <= t <= s["out"]:
            return acc + t - s["in"]
        d = min(abs(t - s["in"]), abs(t - s["out"]))
        if best is None or d < best[0]:
            best = (d, acc + (0 if abs(t - s["in"]) < abs(t - s["out"]) else s["out"] - s["in"]))
        acc += s["out"] - s["in"]
    return best[1]


def match(frame, tmpl, scales, near=None):
    """Best (score, scale, centre) of tmpl over scales; near = (cx, cy) limits the search to SEARCH around it."""
    H, W = frame.shape
    best = (-1.0, None, None)
    for s in scales:
        t = cv2.resize(tmpl, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        th, tw = t.shape
        if th >= H or tw >= W or th < 8 or tw < 8:
            continue
        x0, y0 = 0, 0
        reg = frame
        if near is not None:
            x0 = int(max(0, near[0] - tw / 2 - SEARCH))
            y0 = int(max(0, near[1] - th / 2 - SEARCH))
            x1 = int(min(W, near[0] + tw / 2 + SEARCH))
            y1 = int(min(H, near[1] + th / 2 + SEARCH))
            reg = frame[y0:y1, x0:x1]
            if reg.shape[0] <= th or reg.shape[1] <= tw:
                continue
        res = cv2.matchTemplate(reg, t, cv2.TM_CCOEFF_NORMED)
        _, v, _, loc = cv2.minMaxLoc(res)
        if v > best[0]:
            best = (v, s, (x0 + loc[0] + tw / 2, y0 + loc[1] + th / 2))
    return best


def track(job, g, segs, raw):
    x, y, w, h = g["raw_box"]
    rf = frames(raw, g["raw_t"], 0.05, (1080, 1920))[0]  # ffmpeg applies the phone's rotation; the frame is 1080x1920
    rf = cv2.resize(rf, None, fx=HALF, fy=HALF, interpolation=cv2.INTER_AREA)
    ix, iy, iw, ih = [v * HALF for v in (x + w * (1 - INNER) / 2, y + h * (1 - INNER) / 2, w * INNER, h * INNER)]
    tmpl = rf[int(iy):int(iy + ih), int(ix):int(ix + iw)]
    dur = g["end"] - g["start"]
    fr = frames(job / "camera" / "base.mp4", g["start"], dur, (540, 960))
    n = len(fr)
    k0 = int(np.clip(round((cut_time(segs, g["raw_t"]) - g["start"]) * FPS), 0, n - 1))
    score, s0, c0 = match(fr[k0], tmpl, SCALES)
    if c0 is None:
        sys.exit(f"{g['id']}: the raw box found nothing in the camera layer")
    cs, ss, sc = [None] * n, [None] * n, [0.0] * n
    cs[k0], ss[k0], sc[k0] = c0, s0, score
    for rng in (range(k0 + 1, n), range(k0 - 1, -1, -1)):
        prev = k0
        for k in rng:
            v, s, c = match(fr[k], tmpl, ss[prev] * np.array([0.97, 1.0, 1.03]), cs[prev])
            if c is None or v < HOLD:  # lost it (a blur, a glare, a scroll, a row of look-alike cards): hold
                cs[k], ss[k], sc[k] = cs[prev], ss[prev], v
            else:
                cs[k], ss[k], sc[k] = c, s, v
            prev = k
    cx = np.convolve(np.pad([c[0] for c in cs], SMOOTH // 2, mode="edge"), np.ones(SMOOTH) / SMOOTH, mode="valid")
    cy = np.convolve(np.pad([c[1] for c in cs], SMOOTH // 2, mode="edge"), np.ones(SMOOTH) / SMOOTH, mode="valid")
    sz = np.convolve(np.pad(ss, SMOOTH // 2, mode="edge"), np.ones(SMOOTH) / SMOOTH, mode="valid")
    bw, bh = w * sz[0], h * sz[0]  # the full raw box at the base scale, full-size pixels
    x0, y0 = cx[0] / HALF - bw / 2, cy[0] / HALF - bh / 2
    # a zoomed box can run past the frame (short-010: a line of text 1478 px wide): the loop rings what is on screen
    x1, y1 = min(FRAME[0] - EDGE, x0 + bw), min(FRAME[1] - EDGE, y0 + bh)
    x0, y0 = max(EDGE, x0), max(EDGE, y0)
    g["box"] = [round(x0), round(y0), round(x1 - x0), round(y1 - y0)]
    g["kf"] = [[round(k / FPS, 3), round((cx[k] - cx[0]) / HALF, 1), round((cy[k] - cy[0]) / HALF, 1),
                round(sz[k] / sz[0], 4), 1] for k in range(n)]
    return score, s0, float(np.median(sc))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    pp = job / "graphics-plan.json"
    plan = json.loads(pp.read_text(encoding="utf-8-sig"))
    segs = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["segments"]
    raw = job / json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["source"]
    for g in plan["graphics"]:
        if g["move"] == "callout" and g.get("raw_box"):
            score, s, med = track(job, g, segs, raw)
            flag = "  <- weak: pick the raw box again" if score < MIN_SCORE else ""
            print(f"{g['id']}: box {g['box']} at x{s:.2f}, match {score:.2f}, tracked median {med:.2f}{flag}")
    pp.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
