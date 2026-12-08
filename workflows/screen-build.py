"""Build the screen for pip.py when there is no screen recording (long-03: the recording came out broken) ->
projects/<job>/screen/Screen.raw.mp4, on the cut timeline (pip.src.json -> "screen_map": [{"cut_from": 0, "cut_to": <total>,
"screen_from": 0}]).

The creator's words, long-03: «حط مكان الشرح موقع للي بقوله أو حتى انيميشن». Each part fills a stretch of the cut with
either a real web page (desktop viewport, eased scrolls) or an explainer page drawn in the house look
(workflows/screen-anim.html, seeked frame by frame through its tick(t), like kinetic.py).

  python workflows/screen-build.py projects/<job>                # every part that changed, then the concat
  python workflows/screen-build.py projects/<job> --plan         # the parts on the cut timeline
  python workflows/screen-build.py projects/<job> --still 3 [t]  # a PNG of part 3 (its middle, or t s in) -> screen/still.png
  python workflows/screen-build.py projects/<job> --jobs 3       # parts in parallel (Edge instances)
  python workflows/screen-build.py projects/<job> --only 19 23   # only these parts (if changed), then the concat

Spec, projects/<job>/screen/screen.json (parts back to back from 0 to the cut's end):
  {"size": [1920, 1036],                        # the window's aspect (pip.json looks: 1792x966), even sizes for x264
   "parts": [
     {"w": 57, "site": "https://www.canva.com/templates/", "keys": [[0, 0], ["w70", 900], [14, 900]],
      "wait_ms": 2500, "zoom": 1.0, "hide": ["#cookie-bar"], "why": ""},   # keys [t, scroll px], eased in-out between
     {"w": 159, "anim": {"kind": "list", "title": "...", "items": [{"text": "...", "icon": "money", "w": 165}]}}]}
A part starts on word "w" (words.json index, at its cut time; or "at": cut seconds; the first part starts at 0) and
runs to the next part's start (the last one to the cut's end). Any "w": <index> inside an anim spec (or "<name>_w",
or a key time "w<index>") becomes "t" / "<name>_t": seconds from the part's start, so each item lands on its spoken
word. "anim" is a spec for workflows/screen-anim.html (kinds: title, list, flow, chat, graph, progress, versus,
terminal, player, grid, calc; see the file), or a path to a hand-written page. Or "image" / "video": a screenshot or a screen recording of the creator's own accounts
(job-relative path) in a rounded window with a slow push (render_media: "focus", "push", "from", "speed", "crop"). Each part renders to
screen/parts/<n>.mp4 and is re-rendered only when its spec changes. A site that blocks headless browsers (Etsy asks
for a CAPTCHA: never solve one) or shows a wall becomes an anim part: look at --still before the full render.
"""
import hashlib
import json
import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FPS = 30
TEMPLATE = REPO / "workflows" / "screen-anim.html"
# Structure leads its word (presets/youtube/default/animations.md -> Motion timing): a list item, a flow node, a chat
# bubble lands 6 frames before it is said; a number or price lands on its word.
LEAD_S = 6 / FPS
STRUCTURE = {"items", "nodes", "msgs", "cards", "rows", "pills", "cols"}   # screen-anim.html lists that are structure
SEEK_JS = "t => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; } if (window.tick) window.tick(t); }"
REDACT_JS = r"""() => {
  const re = /(\+?\d[\d\s\-]{8,}\d)|([\w.+-]+@[\w-]+\.[\w.]+)/g;
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const hits = [];
  while (w.nextNode()) { const n = w.currentNode; re.lastIndex = 0; if (re.test(n.nodeValue)) hits.push(n); }
  for (const n of hits) {
    const s = document.createElement("span");
    s.innerHTML = n.nodeValue.replace(/[&<>]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;"}[c]))
      .replace(re, m => `<span style="filter:blur(7px);display:inline-block">${m}</span>`);
    n.replaceWith(s);
  }
  return hits.length;
}"""
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 "
      "Edg/130.0.0.0")


