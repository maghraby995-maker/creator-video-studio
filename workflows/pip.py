"""Screen + face layer for screen-work videos -> projects/<job>/camera/base.mp4 (on the cut timeline).

The canvas comes from the preset's pip.json -> "canvas" (1920x1080 for long-form, presets/youtube/screen-pip/;
1080x1920 for reels cut from one, presets/tiktok/screen-pip/). The face raw may be landscape or portrait: it is
decoded at its own aspect (1920x1080 or 1080x1920) and the box crops it around the tracked face.

The creator records the screen while they work (no sound) and films their face on a camera. This layer puts the
screen recording in a rounded window in the middle of the violet stage, and the face (cut per cuts.json, graded with
the preset LUT) in a small rounded box over it. preview.py uses camera/base.mp4 as the footage when it exists, and
lays the graphics, SFX and intro on top. Numbers: the preset's pip.json (presets/youtube/screen-pip/). Look: its README.

  python workflows/pip.py projects/<job>               # camera/pip-plan.json + camera/base.mp4
  python workflows/pip.py projects/<job> --plan        # the layout timeline only
  python workflows/pip.py projects/<job> --still 65.2  # one frame at cut time 65.2 s -> camera/still.png
  python workflows/pip.py projects/<job> --span 279 339 # only cut 279-339 s -> camera/base.span.mp4 (a look, e.g. an A/B)
  python workflows/pip.py projects/<job> --spec pip.test.json   # another job spec instead of pip.src.json (A/B tests)
  python workflows/pip.py projects/<job> --where 161.5 1643 492 327 86   # where a screen box [x y w h] (screen pixels)
                                                       # shows in the 1920x1080 frame at that cut time (for callouts)

Job spec, projects/<job>/pip.src.json:
  {"screen": "screen/Screen.raw.mp4",
   "screen_map": [{"cut_from": 0, "cut_to": 300.5, "screen_from": 12.0}, ...],   # screen time = screen_from +
                                         # (cut time - cut_from); missing -> screen_offset_s: screen t = raw t + offset
   "screen_offset_s": 0.0,
   "screen_speed": 1.0,                  # optional: the screen runs this much faster than the cut (a long session)
   "looks": [{"at": 125.0, "look": "side", "move": "pop"}],   # optional: replaces the automatic schedule
   "cycle": ["circle-r", "circle-l"],    # optional: the looks the automatic schedule walks through (default pip.json)
   "face": {"head_frac": 0.5, "edge_fill": 0.35},   # optional: pip.json -> face numbers for this shoot; edge_fill
                                         # centres a face at the frame's edge, filling past it with a blur
   "focus": [{"from": 80.0, "to": 92.0, "box": [x, y, w, h], "why": ""}],   # cut seconds, screen pixels: zoom in
   "face_spans": [{"from": 304.5, "to": 313.0, "why": "a promise"}]}   # cut seconds: the full-face look ("face") over
                                         # the automatic schedule, for opinions, stories and calls to act (speaker /
                                         # overlay / cover rhythm, presets/youtube/screen-pip/README.md -> Full face)

The schedule (when looks is not given): the open (the window lands from full frame, the face box pops in), then a new
look from pip.json -> cycle at every scene graphic (switched while the scene covers the frame) and on every minute
mark that had no change within change_quiet_s, snapped to the nearest jump cut within change_snap_s. Each change
uses the next move from pip.json -> moves:
  slide  the box glides on an arc to its new place, the window resizes with it (expo ease-out)
  morph  the same path with an overshoot on the size: a square becomes a circle or a tall card
  pop    the box shrinks away, then pops in at its new place
  flip   the box turns edge-on like a card and opens at its new place
The face box floats a few pixels and its glow follows the voice. A scene graphic (kinetic.py) whips the whole frame
out to the left and back in from the right, like camera.py.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[1]
FPS, W, H = 30, 1920, 1080        # W, H: the canvas, set from pip.json -> canvas in main()
FW, FH = 1920, 1080              # the face frame as decoded (portrait raws: 1080x1920)


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def preset_dir(job):
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    m = re.search(r"\*\*preset:\*\*\s*(presets/[^\s|]+)", run)
    return REPO / (m.group(1) if m else "presets/youtube/screen-pip/")


def probe(path):
    """(width, height) as displayed: a phone raw stored 3840x2160 with a -90 rotation is a 2160x3840 portrait (long-03),
    and ffmpeg autorotates it when decoding."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,start_time:stream_side_data=rotation", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    a, b = s["r_frame_rate"].split("/")
    w, h = int(s["width"]), int(s["height"])
    if any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in s.get("side_data_list", [])):
        w, h = h, w
    return w, h, float(a) / float(b), float(s.get("start_time") or 0.0)


