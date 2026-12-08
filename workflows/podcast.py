"""Podcast camera: one locked 4K wide two-shot -> a multi-angle 16:9 edit -> projects/<job>/camera/base.mp4.

For a seated two-person talk filmed on one 4K camera (podcast-*, 2026-12-05). The angles are crops of the 4K frame:
wide (the whole set), close on the guest, close on the host, and a tight close for key lines. Each shot pushes in
slowly; a key line (podcast.src.json -> "push_at") pushes harder. Reference: youtube.com/watch?v=7A85xGv8C-A
(cuts every 4-12 s, wide <-> close, slow 110-120 % pushes on the key points). preview.py picks base.mp4 up like
camera.py's, so the audio, grade, graphics, SFX and intro all work as on any long-form job.

  python workflows/podcast.py projects/<job> --faces     # camera/faces.json: both faces + mouth opening, 10 fps
  python workflows/podcast.py projects/<job> --plan      # camera-plan.json: who speaks per sentence, the shots
  python workflows/podcast.py projects/<job>             # plan + camera/base.mp4 (1920x1080, 30 fps, cut timeline)
  python workflows/podcast.py projects/<job> --still 12  # camera/still.png at cut time 12 s

Who speaks: there is one mic mix (dual mono), so the speaker is read off the picture: the mouth opening's movement
(MediaPipe face landmarker) on each side during each word; a sentence goes to the side that moved more. The
podcast.src.json -> "speaker" overrides fix a sentence by its first word index: {"412": "host"}.
Sides: the face on the left of the frame is "L", on the right "R"; podcast.src.json -> "host": "R" names the host.
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[1]
FPS = 30
W, H = 1920, 1080
FACE_FPS = 10
DW, DH = 960, 540              # analysis size
SHOT = {"min": 3.5, "max": 11.0, "wide_every": 45.0, "wide_len": (3.0, 5.0),
        "react_after": 14.0, "react_len": 2.2}
ZOOM = {"wide": 1.0, "close": 2.0, "tight": 2.45, "medium": 1.55}   # magnification of the 4K frame -> 1080
# The phone's own noise shows at 1:1 in the close crops (the creator on podcast-ep1: «حاسس ان في نويز»): a light
# spatio-temporal denoise on the 4K region before it is scaled (the camera is locked, so the temporal part is safe).
DENOISE = "hqdn3d=2.5:2:6:4.5"
PUSH = {"drift": 0.06, "key": 0.16}                                  # over a shot: +6 % slow, +16 % on a key line


def load(p, d=None):
    return json.loads(Path(p).read_text(encoding="utf-8-sig")) if Path(p).exists() else d


def save(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def raw_of(job):
    return job / load(job / "transcript" / "cuts.json")["source"]


def frames(raw, w, h, fps=None, ss=None):
    vf = (f"fps={fps}," if fps else "") + f"scale={w}:{h}:flags=area"
    args = ["ffmpeg", "-v", "error"] + (["-ss", f"{ss:.3f}"] if ss else []) + ["-i", str(raw), "-vf", vf,
                                                                              "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(args, stdout=subprocess.PIPE, bufsize=w * h * 3 * 4)
    n = w * h * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                return
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.wait()


# ---------- faces ----------
def faces(job):
    """Each half of the 4K frame (top 60 %) at half size, one face landmarker per half: at 960x540 the faces are ~40 px
    and the landmarker finds none (podcast-ep1)."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    def make():
        return vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(REPO / "assets/models/face_landmarker.task")),
            running_mode=vision.RunningMode.VIDEO, num_faces=1,
            min_face_detection_confidence=0.3, min_tracking_confidence=0.3))
    lms = {"L": make(), "R": make()}
    HW, HH = 1920, 1296                         # one half: 1920 x 1296 of the 4K frame (60 % of the height)
    out = []
    try:
        for i, img in enumerate(frames(raw_of(job), 1920, 1080, FACE_FPS)):   # 1920x1080 = 4K at half size
            t = i / FACE_FPS
            row = {}
            for s, x0 in (("L", 0), ("R", 960)):
                crop = np.ascontiguousarray(img[:HH // 2, x0:x0 + HW // 2])
                res = lms[s].detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                                                       data=cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)), int(t * 1000))
                if not res.face_landmarks:
                    continue
                f = res.face_landmarks[0]
                xs = [(x0 + p.x * 960) / 1920 for p in f]
                ys = [p.y * HH / 2 / 1080 for p in f]
                fh = max(1e-4, max(ys) - min(ys))
                mouth = (f[14].y - f[13].y) * HH / 2 / 1080 / fh
                row[s] = [round((min(xs) + max(xs)) / 2, 4), round((min(ys) + max(ys)) / 2, 4),
                          round(max(xs) - min(xs), 4), round(fh, 4), round(mouth, 4)]
            out.append(row)
            if i % 600 == 0:
                print(f"faces {t:.0f}s {row}", flush=True)
    finally:
        for l in lms.values():
            l.close()
    (job / "camera").mkdir(exist_ok=True)
    save(job / "camera" / "faces.json", {"fps": FACE_FPS, "rows": out})
    print(f"faces: {len(out)} samples ({sum('L' in r for r in out)} L, {sum('R' in r for r in out)} R) -> camera/faces.json")


