"""Camera layer: relight + punch-ins + push-in drift + whips -> projects/<job>/camera/base.mp4.

The footage under the graphics, rebuilt frame by frame on the CUT timeline (video only, 30 fps). preview.py
uses camera/base.mp4 in place of trimming the raw when it exists; the audio still comes from cuts.json.
The numbers live in the preset's camera.json (presets/tiktok/raw/camera.json): the style was learned from
youtube.com/watch?v=1ilMGCxJBQY and redrawn in the house look.

  python workflows/camera.py projects/<job>               # camera-plan.json + camera/base.mp4
  python workflows/camera.py projects/<job> --plan        # camera-plan.json only (prints the runs)
  python workflows/camera.py projects/<job> --still 12.5  # before | after at cut time 12.5 s -> camera/still.png

Plan rules:
  - The zoom level is "in" (punch) or "out". It starts at punch.start and toggles at every jump cut and at every
    word in camera.src.json -> {"punch_at": [word indices]}. After a scene it lands on punch.after_scene.
  - Inside a run the frame pushes in slowly (drift_per_s). Punches are instant, like a cut.
  - Scale is about the speaker's face (the run's median), so the face holds still across punches.
  - A "scene" graphic (kinetic.py) is a full-frame cutaway. The footage whips out to the left while the scene
    slides in from the right, and whips back in from the right as the scene leaves: one pan, motion-blurred.
Sync: a phone can stamp its video on a clock that runs slow against the audio, so the picture slides late through
the take (short-02: about 1.7 ms per second). sync.json in the job -> {"picture_late_ms": 0, "picture_late_ms_per_s": 1.7}
is measured on the raw (lip closures on ب/م against the stop gaps in the sound) and makes camera.py show, at audio
time t, the frame stamped t * (1 + rate) + offset. The nearest frame, not the one before it.
Screen mode (camera.src.json -> "mode": "screen", for a phone filming a monitor, short-03): no face, so no relight
and no face punches. Instead the frame is stabilized (translation, from phase correlation, smoothed so intended pans
stay), decoded at screen.decode_scale x the output for sharp zooms, and pushed into "focus" boxes on the spoken
words: camera.src.json -> "focus": [{"from": word, "to": word, "box": [x, y, w, h], "why": ""}] with the box in
1080x1920 frame pixels. The zoom eases in and out (screen.focus_ease_s) and the box centre is kept inside the frame.
camera.src.json -> "relight": false skips the relight and the screen grade for a take that is already lit well.
Relight (backlit phone footage): a soft ellipse that follows the face (YuNet, smoothed) lifts the subject with a
gamma curve and warms it a touch; the whole frame gets a gentle shadow lift and a highlight roll-off; the sky
above the head is darkened like a graduated ND filter; a light vignette.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[1]
FPS = 30
W, H = 1080, 1920


def preset_dir(job):
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    m = re.search(r"\*\*preset:\*\*\s*(presets/[^\s|]+)", run)
    return REPO / (m.group(1) if m else "presets/tiktok/raw/")


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def src_fps(raw):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "default=nw=1:nk=1", str(raw)], capture_output=True, text=True, check=True)
    a, b = r.stdout.split()[0].split("/")
    return float(a) / float(b)


def video_start(raw):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=start_time",
                        "-of", "default=nw=1:nk=1", str(raw)], capture_output=True, text=True)
    try:
        return float(r.stdout.split()[0])
    except (ValueError, IndexError):
        return 0.0


def frames(raw, vf=None, size=(W, H)):
    """Decoded frames (BGR, autorotated) in order, scaled to size unless vf says otherwise."""
    vf = vf or f"scale={size[0]}:{size[1]}:flags=lanczos"
    args = ["ffmpeg", "-v", "error", "-i", str(raw)] + (["-vf", vf] if vf else []) + \
           ["-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(args, stdout=subprocess.PIPE)
    n = size[0] * size[1] * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                return
            yield np.frombuffer(buf, np.uint8).reshape(size[1], size[0], 3)
    finally:
        p.stdout.close()
        p.wait()


# ---------- face track ----------

def face_track(job, raw, cfg):
    """[(t_src, cx, cy, fw, fh)] at track_fps, full-res pixels, gaps filled and smoothed. Cached in camera/faces.json."""
    cache = job / "camera" / "faces.json"
    if cache.exists():
        return load(cache)["track"]
    rl = cfg["relight"]
    det = cv2.FaceDetectorYN.create(str(REPO / rl["face_model"]), "", (W // 2, H // 2), 0.6, 0.3, 5000)
    fps = rl["track_fps"]
    hits = []
    for i, f in enumerate(frames(raw, f"fps={fps},scale={W // 2}:{H // 2}", (W // 2, H // 2))):
        _, found = det.detect(f)
        if found is not None and len(found):
            x, y, w, h = max(found, key=lambda r: r[2] * r[3])[:4] * 2
            hits.append((i / fps, x + w / 2, y + h / 2, w, h))
        else:
            hits.append((i / fps, None, None, None, None))
    got = [h for h in hits if h[1] is not None]
    if not got:
        sys.exit("no face found: camera.py needs a speaker on screen")
    ts = np.array([h[0] for h in hits])
    cols = []
    for k in range(1, 5):  # fill gaps by interpolation, then a Gaussian smooth over smooth_s
        v = np.interp(ts, [h[0] for h in got], [h[k] for h in got])
        sig = max(1e-3, rl["smooth_s"] * fps)
        kern = np.exp(-0.5 * (np.arange(-3 * int(sig) - 1, 3 * int(sig) + 2) / sig) ** 2)
        kern /= kern.sum()
        cols.append(np.convolve(np.pad(v, len(kern) // 2, mode="edge"), kern, mode="valid")[:len(v)])
    track = [[round(float(t), 3)] + [round(float(c[i]), 1) for c in cols] for i, t in enumerate(ts)]
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"track": track, "found": len(got), "of": len(hits)}), encoding="utf-8")
    print(f"face track: {len(got)}/{len(hits)} samples found")
    return track


def face_at(track, t):
    ts = [r[0] for r in track]
    return [float(np.interp(t, ts, [r[k] for r in track])) for k in range(1, 5)]


def stab_track(job, raw, cfg):
    """Per source frame: the (dx, dy) in output pixels that moves the content from the shaky path onto a smoothed one.
    Phase correlation on 270x480 grey frames, integrated, minus a Gaussian smooth of screen.stab_smooth_s.
    Cached in camera/stab.json."""
    cache = job / "camera" / "stab.json"
    if cache.exists():
        return np.array(load(cache)["corr"])
    sw, sh = 270, 480
    prev, steps = None, [(0.0, 0.0)]
    for f in frames(raw, f"scale={sw}:{sh}", (sw, sh)):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev, g)
            steps.append((dx, dy))
        prev = g
    path = np.cumsum(np.array(steps), axis=0) * (W / sw)  # content position, output pixels
    sig = cfg["screen"]["stab_smooth_s"] * src_fps(raw)
    k = np.exp(-0.5 * (np.arange(-int(3 * sig), int(3 * sig) + 1) / sig) ** 2)
    k /= k.sum()
    smooth = np.vstack([np.convolve(np.pad(path[:, i], len(k) // 2, mode="edge"), k, "valid")[:len(path)] for i in (0, 1)]).T
    corr = smooth - path
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"corr": np.round(corr, 2).tolist()}), encoding="utf-8")
    print(f"stab track: {len(corr)} frames, correction p95 {np.percentile(np.abs(corr), 95, axis=0).round(1)} px")
    return corr


# ---------- plan ----------

def ease(u):  # in-out cubic: the pan of a whip
    u = min(1.0, max(0.0, u))
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def build_plan(job, cfg, track):
    cuts = load(job / "transcript" / "cuts.json")["segments"]
    words = load(job / "transcript" / "words.json")["words"]
    gplan = load(job / "graphics-plan.json", {"graphics": []})["graphics"]
    extra = load(job / "camera.src.json", {})
    seg_start, acc = [], 0.0
    for s in cuts:
        seg_start.append(acc)
        acc += s["out"] - s["in"]
    total = acc

    def cut_time(t):
        a = 0.0
        for s in cuts:
            if s["in"] <= t <= s["out"]:
                return a + t - s["in"]
            a += s["out"] - s["in"]
        return None

    whip_s = cfg["whip"]["frames"] / FPS
    scenes = [(g["start"], g["end"]) for g in gplan if g["move"] == "scene"]
    # a cut or punch that lands while a scene covers the frame (or just after it leaves) is not a framing change:
    # the footage comes back on the after_scene level for the whole whip-out
    def hidden(t):
        return any(a <= t <= b + 0.5 for a, b in scenes)

    screen = extra.get("mode") == "screen"
    toggle = extra.get("toggle_on_cut", not screen and cfg["punch"].get("toggle_on_cut", True))
    events = [(t, "cut") for t in seg_start[1:] if toggle and not hidden(t)]
    for i in extra.get("punch_at", []):
        t = cut_time(words[i]["start"])
        if t is None:
            sys.exit(f"camera.src.json: word {i} is not in the cut")
        if not hidden(t):
            events.append((max(0.0, t - 0.05), "punch"))
    events += [(max(a, e - whip_s), "scene-end") for a, e in scenes]
    events.sort()

    p = cfg["punch"]
    level, runs, t0 = ("out" if screen else p["start"]), [], 0.0
    for t, kind in events + [(total, "end")]:
        if t - t0 > 1e-3:
            runs.append({"start": round(t0, 3), "end": round(t, 3), "level": level})
        if kind in ("cut", "punch"):
            level = "out" if level == "in" else "in"
        elif kind == "scene-end":
            level = p["after_scene"]
        t0 = max(t0, t)
    for r in runs:  # the face anchor: median over the run (screen mode: the frame centre)
        if track is None:
            r["anchor"] = [W / 2, H / 2]
            continue
        pts = [face_at(track, src_time(cuts, seg_start, t)) for t in np.linspace(r["start"], r["end"] - 1e-3, 9)]
        r["anchor"] = [round(float(np.median([q[0] for q in pts])), 1), round(float(np.median([q[1] for q in pts])), 1)]
    focus = []
    for f in extra.get("focus", []):
        a, b = cut_time(words[f["from"]]["start"]), cut_time(words[f["to"]]["end"])
        if b is None:  # a sentence-final word stretched over the pause after it: end at its segment's cut
            s_ = next((s for s in cuts if s["in"] <= words[f["to"]]["start"] <= s["out"]), None)
            b = cut_time(s_["out"]) if s_ else None
        if a is None or b is None:
            sys.exit(f"camera.src.json focus {f}: a word is not in the cut")
        x, y, w, h = f["box"]
        z = min(cfg["screen"]["max_zoom"], max(1.0, min(W / w, H / h)))
        focus.append({"start": round(max(0.0, a - 0.1), 3), "end": round(b + 0.3, 3), "s": round(z, 3),
                      "c": [x + w / 2, y + h / 2], "why": f.get("why", "")})
    plan = {"job": job.name, "mode": extra.get("mode", "face"), "total": round(total, 3), "fps": FPS, "runs": runs,
            "focus": focus, "scenes": [{"start": s, "end": e, "whip_s": round(whip_s, 3)} for s, e in scenes]}
    (job / "camera-plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return plan


def src_time(cuts, seg_start, t):
    j = max(0, np.searchsorted(seg_start, t, side="right") - 1)
    return cuts[j]["in"] + (t - seg_start[j])


def clamp_centre(s, c):
    hw, hh = W / (2 * s), H / (2 * s)
    return [min(max(c[0], hw), W - hw), min(max(c[1], hh), H - hh)]


def focus_pose(plan, cfg, t, run_start):
    """Screen mode: the base frame, held focus boxes, and eased moves between them. Two boxes closer than two eases
    move straight from one to the other instead of dipping back out to the base frame."""
    sc = cfg["screen"]
    e, drift = sc["focus_ease_s"], sc["drift_per_s"]
    base = (sc["base_zoom"] * (1 + drift * (t - run_start)), [W / 2, H / 2])

    def at(f):
        return (base[0], base[1]) if f is None else (max(base[0], f["s"] * (1 + drift * max(0.0, t - f["start"]))), f["c"])

    path, prev = [], None
    for f in plan.get("focus", []):
        if prev is not None and f["start"] - prev["end"] < 2 * e:
            path.append((prev["end"], f["start"], prev, f))
        else:
            if prev is not None:
                path.append((prev["end"], prev["end"] + e, prev, None))
            path.append((f["start"] - e, f["start"], None, f))
        path.append((f["start"], f["end"], f, f))
        prev = f
    if prev is not None:
        path.append((prev["end"], prev["end"] + e, prev, None))
    for t0, t1, a, b in path:
        if t0 <= t < t1:
            (sa, ca), (sb, cb) = at(a), at(b)
            u = ease((t - t0) / max(1e-3, t1 - t0)) if a is not b else 1.0
            return float(np.exp(np.log(sa) + (np.log(sb) - np.log(sa)) * u)), [ca[0] + (cb[0] - ca[0]) * u, ca[1] + (cb[1] - ca[1]) * u]
    return base


def pose(plan, cfg, t):
    """(scale, window centre, dx) at cut time t, in 1080x1920 frame pixels. dx is the whip offset; None means a scene
    covers the frame. Face mode scales about the face anchor (the face holds still); screen mode eases into focus boxes."""
    r = next((r for r in plan["runs"] if r["start"] <= t < r["end"]), plan["runs"][-1])
    p = cfg["punch"]
    screen = plan.get("mode") == "screen"
    if screen:
        s, c = focus_pose(plan, cfg, t, r["start"])
    else:
        s = p[r["level"]] * (1 + p["drift_per_s"] * (t - r["start"]))
        a = r["anchor"]
        c = [a[0] + (W / 2 - a[0]) / s, a[1] + (H / 2 - a[1]) / s]  # scaling about the anchor = this window centre
    c = clamp_centre(s, c)
    for sc in plan["scenes"]:
        a, b, w = sc["start"], sc["end"], sc["whip_s"]
        if a <= t < a + w:
            return s, c, -ease((t - a) / w) * W
        if a + w <= t < b - w:
            return s, c, None
        if b - w <= t < b:
            return s, c, (1 - ease((t - (b - w)) / w)) * W
    return s, c, 0.0


# ---------- relight ----------

def curves(cfg):
    """8-bit LUTs: the whole frame (shadow lift, highlight roll-off, contrast) and the subject (the same plus an exposure
    push in stops: a gain keeps the face's own contrast, where a gamma lift turned it flat and hazy)."""
    g = cfg["relight"]["global"]
    x = np.arange(256) / 255.0

    def finish(y):
        k, m = g["highlight_knee"], g["highlight_max"]
        y = np.where(y > k, k + (m - k) * np.tanh((y - k) / (m - k)), y)
        y = np.clip(0.5 + (y - 0.5) * g["contrast"], 0, 1)
        return y

    lift = x ** (1 / g["shadow_gamma"])
    lut_g = finish(lift)
    lut_s = finish(lift * 2 ** cfg["relight"]["subject"]["exposure_ev"])
    return (lut_g * 255).astype(np.float32), (lut_s * 255).astype(np.float32)


def static_map(cfg, face_top):
    """Graduated filter over the sky (down to the face top) and the vignette, per BGR channel: the camera is locked off.
    A tint, not a plain ND: a darkened clipped sky is flat grey, a violet-leaning one reads as the house's moody light."""
    rl = cfg["relight"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    end = max(1.0, face_top * rl["sky_nd"]["to_face_top"])
    u = np.clip(yy / end, 0, 1)
    w = rl["sky_nd"]["strength"] * (1 - (u * u * (3 - 2 * u)))
    tint = np.array(rl["sky_nd"]["tint"][::-1], np.float32)  # RGB -> BGR
    nd = 1 - w[..., None] * (1 - tint)
    r2 = ((xx - W / 2) / (W / 2)) ** 2 * 0.5 + ((yy - H / 2) / (H / 2)) ** 2 * 0.5
    return (nd * (1 - rl["vignette"] * r2)[..., None]).astype(np.float32)


def subject_mask(cfg, face):
    s = cfg["relight"]["subject"]
    cx, cy, fw, fh = face
    q = 4  # quarter resolution, then up
    yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32) * q
    ecy = cy + s["center_below_face"] * fh
    d2 = ((xx - cx) / (s["rx_faces"] * fw)) ** 2 + ((yy - ecy) / (s["ry_faces"] * fh)) ** 2
    return cv2.resize(np.exp(-d2), (W, H), interpolation=cv2.INTER_LINEAR)


def relight(img, face, cfg, luts, smap):
    lut_g, lut_s = luts
    gl = lut_g[img]
    su = lut_s[img] * np.array(cfg["relight"]["subject"]["warm"][::-1], np.float32)  # warm is RGB, frames are BGR
    # the lift follows the face AND stays off bright pixels: the city behind the head is already lit, and lifting it
    # inside the ellipse read as a glowing halo around the speaker
    lo, hi = cfg["relight"]["subject"]["protect"]
    # (a blurred luma: gating pixel by pixel flattened the face's own texture into a tone-mapped look)
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    luma = cv2.GaussianBlur(small @ np.array([0.114, 0.587, 0.299], np.float32) / 255, (0, 0), 6)
    u = np.clip((luma - lo) / (hi - lo), 0, 1)
    gate = cv2.resize(1 - u * u * (3 - 2 * u), (W, H), interpolation=cv2.INTER_LINEAR)
    m = (subject_mask(cfg, face) * gate)[..., None]
    out = gl + m * (su - gl)
    y = out @ np.array([0.114, 0.587, 0.299], np.float32)
    out = y[..., None] + (out - y[..., None]) * cfg["relight"]["global"]["saturation"]
    out *= smap
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------- render ----------

def transform(img, s, c, dx, ds=1.0, shift=(0.0, 0.0)):
    """img is decoded at ds x the frame; shift is the stabilization move (frame pixels) for this source frame."""
    cx, cy = c[0] - shift[0], c[1] - shift[1]
    m = np.float32([[s / ds, 0, W / 2 - s * cx + dx], [0, s / ds, H / 2 - s * cy]])
    return cv2.warpAffine(img, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def whip_blur(img, plan, cfg, t, dx):
    if not dx:
        return img
    nxt = pose(plan, cfg, t + 1 / FPS)[2]
    v = abs((nxt if nxt is not None else -W) - dx)
    k = int(min(cfg["whip"]["max_blur_px"], v * cfg["whip"]["shutter"]))
    return cv2.blur(img, (k, 1)) if k > 2 else img


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    cfg = load(preset_dir(job) / "camera.json")
    if cfg is None:
        sys.exit(f"no camera.json in {preset_dir(job)}")
    cuts = load(job / "transcript" / "cuts.json")
    raw = job / cuts["source"]
    segs = cuts["segments"]
    extra = load(job / "camera.src.json", {})
    screen = extra.get("mode") == "screen"
    track = None if screen else face_track(job, raw, cfg)
    plan = build_plan(job, cfg, track)
    seg_start, acc = [], 0.0
    for s in segs:
        seg_start.append(acc)
        acc += s["out"] - s["in"]
    if "--plan" in sys.argv:
        for r in plan["runs"]:
            print(f"{r['start']:7.2f}-{r['end']:7.2f}  {r['level']:3}  anchor {r['anchor']}")
        for f in plan["focus"]:
            print(f"focus {f['start']:.2f}-{f['end']:.2f}  x{f['s']:.2f} at {f['c']}  {f['why']}")
        for sc in plan["scenes"]:
            print(f"scene {sc['start']:.2f}-{sc['end']:.2f}")
        return

    sync = load(job / "sync.json", {})
    rate, off = sync.get("picture_late_ms_per_s", 0.0) / 1000, sync.get("picture_late_ms", 0.0) / 1000

    def video_time(ts):  # where the picture for audio time ts was stamped
        return ts * (1 + rate) + off

    luts = curves(cfg)
    face_top = 0.0 if screen else float(np.median([r[2] - r[4] / 2 for r in track]))  # 0: no sky filter
    smap = static_map(cfg, face_top)
    fps_in = src_fps(raw)
    v0 = video_start(raw)
    ds = cfg["screen"]["decode_scale"] if screen else 1.0
    stab = stab_track(job, raw, cfg) if screen and extra.get("stabilize", True) else None

    def grade(img, face):  # face mode relights before the move; screen mode grades the frame after it
        if extra.get("relight") is False:  # camera.src.json: the take is already lit well (short-05)
            return img
        return relight(img, face, cfg, luts, smap) if face is not None else \
            np.clip(luts[0][img] * smap, 0, 255).astype(np.uint8)

    if "--still" in sys.argv:
        t = float(sys.argv[sys.argv.index("--still") + 1])
        ts = video_time(src_time(segs, seg_start, t))
        dw, dh = int(W * ds), int(H * ds)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ts:.3f}", "-i", str(raw), "-frames:v", "1", "-vf",
                            f"scale={dw}:{dh}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           capture_output=True, check=True)
        img = np.frombuffer(r.stdout, np.uint8).reshape(dh, dw, 3)
        s, c, dx = pose(plan, cfg, t)
        if screen:
            sh = stab[min(len(stab) - 1, max(0, int(round((ts - v0) * fps_in))))] if stab is not None else (0, 0)
            out = grade(transform(img, s, c, dx or 0.0, ds, sh), None)
        else:
            out = transform(grade(img, face_at(track, ts)), s, c, dx or 0.0)
        side = np.hstack([cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA), out])
        (job / "camera").mkdir(exist_ok=True)
        cv2.imwrite(str(job / "camera" / "still.png"), cv2.resize(side, (W, H // 2)))
        print(f"still: {job / 'camera' / 'still.png'} (scale {s:.3f}, centre {[round(v) for v in c]})")
        return

    n_out = int(round(plan["total"] * FPS))
    out_path = job / "camera" / "base.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", str(out_path)], stdin=subprocess.PIPE)
    src = frames(raw, size=(int(W * ds), int(H * ds)))
    ci, cur, lit, lit_i = -1, None, None, None
    blank = np.full((H, W, 3), (16, 10, 11), np.uint8)
    for k in range(n_out):
        t = k / FPS
        ts = video_time(src_time(segs, seg_start, t))
        need = int((ts - v0) * fps_in + 0.5)  # nearest frame (frame i is stamped v0 + i / fps)
        while ci < need:
            nxt = next(src, None)
            if nxt is None:
                break
            cur = nxt
            ci += 1
        s, c, dx = pose(plan, cfg, t)
        if dx is None:
            enc.stdin.write(blank.tobytes())  # a scene covers the frame
            continue
        if screen:
            sh = stab[min(len(stab) - 1, max(0, ci))] if stab is not None else (0.0, 0.0)
            img = whip_blur(grade(transform(cur, s, c, dx, ds, sh), None), plan, cfg, t, dx)
        else:
            if lit_i != ci:
                lit, lit_i = grade(cur, face_at(track, ts)), ci
            img = whip_blur(transform(lit, s, c, dx), plan, cfg, t, dx)
        enc.stdin.write(img.tobytes())
        if k % 300 == 0:
            print(f"  {t:6.1f}s / {plan['total']:.1f}s")
    enc.stdin.close()
    enc.wait()
    print(f"camera: {out_path} ({n_out} frames, {len(plan['runs'])} runs, {len(plan['scenes'])} scenes"
          + (f", sync {rate * 1000:+.2f} ms/s {off * 1000:+.0f} ms" if rate or off else "") + ")")


if __name__ == "__main__":
    main()