def hex_bgr(h):
    h = h.lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)


def decoder(path, vf, size):
    w, h = size
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE, bufsize=w * h * 3 * 2)
    n = w * h * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                return
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.kill()


class Frames:
    """Frames of a video by index (index i = start + i / fps), decoded in order and restarted with -ss on a jump back or
    far ahead: a reel's cut can put the hook first (long-02 reel 1), so the source time is not always increasing."""

    def __init__(self, path, vf, size, fps, start=0.0):
        self.path, self.vf, self.size, self.fps, self.start = path, vf, size, fps, start
        self.gen, self.i, self.cur = None, -1, None

    def _open(self, idx):
        ss = max(0.0, self.start + idx / self.fps)
        w, h = self.size
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", str(self.path), "-vf", self.vf, "-f", "rawvideo",
                              "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=w * h * 3 * 2)

        def gen():
            try:
                while True:
                    buf = p.stdout.read(w * h * 3)
                    if len(buf) < w * h * 3:
                        return
                    yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            finally:
                p.stdout.close()
                p.kill()
        if self.gen is not None:
            self.gen.close()
        self.gen, self.i = gen(), (int(round((ss - self.start) * self.fps)) - 1 if idx > 0 else -1)

    def at(self, idx):
        idx = max(0, idx)
        if self.gen is None or idx < self.i or idx > self.i + self.fps * 4:
            self._open(idx)
        while self.i < idx:
            nxt = next(self.gen, None)
            if nxt is None:
                break
            self.cur, self.i = nxt, self.i + 1
        return self.cur


def one_frame(path, t, vf, size):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1", "-vf", vf,
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(size[1], size[0], 3)


# ---------- timelines ----------

class Cut:
    def __init__(self, segs):
        self.segs, self.starts, acc = segs, [], 0.0
        for s in segs:
            self.starts.append(acc)
            acc += s["out"] - s["in"]
        self.total = acc

    def src(self, t):  # cut time -> raw time
        for s, a in zip(self.segs, self.starts):
            if t < a + s["out"] - s["in"]:
                return s["in"] + t - a
        return self.segs[-1]["out"]

    def cut(self, ts):  # raw time -> cut time (None if cut out)
        for s, a in zip(self.segs, self.starts):
            if s["in"] <= ts <= s["out"]:
                return a + ts - s["in"]
        return None


def screen_time(spec, cut, t):
    sp = spec.get("screen_speed", 1.0)
    for m in spec.get("screen_map", []):
        if m["cut_from"] <= t < m["cut_to"]:
            return m["screen_from"] + (t - m["cut_from"]) * sp
    return cut.src(t) * sp + spec.get("screen_offset_s", 0.0)


def face_track(job, raw, cfg):
    """[(t_src, cx, cy, fh)] in face-frame pixels (FW x FH), smoothed over face.smooth_s. Cached in camera/faces-pip.json."""
    cache = job / "camera" / "faces-pip.json"
    if cache.exists():
        return np.array(load(cache)["track"])
    fc = cfg["face"]
    hw, hh = FW // 2, FH // 2
    det = cv2.FaceDetectorYN.create(str(REPO / "assets/models/face_detection_yunet_2023mar.onnx"), "", (hw, hh), 0.6, 0.3, 5000)
    rows = []
    for i, f in enumerate(decoder(raw, f"fps={fc['track_fps']},scale={hw}:{hh}", (hw, hh))):
        _, found = det.detect(f)
        if found is not None and len(found):
            x, y, w, h = max(found, key=lambda r: r[2] * r[3])[:4] * 2
            rows.append((i / fc["track_fps"], x + w / 2, y + h / 2, h))
        else:
            rows.append((i / fc["track_fps"], np.nan, np.nan, np.nan))
    a = np.array(rows, np.float64)
    ok = ~np.isnan(a[:, 1])
    if not ok.any():
        sys.exit("no face found in the raw")
    sig = fc["smooth_s"] * fc["track_fps"]
    k = np.exp(-0.5 * (np.arange(-int(3 * sig) - 1, int(3 * sig) + 2) / sig) ** 2)
    k /= k.sum()
    for c in (1, 2, 3):
        v = np.interp(a[:, 0], a[ok, 0], a[ok, c])
        a[:, c] = np.convolve(np.pad(v, len(k) // 2, mode="edge"), k, mode="valid")[:len(v)]
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"track": np.round(a, 1).tolist(), "found": int(ok.sum()), "of": len(a)}), encoding="utf-8")
    print(f"face track: {int(ok.sum())}/{len(a)} samples found")
    return a