def load(p, d=None):
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else d


def inout(u):
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, u)))


def scroll_at(keys, t):
    if not keys:
        return 0
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, y0), (t1, y1) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            return y0 + (y1 - y0) * inout((t - t0) / max(1e-3, t1 - t0))
    return keys[-1][1]


class Clock:
    """Word index -> cut seconds (the start of the word; a dropped word lands on the next kept sound)."""
    def __init__(self, job):
        self.segs = load(job / "transcript" / "cuts.json")["segments"]
        self.words = load(job / "transcript" / "words.json")["words"]
        self.total = sum(s["out"] - s["in"] for s in self.segs)

    def raw(self, ts):
        acc = 0.0
        for s in self.segs:
            if ts < s["in"]:
                return acc
            if ts <= s["out"]:
                return acc + ts - s["in"]
            acc += s["out"] - s["in"]
        return acc

    def word(self, i):
        return self.raw(self.words[i]["start"])


def localize(x, t0, clock, item=False):
    """Every "w": <word index> in a spec -> "t": seconds from t0 ("<name>_w" -> "<name>_t"). An item of a list
    (STRUCTURE) leads its word by LEAD_S unless its text holds a number; title words stay on theirs."""
    if isinstance(x, list):
        return [localize(v, t0, clock, item) for v in x]
    if not isinstance(x, dict):
        return x
    out = {}
    lead = LEAD_S if item and not re.search(r"[0-9٠-٩]", str(x.get("text", ""))) else 0.0
    for k, v in x.items():
        if k == "w" and isinstance(v, int):
            out["t"] = round(max(0.0, clock.word(v) - t0 - lead), 3)
        elif k.endswith("_w") and isinstance(v, int):
            out[k[:-2] + "_t"] = round(clock.word(v) - t0, 3)
        else:
            out[k] = localize(v, t0, clock, k in STRUCTURE)
    return out


def parts_of(job, spec, clock):
    starts = [0.0 if i == 0 else round(clock.word(p["w"]) if "w" in p else p["at"], 3) for i, p in enumerate(spec["parts"])]
    tpl = TEMPLATE.read_bytes()
    out = []
    for i, p in enumerate(spec["parts"]):
        start, to = starts[i], (starts[i + 1] if i + 1 < len(starts) else round(clock.total, 3))
        p = dict(p, n=i, start=start, to=to, dur=round(to - start, 3))
        if p["dur"] <= 0:
            sys.exit(f"part {i}: starts at {start:.2f}s, not before the next part ({to:.2f}s)")
        if p.get("keys"):
            p["keys"] = [[round(clock.word(int(k[1:])) - start, 3) if isinstance(k, str) else k, y] for k, y in p["keys"]]
        if isinstance(p.get("anim"), dict):
            p["anim"] = localize(p["anim"], start, clock)
        h = hashlib.sha1(json.dumps({k: v for k, v in p.items() if k not in ("why", "n")}, sort_keys=True,
                                    ensure_ascii=False).encode())
        h.update(json.dumps(spec.get("size")).encode())
        if p.get("anim") is not None:
            h.update(tpl)
        if isinstance(p.get("anim"), str):
            h.update((job / p["anim"]).read_bytes())
        if p.get("image") or p.get("video"):
            st = (job / (p.get("image") or p["video"])).stat()
            h.update(f"{st.st_size}|{st.st_mtime_ns}|media-v1".encode())
        p["hash"] = h.hexdigest()[:12]
        out.append(p)
    return out