def face_boxes(fj):
    """Median face box per side over the take (the camera is locked)."""
    box = {}
    for s in "LR":
        v = np.array([r[s][:4] for r in fj["rows"] if s in r])
        box[s] = np.median(v, axis=0).tolist() if len(v) else None
    return box


# ---------- speaker + plan ----------
def words_of(job):
    w = load(job / "transcript" / "words.json")
    return w["words"] if isinstance(w, dict) else w


def cut_map(job):
    segs = load(job / "transcript" / "cuts.json")["segments"]
    acc, m = 0.0, []
    for s in segs:
        m.append((s["in"], s["out"], acc))
        acc += s["out"] - s["in"]
    return m, acc


def to_cut(m, t, near=False):
    """Raw time -> cut time; None if t was cut out, unless near (then a removed gap collapses onto its edge)."""
    for a, b, c in m:
        if a - 1e-3 <= t <= b + 1e-3:
            return c + min(max(t, a), b) - a
    if near:
        for a, b, c in m:
            if t < a:
                return c
        return m[-1][2] + m[-1][1] - m[-1][0]
    return None


def sentences(words, m, gap=0.45):
    """Kept words grouped into sentences: a pause >= gap, a jump cut, or end punctuation splits them."""
    out, cur = [], []
    for i, w in enumerate(words):
        if "start" not in w or to_cut(m, (w["start"] + w["end"]) / 2) is None:
            continue
        if cur:
            p = words[cur[-1]]
            jc = to_cut(m, w["start"], True) - to_cut(m, p["end"], True) < (w["start"] - p["end"]) - 0.05
            if w["start"] - p["end"] >= gap or jc or str(p.get("word", "")).strip()[-1:] in ".?!؟":
                out.append(cur)
                cur = []
        cur.append(i)
    if cur:
        out.append(cur)
    return out


def speaker_of(fj, a, b):
    rows, fps = fj["rows"], fj["fps"]
    i0, i1 = max(0, int(a * fps)), min(len(rows), int(b * fps) + 1)
    sc = {}
    for s in "LR":
        v = [rows[i][s][4] for i in range(i0, i1) if s in rows[i]]
        sc[s] = float(np.std(v) + np.mean(np.abs(np.diff(v)))) if len(v) > 2 else 0.0
    return max(sc, key=sc.get), sc