def voice_env(job, cut, raw):
    """Per output frame, 0..1: how loud the speech is (fast attack, slow release). Drives the face box glow."""
    polished = raw.with_name(raw.stem + ".polished" + raw.suffix)
    src = polished if polished.exists() else raw
    sr = 16000
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32)
    hop = sr // FPS
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-6)
    lo, hi = np.percentile(db, 20), np.percentile(db, 97)
    lvl = np.clip((db - lo) / max(1.0, hi - lo), 0, 1)
    n_out = int(round(cut.total * FPS))
    out, e = np.zeros(n_out, np.float32), 0.0
    for k in range(n_out):
        v = lvl[min(n - 1, int(cut.src(k / FPS) * FPS))]
        e = v if v > e else e * 0.86 + v * 0.14
        out[k] = e
    return out


# ---------- plan ----------

def ease_out(u):  # expo out
    u = min(1.0, max(0.0, u))
    return 1.0 if u >= 1 else 1 - 2 ** (-10 * u)


def ease_in(u):
    u = min(1.0, max(0.0, u))
    return u ** 3


def back_out(u, s=1.7):
    u = min(1.0, max(0.0, u)) - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


def inout(u):
    u = min(1.0, max(0.0, u))
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def job_spec(job):
    return load(job / (sys.argv[sys.argv.index("--spec") + 1] if "--spec" in sys.argv else "pip.src.json"), {})


def face_spans(changes, first, spans, scenes):
    """Lay full-face stretches over a schedule: the face grows to fill the frame at "from" and goes back to the look the
    schedule had at "to". Changes inside a span drop out, so a scene inside one leaves and comes back to the face. An edge
    within 0.6 s of a scene switches behind the scene instead."""
    def look_at(t):
        cur = first
        for c in changes:
            if c["at"] <= t:
                cur = c["look"]
        return cur
    out = [c for c in changes if not any(f["from"] <= c["at"] < f["to"] for f in spans)]
    for f in spans:
        back = look_at(f["to"])
        for t, look in ((f["from"], "face"), (f["to"], back)):
            sc = next(((a, b) for a, b in scenes if a - 0.6 <= t <= b + 0.6), None)
            hid = sc is not None
            t = (sc[0] + sc[1]) / 2 if hid else t
            out.append({"at": round(t, 3), "look": look, "hidden": hid, "move": "cut" if hid else "morph"})
    return sorted(out, key=lambda c: c["at"])