def icons_js():
    import importlib.util
    sp = importlib.util.spec_from_file_location("kinetic", REPO / ".claude/skills/graphics-build/kinetic.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return {k: "".join(svg.replace("<path", '<path class="acc"') if acc else svg for svg, acc in v) for k, v in m.ICONS.items()}


def anim_page(job, p):
    """The part's page: a hand-written file, or screen-anim.html with its spec injected."""
    if isinstance(p["anim"], str):
        return job / p["anim"]
    page = job / "screen" / "anim" / f"{p['n']:02d}.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    html = TEMPLATE.read_text(encoding="utf-8").replace("%FONT%", (REPO / "assets/fonts/HouseFont.otf").as_uri())
    inject = (f"<script>window.SPEC={json.dumps(p['anim'], ensure_ascii=False)};"
              f"window.ICONS={json.dumps(icons_js(), ensure_ascii=False)};</script>")
    page.write_text(html.replace("<body>", "<body>" + inject, 1), encoding="utf-8")
    return page


def stage_png(W, H, path):
    """The house stage (screen-anim.html #stage): ink with a violet glow from the top."""
    import numpy as np
    from PIL import Image
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W * 0.5) / (W * 1.1)) ** 2 + ((y - H * 0.18) / (H * 0.9)) ** 2)
    stops = [(0.0, (0x24, 0x12, 0x45)), (0.45, (0x12, 0x0B, 0x22)), (0.8, (0x0B, 0x0A, 0x10)), (9.0, (0x0B, 0x0A, 0x10))]
    rgb = np.zeros((H, W, 3), np.float32)
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        m = (d >= d0) & (d < d1)
        u = ((d - d0) / (d1 - d0))[m][:, None]
        rgb[m] = np.array(c0) * (1 - u) + np.array(c1) * u
    Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).save(path)


def window_layers(W, H, ww, wh, x0, y0, path_bg, path_mask, path_rim, R=26):
    """Shadow + glow under the window (on the stage), the window's rounded mask, and the lavender rim on top."""
    from PIL import Image, ImageDraw, ImageFilter
    bg = Image.open(path_bg).convert("RGB")
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 18, x0 + ww, y0 + wh + 18], R, fill=150)
    bg.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), sh.filter(ImageFilter.GaussianBlur(28)))
    gl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(gl).rounded_rectangle([x0, y0, x0 + ww, y0 + wh], R, fill=70)
    bg.paste(Image.new("RGB", (W, H), (139, 92, 246)), (0, 0), gl.filter(ImageFilter.GaussianBlur(34)))
    bg.save(path_bg)
    m = Image.new("L", (ww, wh), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, ww - 1, wh - 1], R, fill=255)
    m.save(path_mask)
    rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle([x0, y0, x0 + ww, y0 + wh], R, outline=(196, 181, 253, 110), width=2)
    rim.save(path_rim)