def build_plan(job):
    src = load(job / "podcast.src.json", {})
    host = src.get("host", "R")
    fj = load(job / "camera" / "faces.json")
    if fj is None:
        sys.exit("run --faces first")
    words = words_of(job)
    m, total = cut_map(job)
    sents = []
    for idx in sentences(words, m):
        a, b = words[idx[0]]["start"], words[idx[-1]]["end"]
        spk, sc = speaker_of(fj, a, b)
        sents.append({"w0": idx[0], "w1": idx[-1], "start": to_cut(m, a, True), "end": to_cut(m, b, True), "spk": spk,
                      "score": {k: round(v, 4) for k, v in sc.items()},
                      "text": " ".join(str(words[i].get("word", "")) for i in idx)})
    # smooth: a sentence under 1.2 s between two of the other side's goes to that side (a misread "اه" or nod)
    for i in range(1, len(sents) - 1):
        s = sents[i]
        if s["end"] - s["start"] < 1.2 and sents[i - 1]["spk"] == sents[i + 1]["spk"] != s["spk"]:
            s["spk"] = sents[i - 1]["spk"]
    for s in sents:   # hand fixes win over the smoothing (podcast-ep2: a short «بإذن الله» flipped back)
        s["spk"] = {"host": host, "guest": "LR"[host == "L"]}.get(src.get("speaker", {}).get(str(s["w0"])), s["spk"])
    # speaker turns
    turns = []
    for s in sents:
        if turns and turns[-1]["spk"] == s["spk"]:
            turns[-1]["end"], turns[-1]["sents"] = s["end"], turns[-1]["sents"] + [s]
        else:
            turns.append({"spk": s["spk"], "start": s["start"], "end": s["end"], "sents": [s]})
    turns[0]["start"] = 0.0
    for a, b in zip(turns, turns[1:]):
        b["start"] = a["end"] = round((a["end"] + b["start"]) / 2, 3)   # switch in the pause
    turns[-1]["end"] = total
    push_at = {int(k) for k in src.get("push_at", [])}
    jumps = [c for _, _, c in m[1:]]
    # candidate cut points: sentence starts (best), then word starts after a short pause
    sent_starts = {round(s["start"], 3) for s in sents}
    word_starts = []
    for s in sents:
        for i in range(s["w0"] + 1, s["w1"] + 1):
            if "start" in words[i] and "end" in words[i - 1] and words[i]["start"] - words[i - 1]["end"] >= 0.2:
                word_starts.append(to_cut(m, words[i]["start"], True))
    shots, since_wide, cycle = [], 0.0, ["close", "medium"]
    for ti, t in enumerate(turns):
        pos, k = t["start"], 0
        while pos < t["end"] - 0.01:
            jc = [x for x in jumps if pos + 0.5 < x < min(t["end"] - 0.5, pos + SHOT["max"])]
            if jc:
                end = jc[0]                                      # a jump cut is hidden by a change of angle
            elif t["end"] - pos <= SHOT["max"]:
                end = t["end"]
            else:
                lo, hi, aim = pos + SHOT["min"], min(pos + SHOT["max"], t["end"] - SHOT["min"]), pos + 7.0
                c1 = [x for x in sent_starts if lo <= x <= hi]
                c2 = [x for x in word_starts if lo <= x <= hi]
                end = min(c1 or c2 or [pos + 7.0], key=lambda x: abs(x - aim))
            ln = end - pos
            if ti == 0 and k == 0:
                kind = "wide"                                    # open on the set
            elif k > 0 and since_wide >= SHOT["wide_every"] and ln <= 7:
                kind = "wide"
            else:
                kind = cycle[k % 2]
            key = any(pos - 0.05 <= to_cut(m, words[w]["start"], True) < end for w in push_at if w < len(words))
            if key and kind != "wide":
                kind = "tight"
            shots.append({"start": round(pos, 3), "end": round(end, 3), "kind": kind,
                          "subj": None if kind == "wide" else t["spk"], "push": PUSH["key"] if key else PUSH["drift"]})
            since_wide = 0.0 if kind == "wide" else since_wide + ln
            pos, k = end, k + 1
    # a reaction cut to the listener inside a long monologue (2.2 s, at a sentence start mid-turn)
    if src.get("reactions", True):
        extra = []
        for t in turns:
            if t["end"] - t["start"] < 2 * SHOT["react_after"]:
                continue
            mid = [s["start"] for s in t["sents"] if t["start"] + SHOT["react_after"] < s["start"] < t["end"] - 6]
            if mid:
                extra.append((mid[len(mid) // 2], "LR"[t["spk"] == "L"]))
        gp = load(job / "graphics-plan.json", {}).get("graphics", [])
        busy = [(g["start"] - 0.5, g["end"] + 0.5) for g in gp]   # a key-line card stays on its speaker (podcast-ep1)
        for at, who in extra:
            if any(a < at + SHOT["react_len"] and at < b for a, b in busy):
                continue
            for i, sh in enumerate(shots):
                if sh["start"] < at < sh["end"] - SHOT["react_len"] - 2 and at - sh["start"] >= 2:
                    rest = dict(sh, start=round(at + SHOT["react_len"], 3))
                    sh["end"] = round(at, 3)
                    shots[i + 1:i + 1] = [{"start": round(at, 3), "end": rest["start"], "kind": "close", "subj": who,
                                           "push": 0.03, "react": True}, rest]
                    break
    for o in src.get("shots", []):      # hand overrides: {"at": cut_s, "kind": "wide"|"close"|..., "subj": "L"|"R"}
        for sh in shots:
            if sh["start"] <= o["at"] < sh["end"]:
                sh.update({k: v for k, v in o.items() if k != "at"})
    plan = {"total": total, "host": host, "boxes": face_boxes(fj), "shots": shots,
            "sentences": [{k: s[k] for k in ("w0", "start", "end", "spk", "text")} for s in sents]}
    save(job / "camera-plan.json", plan)
    return plan


def crop_size(z, aspect=None):
    """The 4K window a zoom z covers at the output's aspect. Landscape: the full width over z (as before); a taller
    aspect (4:5, podcast-*-4x5, 2026-12-06) keeps the same height over z, so a close stays a close, and trims the width."""
    a = aspect or W / H
    return (3840 / z, 3840 / z / a) if a >= 1.7 else (2160 / z * a, 2160 / z)


def crop_for(plan, sh, u, aspect=None):
    """(scale, cx, cy) in 4K pixels for shot sh at progress u in [0,1]."""
    z = ZOOM[sh["kind"]] * (1 + sh["push"] * (u * u * (3 - 2 * u) * 0.5 + u * 0.5))
    a = aspect or W / H
    if sh["subj"] is None:
        bL, bR = plan["boxes"]["L"], plan["boxes"]["R"]
        cx = (bL[0] + bR[0]) / 2 * 3840 if bL and bR else 1920
        cy = 1080 + ((bL[1] + bR[1]) / 2 * 2160 - 1080) * 0.6 if bL and bR else 1080
    else:
        b = plan["boxes"][sh["subj"]]
        cx, fy = b[0] * 3840, b[1] * 2160
        cw, ch = crop_size(z, a)
        cy = fy + ch * 0.17               # the face centre sits at 1/3 of the frame height
        if sh["kind"] == "medium":
            cx += (1 if sh["subj"] == "L" else -1) * cw * (0.12 if a >= 1.7 else 0.06)   # lead room toward the other person
    cw, ch = crop_size(z, a)
    bL, bR = plan["boxes"].get("L"), plan["boxes"].get("R")
    if sh["subj"] is not None and bL and bR:
        # a single's window stays on its own side of the set: the other person's hands (the host gestures toward the
        # guest) never reach into it (the creator, 2026-12-06: «كادر الضيف ... ساعات ايدي بتبان»). The window may not
        # cross the middle between the two faces; if it is wider than that side, it zooms in until it fits.
        mid = (bL[0] + bR[0]) / 2 * 3840 + (-1 if sh["subj"] == "L" else 1) * 0.01 * 3840
        room = mid if sh["subj"] == "L" else 3840 - mid
        if cw > room:
            k = cw / room
            z *= k
            cy = cy - ch * 0.17 + ch / k * 0.17
            cw, ch = crop_size(z, a)
        cx = min(cx, mid - cw / 2) if sh["subj"] == "L" else max(cx, mid + cw / 2)
    cx = min(max(cx, cw / 2), 3840 - cw / 2)
    cy = min(max(cy, ch / 2), 2160 - ch / 2)
    return z, cx, cy


def shot_at(plan, t):
    for sh in plan["shots"]:
        if sh["start"] <= t < sh["end"]:
            return sh
    return plan["shots"][-1]


def render_frame(img4k, half, z, cx, cy):
    if z < 1.6:   # mostly downscaling: warp from the half-size frame (no aliasing); z = out px per half px
        src, k, cx, cy = half, z, cx / 2, cy / 2
    else:
        src, k = img4k, z / 2
    M = np.float32([[k, 0, W / 2 - k * cx], [0, k, H / 2 - k * cy]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR if k <= 1.0 else cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def src_time_fn(job):
    segs = load(job / "transcript" / "cuts.json")["segments"]
    starts, acc = [], 0.0
    for s in segs:
        starts.append(acc)
        acc += s["out"] - s["in"]

    def f(t):
        for s, c in zip(segs, starts):
            if t < c + (s["out"] - s["in"]):
                return s["in"] + t - c
        return segs[-1]["out"]
    return f


def render(job, plan, still=None):
    raw = raw_of(job)
    st = src_time_fn(job)
    sync = load(job / "sync.json", {})
    off = sync.get("picture_late_ms", 0.0) / 1000
    if still is not None:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{st(still) + off:.3f}", "-i", str(raw), "-frames:v", "1",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
        img = np.frombuffer(r.stdout, np.uint8).reshape(2160, 3840, 3)
        sh = shot_at(plan, still)
        u = (still - sh["start"]) / max(0.01, sh["end"] - sh["start"])
        out = render_frame(img, cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA), *crop_for(plan, sh, u))
        cv2.imwrite(str(job / "camera" / "still.png"), out)
        print(f"still {still}s: {sh['kind']} {sh['subj']} -> camera/still.png")
        return
    enc = subprocess.Popen(["ffmpeg", "-v", "warning", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "16",
                            "-b:v", "0", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", str(job / "camera" / "base.mp4")], stdin=subprocess.PIPE)
    # Piece by piece (a shot inside one cut segment): ffmpeg decodes only that raw range and crops it to the box the
    # shot's push covers, scaled so the tightest crop still maps 1:1 or better; Python only eases the push. Piping
    # whole 4K frames ran at 4 fps (podcast-ep1).
    segs = load(job / "transcript" / "cuts.json")["segments"]
    pieces, acc = [], 0.0
    for sg in segs:
        a0, a1 = acc, acc + sg["out"] - sg["in"]
        for sh in plan["shots"]:
            lo, hi = max(a0, sh["start"]), min(a1, sh["end"])
            if hi - lo > 1e-3:
                pieces.append((lo, hi, sg["in"] + lo - a0, sh))
        acc = a1
    k = 0
    n_total = int(round(plan["total"] * FPS))
    split = W / H < 1.2 and plan["boxes"].get("L") and plan["boxes"].get("R")
    for lo, hi, raw_lo, sh in pieces:
        n = int(round(hi * FPS)) - k
        if n <= 0:
            continue
        us = [((k + i) / FPS - sh["start"]) / max(0.01, sh["end"] - sh["start"]) for i in range(n)]
        if split and sh["kind"] == "wide":
            # portrait (4:5): the two-shot does not fit, so the wide becomes a split, guest on top, host below
            hh = H // 2 // 2 * 2
            top = piece_frames(raw, raw_lo + off, n, [crop_for(plan, dict(sh, kind="close", subj="L"), u, W / hh) for u in us], W, hh)
            bot = piece_frames(raw, raw_lo + off, n, [crop_for(plan, dict(sh, kind="close", subj="R"), u, W / (H - hh)) for u in us], W, H - hh)
            for a, b in zip(top, bot):
                a[-3:] = 17                                     # an ink rule between the two
                b[:3] = 17
                enc.stdin.write(np.vstack([a, b]).tobytes())
        else:
            for img in piece_frames(raw, raw_lo + off, n, [crop_for(plan, sh, u) for u in us], W, H):
                enc.stdin.write(img.tobytes())
        k += n
        print(f"render {k / FPS:.0f}/{plan['total']:.0f}s  {sh['kind']:6} {sh['subj'] or '-'}", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"base: {job / 'camera' / 'base.mp4'} ({k} of {n_total} frames)")


def piece_frames(raw, ss, n, poses, ow, oh):
    """n output frames (ow x oh) of one piece: ffmpeg decodes only the box the poses cover, Python eases the push."""
    a = ow / oh
    sizes = [crop_size(z, a) for z, _, _ in poses]
    x0 = max(0, int(min(cx - cw / 2 for (_, cx, _), (cw, _) in zip(poses, sizes))) - 2)
    x1 = min(3840, int(max(cx + cw / 2 for (_, cx, _), (cw, _) in zip(poses, sizes))) + 3)
    y0 = max(0, int(min(cy - ch / 2 for (_, _, cy), (_, ch) in zip(poses, sizes))) - 2)
    y1 = min(2160, int(max(cy + ch / 2 for (_, _, cy), (_, ch) in zip(poses, sizes))) + 3)
    x0, y0 = x0 - x0 % 2, y0 - y0 % 2
    bw, bh = (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2
    f = min(1.0, ow / min(cw for cw, _ in sizes))       # region scale: the tightest crop still maps 1:1 or better
    rw, rh = int(bw * f) // 2 * 2, int(bh * f) // 2 * 2
    fx, fy = rw / bw, rh / bh
    src = frames_region(raw, ss, n, x0, y0, bw, bh, rw, rh)
    last = None
    try:
        for (z, cx, cy), (cw, ch) in zip(poses, sizes):
            img = next(src, None)
            img = last if img is None else img
            last = img
            kx, ky = ow / cw / fx, oh / ch / fy                # out px per region px
            M = np.float32([[kx, 0, ow / 2 - kx * (cx - x0) * fx], [0, ky, oh / 2 - ky * (cy - y0) * fy]])
            yield cv2.warpAffine(img, M, (ow, oh), flags=cv2.INTER_CUBIC if kx > 1.001 else cv2.INTER_AREA,
                                 borderMode=cv2.BORDER_REPLICATE)
    finally:
        src.close()


def frames_region(raw, ss, n, x, y, w, h, ow, oh):
    args = ["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0.0, ss):.3f}", "-i", str(raw), "-frames:v", str(n),
            "-vf", f"crop={w}:{h}:{x}:{y},{DENOISE},scale={ow}:{oh}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    sz = ow * oh * 3
    try:
        while True:
            b = p.stdout.read(sz)
            if len(b) < sz:
                return
            yield np.frombuffer(b, np.uint8).reshape(oh, ow, 3)
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    if "--faces" in sys.argv:
        return faces(job)
    global W, H
    W, H = load(job / "podcast.src.json", {}).get("size", [W, H])   # e.g. [2134, 1200]: the window of a 1440p frame
    plan = build_plan(job)
    if "--plan" in sys.argv:
        from collections import Counter
        for s in plan["sentences"][:400]:
            print(f"{s['start']:7.2f} {s['spk']} {s['text'][:70]}")
        print(Counter(sh["kind"] for sh in plan["shots"]), len(plan["shots"]), "shots")
        return
    if "--still" in sys.argv:
        return render(job, plan, float(sys.argv[sys.argv.index("--still") + 1]))
    render(job, plan)


if __name__ == "__main__":
    main()