def build_plan(job, cfg, cut):
    spec = job_spec(job)
    gplan = load(job / "graphics-plan.json", {"graphics": []})["graphics"]
    whip_s = cfg["whip"]["frames"] / FPS
    scenes = [(g["start"], g["end"]) for g in gplan if g["move"] == "scene"]
    # the box never moves under a graphic: the graphics are anchored away from where it sits
    busy = [(g["start"] - 0.5, g["end"] + 0.3) for g in gplan if g["move"] != "captions"]
    cyc, moves = spec.get("cycle", cfg["cycle"]), cfg["moves"]   # a job may keep to some looks (long-03: circles only)
    if spec.get("looks"):
        changes = [dict(c, hidden=any(a <= c["at"] <= b for a, b in scenes)) for c in spec["looks"]]
        first = changes.pop(0)["look"] if changes and changes[0]["at"] <= 0.01 else cyc[0]
    else:
        first, changes = cyc[0], []
        marks = [(a + b) / 2 for a, b in scenes]  # a new section comes back in a new look
        for a, b in scenes:
            changes.append({"at": (a + b) / 2, "hidden": True})
        cuts_at = cut.starts[1:]
        m = cfg["change_every_s"]
        while m < cut.total - 20:
            if all(abs(m - x) > cfg["change_quiet_s"] for x in marks):
                free = lambda t: not any(a <= t + cfg["transition_s"] and t <= b for a, b in busy)  # noqa: E731
                near = [c for c in cuts_at if abs(c - m) <= cfg["change_snap_s"] and free(c)]
                if near:  # on a jump cut, so the move rides the cut
                    t = min(near, key=lambda c: abs(c - m))
                else:     # else the first free moment from the minute mark on
                    t = next((m + k * 0.25 for k in range(int(cfg["change_quiet_s"] * 4)) if free(m + k * 0.25)), None)
                if t is not None and t < cut.total - 5 and all(abs(t - x) > cfg["change_quiet_s"] for x in marks):
                    changes.append({"at": round(t, 3), "hidden": False})
                    marks.append(t)
            m += cfg["change_every_s"]
        changes.sort(key=lambda c: c["at"])
        for i, c in enumerate(changes):
            c["look"] = cyc[(i + 1) % len(cyc)]
        k = 0
        for c in changes:
            if not c["hidden"]:
                c["move"] = moves[k % len(moves)]
                k += 1
    if spec.get("face_spans"):
        changes = face_spans(changes, first, spec["face_spans"], scenes)
    for c in changes:
        c.setdefault("move", "cut" if c.get("hidden") else "slide")
        if c["look"] not in cfg["looks"]:
            sys.exit(f"unknown look '{c['look']}' (pip.json -> looks)")
    focus = [dict(f) for f in spec.get("focus", [])]
    plan = {"total": round(cut.total, 3), "first": first, "changes": changes, "focus": focus,
            "scenes": [{"start": a, "end": b} for a, b in scenes], "whip_s": whip_s}
    (job / "camera").mkdir(exist_ok=True)
    (job / "camera" / "pip-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
    return plan


def lerp(a, b, u):
    return [x + (y - x) * u for x, y in zip(a, b)]


def layout(plan, cfg, t):
    """(window box, face box, face scale x, face scale y) at cut time t. Boxes are [cx, cy, w, h, r]."""
    looks, T = cfg["looks"], cfg["transition_s"]
    cur = plan["first"]
    win, box = list(looks[cur]["window"]), list(looks[cur]["box"])
    sx = sy = 1.0
    for c in plan["changes"]:
        if t < c["at"]:
            break
        nxt = looks[c["look"]]
        u = (t - c["at"]) / T
        mv = c["move"]
        if mv == "cut" or u >= 1:
            win, box, sx, sy = list(nxt["window"]), list(nxt["box"]), 1.0, 1.0
            continue
        win = lerp(win, nxt["window"], ease_out(u))
        if mv == "slide":
            box = lerp(box, nxt["box"], ease_out(u))
            box[1] -= 70 * np.sin(np.pi * min(1.0, u * 1.2))
        elif mv == "morph":
            k = back_out(u)
            pos = lerp(box[:2], nxt["box"][:2], ease_out(u))
            size = lerp(box[2:], nxt["box"][2:], k)
            box = pos + [max(10.0, size[0]), max(10.0, size[1]), max(0.0, size[2])]
        elif mv == "pop":
            if u < 0.4:
                sx = sy = 1 - ease_in(u / 0.4)
            else:
                box = list(nxt["box"])
                sx = sy = max(0.0, back_out((u - 0.4) / 0.6))
        elif mv == "flip":
            if u < 0.5:
                sx = np.cos(np.pi * u)
            else:
                box = list(nxt["box"])
                sx = -np.cos(np.pi * u)
            sy = 1 - 0.06 * np.sin(np.pi * u)
        return win, box, sx, sy
    return win, box, sx, sy


def open_anim(cfg, t, win, box):
    """The open: the window lands from full frame, the face box pops in."""
    o = cfg.get("open")
    if not o or (t >= o["box_delay_s"] + o["box_pop_s"] and t >= o["dur_s"]):
        return win, box, 1.0
    u = ease_out(t / o["dur_s"])
    aspect = win[2] / win[3]
    full = [W / 2, H / 2, max(W, H * aspect), max(W, H * aspect) / aspect, 0.0]
    win = lerp(full, win, u)
    k = back_out((t - o["box_delay_s"]) / o["box_pop_s"]) if t > o["box_delay_s"] else 0.0
    return win, box, max(0.0, k)


def focus_keys(plan, cfg, sw, sh):
    """Keyframes [(t, crop)] for the screen: full, eased into each focus box and out again. Two focus boxes closer
    than two eases pan straight from one to the next instead of zooming out between them."""
    full = [0.0, 0.0, float(sw), float(sh)]
    e = cfg["focus_ease_s"]
    keys = []
    for f in sorted(plan["focus"], key=lambda f: f["from"]):
        x, y, w, h = f["box"]
        a = sw / sh  # keep the window's aspect
        if w / h > a:
            h = w / a
        else:
            w = h * a
        cx, cy = f["box"][0] + f["box"][2] / 2, f["box"][1] + f["box"][3] / 2
        w, h = min(w, sw), min(h, sh)
        box = [min(max(0, cx - w / 2), sw - w), min(max(0, cy - h / 2), sh - h), w, h]
        if keys and keys[-1][0] + 2 * e > f["from"]:
            keys.append((max(f["from"], keys[-1][0] + 0.2), box))
        else:
            if keys:
                keys.append((keys[-1][0] + e, full))
            keys += [(f["from"] - e, full), (f["from"], box)]
        keys.append((f["to"], box))
    if keys:
        keys.append((keys[-1][0] + e, full))
    return keys


def focus_box(keys, t, sw, sh):
    """The screen crop [x, y, w, h] at cut time t."""
    if not keys or t <= keys[0][0] or t >= keys[-1][0]:
        return [0.0, 0.0, float(sw), float(sh)]
    for (t0, b0), (t1, b1) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            return lerp(b0, b1, inout((t - t0) / max(1e-3, t1 - t0)))
    return [0.0, 0.0, float(sw), float(sh)]


def whip(plan, t):
    """Horizontal offset of the whole frame under a scene: None while the scene covers it."""
    ws = plan["whip_s"]
    for s in plan["scenes"]:
        if s["start"] <= t < s["start"] + ws:
            return -inout((t - s["start"]) / ws) * W
        if s["start"] + ws <= t < s["end"] - ws:
            return None
        if s["end"] - ws <= t < s["end"]:
            return (1 - inout((t - s["end"] + ws) / ws)) * W
    return 0.0


# ---------- drawing ----------

def stage(cfg):
    st = cfg["stage"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.3) / (H * 0.8)) ** 2)
    u = np.clip(d, 0, 1)[..., None]
    img = hex_bgr(st["glow"]) * (1 - u) + hex_bgr(st["base"]) * u
    g = ((xx % st["grid_px"]) < 2) | ((yy % st["grid_px"]) < 2)
    img += g[..., None] * np.array([250, 139, 167], np.float32) * st["grid_alpha"] * (1 - u * 0.7)
    return np.clip(img, 0, 255).astype(np.uint8)