def render_media(job, spec, p, still=None):
    """A part from a screenshot ("image") or a screen recording ("video") of the creator's own accounts: the media in a
    rounded window on the house stage, with a slow push toward "focus" ([fx, fy] of the media, 0-1; default centre).
    Video options: "from" (source s), "speed" (x), "crop" [x, y, w, h] in source pixels; it holds its last frame."""
    from PIL import Image
    W, H = spec.get("size", [1920, 1036])
    pdir = job / "screen" / "parts"
    pdir.mkdir(parents=True, exist_ok=True)
    out = pdir / f"{p['n']:02d}.mp4"
    n = max(1, round(p["to"] * FPS) - round(p["start"] * FPS))
    src = job / (p.get("image") or p["video"])
    if p.get("image"):
        sw, sh = Image.open(src).size
    else:
        sw, sh = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                          "stream=width,height", "-of", "csv=p=0", str(src)],
                                         capture_output=True, text=True, check=True).stdout.strip().split(","))
    cx, cy, cw, ch = p.get("crop", [0, 0, sw, sh])
    S = 2  # build at 2x, push with zoompan, scale down: no stair-step on the slow zoom
    k = min((W - 2 * p.get("margin", 64)) / cw, (H - 2 * p.get("margin", 64)) / ch)
    ww, wh = int(cw * k * S) // 2 * 2, int(ch * k * S) // 2 * 2
    x0, y0 = (W * S - ww) // 2, (H * S - wh) // 2
    tmp = pdir / f"_{p['n']:02d}"
    tmp.mkdir(exist_ok=True)
    stage_png(W * S, H * S, tmp / "bg.png")
    window_layers(W * S, H * S, ww, wh, x0, y0, tmp / "bg.png", tmp / "mask.png", tmp / "rim.png", R=26 * S)
    fx, fy = p.get("focus", [0.5, 0.5])
    push = p.get("push", 0.06)
    zx, zy = x0 + fx * ww, y0 + fy * wh  # the push centres on the focus point
    zp = (f"zoompan=z='1+{push}*on/{max(1, n - 1)}':x='{zx}-({zx})/zoom':y='{zy}-({zy})/zoom':d=1:s={W}x{H}:fps={FPS}")
    if p.get("image"):
        media = (f"[1:v]crop={cw}:{ch}:{cx}:{cy},scale={ww}:{wh}:flags=lanczos,format=rgba[m]")
        ins = ["-loop", "1", "-i", str(src)]
    else:
        sp = p.get("speed", 1.0)
        media = (f"[1:v]crop={cw}:{ch}:{cx}:{cy},setpts=(PTS-STARTPTS)/{sp},fps={FPS},"
                 f"tpad=stop_mode=clone:stop_duration={p['dur'] + 1},scale={ww}:{wh}:flags=lanczos,format=rgba[m]")
        ins = ["-ss", str(p.get("from", 0)), "-i", str(src)]
    graph = (f"{media};[2:v]format=gray[k];[m][k]alphamerge[mk];[0:v][mk]overlay={x0}:{y0}:shortest=0[a];"
             f"[a][3:v]overlay=0:0,{zp},format=yuv420p[v]")
    frames = 1 if still is not None else n
    if still is not None:
        t = p["dur"] / 2 if still == "mid" else float(still)
        graph = graph.replace(f"*on/{max(1, n - 1)}", f"*{round(t * FPS)}/{max(1, n - 1)}")
        if p.get("video"):
            ins = ["-ss", str(p.get("from", 0) + t * p.get("speed", 1.0)), "-i", str(src)]
    target = job / "screen" / "still.png" if still is not None else out
    cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(tmp / "bg.png"), *ins,
           "-loop", "1", "-i", str(tmp / "mask.png"), "-loop", "1", "-i", str(tmp / "rim.png"),
           "-filter_complex", graph, "-map", "[v]", "-frames:v", str(frames)]
    cmd += [] if still is not None else ["-c:v", "libx264", "-crf", "15", "-preset", "fast", "-r", str(FPS)]
    subprocess.run(cmd + [str(target)], check=True)
    if still is not None:
        return target
    (pdir / f"{p['n']:02d}.hash").write_text(p["hash"])
    print(f"  part {p['n']:02d}  {p['start']:7.2f}-{p['to']:7.2f}s  {p.get('image') or p.get('video')}", flush=True)
    return out