def rr_mask(w, h, r, ss=1):
    """Anti-aliased rounded-rect mask, float32 0..1, size (h, w)."""
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    r = int(round(min(r, w / 2, h / 2)))
    q = 4
    m = np.zeros((h * q, w * q), np.uint8)
    rq = r * q
    if rq > 0:
        cv2.rectangle(m, (rq, 0), (w * q - rq - 1, h * q - 1), 255, -1)
        cv2.rectangle(m, (0, rq), (w * q - 1, h * q - rq - 1), 255, -1)
        for cx, cy in ((rq, rq), (w * q - rq - 1, rq), (rq, h * q - rq - 1), (w * q - rq - 1, h * q - rq - 1)):
            cv2.circle(m, (cx, cy), rq, 255, -1)
    else:
        m[:] = 255
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


class Layer:
    """A rounded picture with border, glow and shadow, composited at a box. Masks are cached per size."""

    def __init__(self, border, border_px, glow, glow_alpha, glow_px, shadow_alpha=0.0, border_alpha=1.0):
        self.border, self.bpx, self.balpha = hex_bgr(border), border_px, border_alpha
        self.glow, self.galpha, self.gpx, self.salpha = hex_bgr(glow), glow_alpha, glow_px, shadow_alpha
        self.cache = {}

    def masks(self, w, h, r):
        key = (int(round(w)), int(round(h)), int(round(r)))
        if key not in self.cache:
            if len(self.cache) > 64:
                self.cache.clear()
            w, h, r = key
            m = rr_mask(w, h, r)
            inner = rr_mask(max(1, w - 2 * self.bpx), max(1, h - 2 * self.bpx), max(0, r - self.bpx))
            ring = m.copy()
            ring[self.bpx:self.bpx + inner.shape[0], self.bpx:self.bpx + inner.shape[1]] -= inner
            pad = self.gpx * 2
            big = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
            big[pad:pad + h, pad:pad + w] = m
            small = cv2.resize(big, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
            glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), self.gpx / 4), (big.shape[1], big.shape[0]))
            shadow = np.roll(glow, int(self.gpx * 0.5), axis=0)
            ring = np.clip(ring, 0, 1)
            edge = np.nonzero((m < 0.999) | (ring > 0.001))  # only these pixels need blending (speed)
            ew = np.stack([m[edge], ring[edge] * self.balpha], 1)[:, :, None]
            self.cache[key] = (m, ring, glow, shadow, pad, edge, ew)
        return self.cache[key]

    def draw(self, frame, pic, box, glow_k=1.0, sx=1.0, sy=1.0):
        cx, cy, w, h, r = box
        w, h = w * abs(sx), h * sy
        if w < 4 or h < 4:
            return
        m, ring, glow, shadow, pad, edge, ew = self.masks(w, h, r * min(1.0, abs(sx) if abs(sx) > 0 else 1.0))
        h_, w_ = m.shape
        pic = cv2.resize(pic, (w_, h_), interpolation=cv2.INTER_AREA if pic.shape[1] > w_ else cv2.INTER_CUBIC)
        x0, y0 = int(round(cx - w_ / 2)), int(round(cy - h_ / 2))
        # glow + shadow, clipped to the frame
        gx0, gy0 = x0 - pad, y0 - pad
        a0, b0 = max(0, gx0), max(0, gy0)
        a1, b1 = min(W, gx0 + glow.shape[1]), min(H, gy0 + glow.shape[0])
        if a1 > a0 and b1 > b0 and (glow_k > 0 or self.salpha > 0):
            roi = frame[b0:b1, a0:a1].astype(np.float32)
            g = glow[b0 - gy0:b1 - gy0, a0 - gx0:a1 - gx0, None]
            s = shadow[b0 - gy0:b1 - gy0, a0 - gx0:a1 - gx0, None]
            roi *= 1 - s * self.salpha
            roi += g * self.glow * self.galpha * glow_k
            frame[b0:b1, a0:a1] = np.clip(roi, 0, 255).astype(np.uint8)
        # the picture inside the rounded mask, then the border
        a0, b0 = max(0, x0), max(0, y0)
        a1, b1 = min(W, x0 + w_), min(H, y0 + h_)
        if a1 <= a0 or b1 <= b0:
            return
        if (a0, b0, a1, b1) == (x0, y0, x0 + w_, y0 + h_):  # fully inside: copy, then blend the rim pixels only
            roi = frame[b0:b1, a0:a1]
            under = roi[edge].astype(np.float32)
            roi[:] = pic
            out = under * (1 - ew[:, 0]) + pic[edge].astype(np.float32) * ew[:, 0]
            out = out * (1 - ew[:, 1]) + self.border * ew[:, 1]
            roi[edge] = np.clip(out, 0, 255).astype(np.uint8)
            return
        sl = (slice(b0 - y0, b1 - y0), slice(a0 - x0, a1 - x0))
        mm = m[sl][..., None]
        rg = ring[sl][..., None] * self.balpha
        roi = frame[b0:b1, a0:a1].astype(np.float32)
        out = roi * (1 - mm) + pic[sl].astype(np.float32) * mm
        out = out * (1 - rg) + self.border * rg
        frame[b0:b1, a0:a1] = np.clip(out, 0, 255).astype(np.uint8)