def render_part(job, spec, p, still=None):
    if p.get("image") or p.get("video"):
        return render_media(job, spec, p, still)
    from playwright.sync_api import sync_playwright
    W, H = spec.get("size", [1920, 1036])
    dsf = 1.5 * p.get("zoom", 1.0)
    vw, vh = round(W / dsf), round(H / dsf)
    pdir = job / "screen" / "parts"
    pdir.mkdir(parents=True, exist_ok=True)
    out = pdir / f"{p['n']:02d}.mp4"
    n = max(1, round(p["to"] * FPS) - round(p["start"] * FPS))  # frame-exact boundaries: no drift over the concat
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True, args=["--disable-blink-features=AutomationControlled"])
        page = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, user_agent=UA,
                                   locale="en-US").new_page()
        if p.get("site"):
            try:
                page.goto(p["site"], wait_until="networkidle", timeout=45000)
            except Exception:  # noqa: BLE001  long-polling sites never go idle; what loaded is enough
                pass
            page.wait_for_timeout(p.get("wait_ms", 2500))
            for sel in p.get("hide", []):  # cookie bars, sign-in nags
                page.add_style_tag(content=f"{sel} {{ display: none !important; }}")
            page.add_style_tag(content="::-webkit-scrollbar { display: none; } html { scrollbar-width: none; }")
            if p.get("redact", True):  # the creator, long-04: blur any phone number, email or account data on screen
                page.evaluate(REDACT_JS)
        else:
            page.goto(anim_page(job, p).as_uri(), wait_until="load")
            page.wait_for_timeout(400)
        keys = p.get("keys", [[0, 0]])
        if still is not None:
            t = p["dur"] / 2 if still == "mid" else float(still)
            if p.get("site"):
                page.evaluate(f"window.scrollTo(0, {int(scroll_at(keys, t))})")
                page.wait_for_timeout(300)
            else:
                page.evaluate(SEEK_JS, t)
            page.screenshot(path=str(job / "screen" / "still.png"))
            browser.close()
            return job / "screen" / "still.png"
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS),
                                "-i", "-", "-vf", f"scale={W}:{H}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "15",
                                "-preset", "fast", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
        last_y, shot = None, None
        for i in range(n):
            t = i / FPS
            if p.get("site"):
                y = int(round(scroll_at(keys, t)))
                if y != last_y or shot is None or p.get("live"):
                    page.evaluate(f"window.scrollTo(0, {y})")
                    shot = page.screenshot(type="jpeg", quality=92)
                    last_y = y
            else:
                page.evaluate(SEEK_JS, t)
                shot = page.screenshot(type="jpeg", quality=92)
            enc.stdin.write(shot)
        enc.stdin.close()
        enc.wait()
        browser.close()
    (pdir / f"{p['n']:02d}.hash").write_text(p["hash"])
    print(f"  part {p['n']:02d}  {p['start']:7.2f}-{p['to']:7.2f}s  {p.get('site') or 'anim'}", flush=True)
    return out


def main():
    job = Path(sys.argv[1]).resolve()
    spec = load(job / "screen" / "screen.json")
    if not spec:
        sys.exit(f"no {job / 'screen' / 'screen.json'}")
    clock = Clock(job)
    parts = parts_of(job, spec, clock)
    if "--plan" in sys.argv:
        for p in parts:
            what = p.get("site") or p.get("image") or p.get("video") or (
                p["anim"].get("kind") if isinstance(p["anim"], dict) else p["anim"])
            print(f"{p['n']:02d}  {p['start']:7.2f}-{p['to']:7.2f}  ({p['dur']:5.1f}s)  {what}  {p.get('why', '')}")
        return
    if "--still" in sys.argv:
        k = sys.argv.index("--still")
        t = sys.argv[k + 2] if len(sys.argv) > k + 2 and not sys.argv[k + 2].startswith("--") else "mid"
        print(render_part(job, spec, parts[int(sys.argv[k + 1])], still=t))
        return
    pdir = job / "screen" / "parts"
    todo = [p for p in parts if not ((pdir / f"{p['n']:02d}.hash").exists()
                                     and (pdir / f"{p['n']:02d}.hash").read_text() == p["hash"]
                                     and (pdir / f"{p['n']:02d}.mp4").exists())]
    if "--only" in sys.argv:  # just these parts (an A/B of a few), the rest kept as they are
        only = {int(v) for v in sys.argv[sys.argv.index("--only") + 1:] if v.isdigit()}
        todo = [p for p in todo if p["n"] in only]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
    print(f"screen: {len(parts)} parts, {len(todo)} to render")
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(lambda p: render_part(job, spec, p), todo))
    lst = pdir / "concat.txt"
    lst.write_text("".join(f"file '{p['n']:02d}.mp4'\n" for p in parts))
    out = job / "screen" / "Screen.raw.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    print(f"screen: {out}")


if __name__ == "__main__":
    main()