def face_crop(face, track, ts, box, cfg, sx_sign=1.0):
    """The face picture for a box aspect: the head at face.head_frac of the height, centred, at face.face_y."""
    fc = cfg["face"]
    cx = float(np.interp(ts, track[:, 0], track[:, 1]))
    cy = float(np.interp(ts, track[:, 0], track[:, 2]))
    fh = float(np.median(track[:, 3]))
    a = box[2] / box[3]
    fy, fx = face.shape[:2]
    ch = min(fy, fh / fc["head_frac"])
    cw = min(fx, ch * a)
    ch = cw / a
    x0 = cx - cw / 2
    pad = int(fc.get("edge_fill", 0.0) * cw)
    if pad and (x0 < 0 or x0 > fx - cw):
        # the face sits at the frame's edge (long-03: the phone framed the creator at its left edge, and the circle
        # cut the face): centre it anyway, up to edge_fill of the crop, and fill past the edge with a blur of the frame
        ext = cv2.copyMakeBorder(face, 0, 0, pad, pad, cv2.BORDER_REFLECT)  # the edge's own colours, mirrored
        bg = cv2.resize(cv2.GaussianBlur(cv2.resize(ext, (max(1, ext.shape[1] // 12), max(1, fy // 12))), (0, 0), 2.5),
                        (ext.shape[1], fy)).astype(np.float32)
        ramp = np.clip(np.minimum(np.arange(fx), np.arange(fx)[::-1]) / 60.0, 0, 1)[None, :, None]  # feather the seam
        bg[:, pad:pad + fx] = face * ramp + bg[:, pad:pad + fx] * (1 - ramp)
        face, fx = bg.astype(np.uint8), fx + 2 * pad
        x0 += pad
    x0 = int(round(min(max(0, x0), fx - cw)))
    y0 = int(round(min(max(0, cy - fc["face_y"] * ch), fy - ch)))
    pic = face[y0:y0 + int(round(ch)), x0:x0 + int(round(cw))]
    return pic[:, ::-1] if sx_sign < 0 else pic


def whip_frame(img, dx, prev_dx, cfg):
    if dx == 0:
        return img
    m = np.float32([[1, 0, dx], [0, 1, 0]])
    out = cv2.warpAffine(img, m, (W, H), borderMode=cv2.BORDER_CONSTANT, borderValue=(16, 10, 11))
    k = int(min(cfg["whip"]["max_blur_px"], abs(dx - prev_dx) * cfg["whip"]["shutter"]))
    return cv2.blur(out, (k, 1)) if k > 2 else out


class Renderer:
    def __init__(self, job, cfg, plan, cut, track, env):
        self.cfg, self.plan, self.cut, self.track, self.env = cfg, plan, cut, track, env
        self.bg = stage(cfg)
        w, f = cfg["window"], cfg["face"]
        self.win = Layer(w["border"], w["border_px"], w["glow"], w["glow_alpha"], w["glow_px"], 0.0, w["border_alpha"])
        self.box = Layer(f["border"], f["border_px"], f["glow"], f["glow_alpha"], f["glow_px"], f["shadow_alpha"])
        self.bg_key, self.bg_frame, self.keys = None, None, None

    def frame(self, k, face, screen, ts):
        t = k / FPS
        cfg, fc = self.cfg, self.cfg["face"]
        win, box, sx, sy = layout(self.plan, cfg, t)
        win, box, pop = open_anim(cfg, t, win, box)
        sx, sy = sx * pop, sy * pop
        box = list(box)
        if box[2] < W - 2 or box[3] < H - 2:  # a full-canvas face doesn't float: it would show the stage at the edges
            box[1] += fc["float_px"] * np.sin(2 * np.pi * t / fc["float_period_s"])
        key = tuple(round(v) for v in win)
        if key != self.bg_key:  # the stage + window glow only changes when the window moves
            self.bg_frame = self.bg.copy()
            blank = np.zeros((max(1, round(win[3])), max(1, round(win[2])), 3), np.uint8)
            self.win.draw(self.bg_frame, blank, win)
            self.bg_key = key
        img = self.bg_frame.copy()
        sh, sw = screen.shape[:2]
        if self.keys is None:
            self.keys = focus_keys(self.plan, cfg, sw, sh)
        x, y, cw, ch = focus_box(self.keys, t, sw, sh)
        crop = screen[int(y):int(y + ch), int(x):int(x + cw)]
        self.win.draw(img, crop, win, glow_k=0.0)
        if sx != 0 and sy > 0:
            pic = face_crop(face, self.track, ts, box, cfg, np.sign(sx) if sx else 1.0)
            self.box.draw(img, pic, box, glow_k=1.0 + fc["voice_glow"] * float(self.env[min(k, len(self.env) - 1)]),
                          sx=sx, sy=sy)
        return img


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1]).resolve()
    cfg = load(preset_dir(job) / "pip.json")
    if cfg is None:
        sys.exit(f"no pip.json in {preset_dir(job)}")
    spec = job_spec(job)
    cfg["face"].update(spec.get("face", {}))  # per-job framing: the camera's own framing differs per shoot
    cuts = load(job / "transcript" / "cuts.json")
    raw, screen_src = job / cuts["source"], job / spec.get("screen", "screen/Screen.raw.mp4")
    cut = Cut(cuts["segments"])
    plan = build_plan(job, cfg, cut)
    if "--plan" in sys.argv:
        print(f"open: {plan['first']}")
        for c in plan["changes"]:
            print(f"{c['at']:7.2f}s  -> {c['look']:10} {c['move']}")
        for f in plan["focus"]:
            print(f"focus {f['from']:.2f}-{f['to']:.2f}  {f['box']}  {f.get('why', '')}")
        return
    global W, H, FW, FH
    W, H = cfg.get("canvas", [1920, 1080])
    sw, sh, s_fps, s0 = probe(screen_src)
    rw0, rh0 = probe(raw)[:2]
    FW, FH = cfg["face"].get("decode") or ((1080, 1920) if rh0 > rw0 else (1920, 1080))  # a 4K decode for a full-height 9:16 face
    if "--where" in sys.argv:
        i = sys.argv.index("--where")
        t, bx, by, bw, bh = (float(v) for v in sys.argv[i + 1:i + 6])
        win, _, _, _ = layout(plan, cfg, t)
        win, _, _ = open_anim(cfg, t, win, [0, 0, 1, 1, 0])
        cx, cy, ww, wh, _ = win
        x, y, cw, ch = focus_box(focus_keys(plan, cfg, sw, sh), t, sw, sh)
        k = ww / cw
        fx, fy = cx - ww / 2 + (bx - x) * k, cy - wh / 2 + (by - y) * k
        print(json.dumps([round(fx), round(fy), round(bw * k), round(bh * k)]))
        return
    rw, rh, r_fps, r0 = probe(raw)
    lut = cfg.get("face_grade_lut")
    face_vf = f"scale={FW}:{FH}:flags=bicubic" + (
        f",lut3d=file='{(REPO / lut).as_posix().replace(':', chr(92) + ':')}':interp=tetrahedral" if lut else "")
    scr_vf = f"fps={FPS}"
    track = face_track(job, raw, cfg)
    sync = load(job / "sync.json", {})
    rate, off = sync.get("picture_late_ms_per_s", 0.0) / 1000, sync.get("picture_late_ms", 0.0) / 1000

    def video_time(ts):
        return ts * (1 + rate) + off

    if "--still" in sys.argv:
        t = float(sys.argv[sys.argv.index("--still") + 1])
        env = np.zeros(int(round(cut.total * FPS)) + 1, np.float32)
        ts = video_time(cut.src(t))
        face = one_frame(raw, ts, face_vf, (FW, FH))
        scr = one_frame(screen_src, screen_time(spec, cut, t), "null", (sw, sh))
        img = Renderer(job, cfg, plan, cut, track, env).frame(int(round(t * FPS)), face, scr, ts)
        cv2.imwrite(str(job / "camera" / "still.png"), img)
        print(f"still: {job / 'camera' / 'still.png'} at {t:.2f}s (raw {ts:.2f}s, screen {screen_time(spec, cut, t):.2f}s)")
        return

    env = voice_env(job, cut, raw)
    rnd = Renderer(job, cfg, plan, cut, track, env)
    n_out = int(round(cut.total * FPS))
    k0, out_path = 0, job / "camera" / "base.mp4"
    if "--span" in sys.argv:
        i = sys.argv.index("--span")
        k0, n_out = (int(round(float(v) * FPS)) for v in sys.argv[i + 1:i + 3])
        out_path = job / "camera" / "base.span.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "17",
                            "-b:v", "0", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", str(out_path)], stdin=subprocess.PIPE)
    faces = Frames(raw, face_vf, (FW, FH), r_fps, r0)
    screens = Frames(screen_src, scr_vf, (sw, sh), FPS, s0)
    prev_dx = 0.0
    blank = np.full((H, W, 3), (16, 10, 11), np.uint8)
    import time
    t0 = time.time()
    for k in range(k0, n_out):
        t = k / FPS
        ts = video_time(cut.src(t))
        cur_f = faces.at(int((ts - r0) * r_fps + 0.5))  # nearest frame (frame i is stamped r0 + i / fps)
        st = screen_time(spec, cut, t)
        cur_s = screens.at(int((st - s0) * FPS + 0.5))
        dx = whip(plan, t)
        if dx is None:
            enc.stdin.write(blank.tobytes())
            prev_dx = -W
            continue
        img = rnd.frame(k, cur_f, cur_s, ts)
        img = whip_frame(img, dx, prev_dx if prev_dx is not None else dx, cfg)
        prev_dx = dx
        enc.stdin.write(img.tobytes())
        if k % 900 == 0:
            el = time.time() - t0
            print(f"  {t:6.1f}s / {cut.total:.1f}s  ({el:.0f}s elapsed, {(k + 1) / max(el, 1e-3):.1f} fps)", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"pip: {out_path} ({n_out - k0} frames, {len(plan['changes'])} look changes, {len(plan['scenes'])} scenes)")


if __name__ == "__main__":
    main()
