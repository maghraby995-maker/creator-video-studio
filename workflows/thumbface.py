"""The real-face thumbnail style (approved on long-05, 2026-10-31): one look, built fresh for each video.

The rules live in presets/brand/default/thumbnail.md («The real face»). This file is the HOW. The style is fixed
(dark grid, the creator's face cut out, a glowing hero object behind the head, app-icon tiles of the tools, tilted
windows of the video's real work, one boxed line); WHAT fills it comes from the video itself, every time:
the face frame and expression, the hero (the video's main tool or idea), the icons (only tools named in the video),
the screens (frames of this video's screen), the line (the creator's own words), and the layout.

Spec, projects/<job>/visuals/face.json ({"thumbs": [...]}, one per option):
  {"id": "A", "size": [1280, 720],                  # [1080, 1920] for a reel cover
   "layout": "center" | "left" | "right",           # where the face sits; the hero sits behind it, icons around
   "face": {"src": "intro/Intro.raw.mp4", "t": 33.8, "crop": [x, y, w, h],   # job-relative; a wide crop (shoulders
            "scale": 1.0, "dx": 0, "dy": 0},                                  # off-frame), cut out with birefnet-portrait
   "hero": {"logo": "claude", "color": "#E07A52"},   # assets/logos/<name>.svg tinted, drawn huge behind the head (an SVG:
                                                     # a .png favicon goes blurry at hero size, so it becomes a glowing tile);
                                                     # or {"img": "path.png"} (a 3D object), or {"text": "500", "color"}
   "icons": ["canva", "openai", "github", ...],      # assets/logos/<name>.svg|.png, placed by the layout (up to 13)
   "shots": [{"src": "screen/Screen.raw.mp4", "t": 207}, ...],   # 2-5 frames of this video's work, tilted behind
   "line": "كلود [o]بيشتغل مكاني[/o]",              # [o] Claude orange, [y] violet, [g] green; 3-5 words
   "line_at": "bottom" | "top",
   "pill": "الجزء 1 من 6"}                          # optional
Usage:
  python workflows/thumbface.py projects/<job>      -> visuals/face-<id>.png per option + visuals/face-sheet.png
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
LOGOS = REPO / "assets" / "logos"
FONT = (REPO / "assets/fonts/HouseFont.otf").as_uri()
ORANGE, VIOLET, HL, MONEY, INK = "#F4A67E", "#3B82F6", "#60A5FA", "#22C55E", "#0B0F19"
# tile colours per logo: (background, glyph fill); a .png logo sits on white
TILES = {"claude": ("#D97757", "#fff"), "canva": ("#00C4CC", "#fff"), "openai": ("#fff", "#000"), "elevenlabs": ("#fff", "#000"),
         "googledrive": ("#fff", "#218A5F"), "googlechrome": ("#fff", "#4285F4"), "github": ("#181717", "#fff"),
         "instagram": ("linear-gradient(45deg,#F58529,#DD2A7B,#2E359F)", "#fff"), "tiktok": ("#000", "#fff"),
         "youtube": ("#fff", "#FF0000"), "facebook": ("#1877F2", "#fff"), "linkedin": ("#0A66C2", "#fff"),
         "notion": ("#fff", "#000"), "shopify": ("#95BF47", "#fff"), "gmail": ("#fff", "#EA4335"),
         "googlesheets": ("#fff", "#338E52"), "x": ("#000", "#fff"), "whatsapp": ("#29B166", "#fff")}
# icon slots (x, y, size, tilt) in a 1280x720 frame per layout; a 9:16 cover uses its own four
SLOTS = {"center": [(70, 150, 104, -8), (250, 160, 92, 6), (60, 330, 96, 5), (220, 400, 90, -6), (60, 520, 100, 8), (330, 30, 80, -4),
                    (1110, 150, 100, 7), (960, 200, 90, -6), (1120, 320, 100, -5), (960, 380, 88, 6), (1110, 500, 104, 4),
                    (880, 40, 84, -7), (1170, 430, 70, 6)],
         "left": [(560, 60, 96, -6), (720, 150, 90, 7), (1100, 70, 100, 5), (900, 40, 84, -5), (1150, 230, 92, 6), (640, 260, 80, -4)],
         "right": [(620, 60, 96, 6), (460, 150, 90, -7), (80, 70, 100, -5), (280, 40, 84, 5), (40, 230, 92, -6), (540, 260, 80, 4)]}
TALL = [(70, 560, 170, -8), (830, 520, 160, 7), (60, 1180, 150, 6), (860, 1150, 165, -6)]


def logo(name, fill):
    p = LOGOS / f"{name}.svg"
    if p.exists():
        return p.read_text(encoding="utf-8").replace("<svg ", f'<svg fill="{fill}" style="width:58%;height:58%" ', 1)
    return f'<img src="{(LOGOS / f"{name}.png").as_uri()}" style="width:70%;height:70%;object-fit:contain">'


def tile(name, x, y, s, r):
    bg, fg = TILES.get(name, ("#fff", "#000"))
    return (f'<div class="ic" style="left:{x}px;top:{y}px;width:{s}px;height:{s}px;background:{bg};'
            f'transform:rotate({r}deg)">{logo(name, fg)}</div>')


def mark(t):
    for k, c in (("o", ORANGE), ("y", HL), ("g", MONEY)):
        t = re.sub(rf"\[{k}\](.*?)\[/{k}\]", rf'<span style="color:{c}">\1</span>', t)
    return t


def frame(job, src, t, crop, out):
    vf = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}" if crop else "null"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(job / src), "-frames:v", "1", "-vf", vf, str(out)], check=True)


def cutout(job, face, cache):
    key = hashlib.md5(json.dumps([face["src"], face["t"], face.get("crop")]).encode()).hexdigest()[:10]
    out = cache / f"face-{key}.png"
    if not out.exists():
        from rembg import remove, new_session
        src = cache / f"face-{key}-src.png"
        frame(job, face["src"], face["t"], face.get("crop"), src)
        cut = remove(Image.open(src), session=new_session("birefnet-portrait"))
        cut.crop(cut.getbbox()).save(out)
    return out


def face_box(path):
    """(cx, cy, h) of the face in the cut-out, as fractions of its size (YuNet, as pip.py), so the layout places the
    face itself, not the cut-out's box (a chair or a shoulder shifts the box)."""
    import cv2
    import numpy as np
    im = Image.open(path).convert("RGB")
    sc = 960 / max(im.size)
    small = np.array(im.resize((int(im.width * sc), int(im.height * sc))))[:, :, ::-1].copy()
    det = cv2.FaceDetectorYN.create(str(REPO / "assets/models/face_detection_yunet_2023mar.onnx"), "", (small.shape[1], small.shape[0]), 0.6)
    _, f = det.detect(small)
    if f is None:
        return 0.5, 0.28, 0.3
    x, y, w, h = max(f, key=lambda r: r[2] * r[3])[:4]
    return (x + w / 2) / small.shape[1], (y + h / 2) / small.shape[0], h / small.shape[0]


def page(job, s, cache):
    w, h = s.get("size", [1280, 720])
    tall = h > w
    lay = s.get("layout", "center")
    face = cutout(job, s["face"], cache)
    fw, fh = Image.open(face).size
    fsc = s["face"].get("scale", 1.0)
    fh_px = (1360 if tall else 900) * fsc                       # cut-out height on the canvas
    fw_px = fw * fh_px / fh
    cx = {"center": w / 2, "left": w * 0.27, "right": w * 0.73}[lay] + s["face"].get("dx", 0)
    fcx, fcy, _ = face_box(face)
    fx, fy = cx - fw_px * fcx, (640 if tall else 150) + s["face"].get("dy", 0)
    head_y = fy + fh_px * fcy - fh_px * 0.06                     # a little above the face centre: the head
    shots = ""
    for i, sh in enumerate(s.get("shots", [])[:5]):
        p = cache / f"shot-{s['id']}-{i}.jpg"
        frame(job, sh["src"], sh["t"], None, p)
        if tall:
            pos = [(-60, 180, 700, -6), (480, 260, 700, 5), (-80, 900, 640, 4), (520, 980, 640, -5)][i % 4]
        else:
            pos = {"center": [(-40, 40, 520, -7), (820, 30, 520, 6), (-60, 380, 480, 5), (860, 370, 480, -5), (380, -60, 520, 0)],
                   "left": [(640, 20, 560, 6), (760, 330, 520, -5), (560, 470, 460, 4), (900, -40, 420, -3), (980, 250, 360, 7)],
                   "right": [(80, 20, 560, -6), (0, 330, 520, 5), (260, 470, 460, -4), (-40, -40, 420, 3), (-60, 250, 360, -7)]}[lay][i]
        shots += (f'<div class="win" style="left:{pos[0]}px;top:{pos[1]}px;width:{pos[2]}px;transform:rotate({pos[3]}deg)">'
                  f'<img src="{p.as_uri()}"></div>')
    hero, hs = s.get("hero", {}), (1000 if tall else 800)
    hx, hy = cx - hs / 2, head_y - hs / 2
    if "logo" in hero and not (LOGOS / f"{hero['logo']}.svg").exists():   # a .png logo: a big glowing tile instead
        ts = hs * 0.55
        hero_html = (f'<div class="ic" style="left:{cx - ts / 2}px;top:{head_y - ts / 2 - hs * 0.12}px;width:{ts}px;height:{ts}px;'
                     f'background:#fff;box-shadow:0 0 90px 30px {hero.get("color", VIOLET)}aa">{logo(hero["logo"], "#000")}</div>')
    elif "logo" in hero:
        svg = (LOGOS / f"{hero['logo']}.svg").read_text(encoding="utf-8")
        c = hero.get("color", "#E07A52")
        hero_html = (f'<div class="abs" style="left:{hx}px;top:{hy}px;width:{hs}px;height:{hs}px">'
                     + svg.replace("<svg ", f'<svg fill="{c}" style="width:100%;height:100%;filter:drop-shadow(0 0 8px {c}) '
                                             f'drop-shadow(0 0 22px {c}99)" ', 1) + "</div>")
    elif "img" in hero:
        hero_html = f'<img class="abs" src="{(REPO / hero["img"]).as_uri()}" style="left:{hx}px;top:{hy}px;width:{hs}px">'
    elif "text" in hero:
        hero_html = (f'<div class="abs" style="left:0;right:0;top:{head_y - hs * 0.95}px;text-align:center;font-size:{hs * 0.5}px;line-height:1;'
                     f'color:{hero.get("color", MONEY)};text-shadow:0 0 40px {hero.get("color", MONEY)}">{hero["text"]}</div>')
    else:
        hero_html = ""
    slots = TALL if tall else SLOTS[lay]
    icons = "".join(tile(n, *slots[i]) for i, n in enumerate(s.get("icons", [])[:len(slots)]))
    fs = (112 if len(s["line"]) < 40 else 96) if tall else (88 if len(s["line"]) < 40 else 72)
    top = (1460 if tall else h - 26 - fs * 1.45) if s.get("line_at", "bottom") == "bottom" else (200 if tall else 22)
    pill = (f'<div class="abs" style="left:60px;top:{70 if tall else 40}px;padding:6px 28px 14px;background:{VIOLET};'
            f'border-radius:40px;color:#fff;direction:rtl;font-size:{52 if tall else 40}px">{s["pill"]}</div>') if s.get("pill") else ""
    return f"""<html><head><meta charset=utf-8><style>@font-face{{font-family:P;src:url('{FONT}')}}
*{{margin:0;box-sizing:border-box}} body{{width:{w}px;height:{h}px;overflow:hidden;font-family:P;position:relative;background:#05080A}}
.abs{{position:absolute}} .ic{{position:absolute;border-radius:24%;display:grid;place-items:center;box-shadow:0 12px 30px rgba(0,0,0,.6),0 0 0 3px rgba(255,255,255,.12)}}
.win{{position:absolute;border-radius:16px;overflow:hidden;border:3px solid rgba(96,165,250,.55);box-shadow:0 20px 50px rgba(0,0,0,.7);opacity:.85;filter:blur(.5px) saturate(.9)}}
.win img{{width:100%;display:block}}</style></head><body>
<div class="abs" style="inset:0;background-image:linear-gradient(#151B25 2px,transparent 2px),linear-gradient(90deg,#151B25 2px,transparent 2px);background-size:{80 if tall else 72}px {80 if tall else 72}px"></div>
{shots}<div class="abs" style="inset:0;background:radial-gradient(60% 70% at 50% 55%,rgba(5,8,10,0),rgba(5,8,10,.55))"></div>
{hero_html}
<img class="abs" src="{face.as_uri()}" style="left:{fx}px;top:{fy}px;height:{fh_px}px;filter:saturate(.85) brightness(1.15) contrast(1.08) hue-rotate(-8deg)">
{icons}{pill}
<div class="abs" style="left:50%;transform:translateX(-50%);top:{top}px;{'width:980px;' if tall else 'white-space:nowrap;'}text-align:center;padding:4px 34px 16px;background:{INK};border:5px solid {VIOLET};border-radius:26px;font-size:{fs}px;line-height:1.15;color:#fff;direction:rtl;box-shadow:0 0 40px rgba(59,130,246,.7)">{mark(s["line"])}</div>
</body></html>"""


def main():
    job = Path(sys.argv[1]).resolve()
    vis = job / "visuals"
    cache = vis / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    specs = json.loads((vis / "face.json").read_text(encoding="utf-8-sig"))["thumbs"]
    outs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge", headless=True)
        for s in specs:
            w, h = s.get("size", [1280, 720])
            p = b.new_page(viewport={"width": w, "height": h})
            src = cache / f"face-{s['id']}.html"
            src.write_text(page(job, s, cache), encoding="utf-8")
            p.goto(src.as_uri())
            p.wait_for_timeout(800)
            out = vis / f"face-{s['id']}.png"
            p.screenshot(path=str(out))
            p.close()
            outs.append(out)
            print(f"{out.name}  {w}x{h}")
        b.close()
    ims = [Image.open(o).convert("RGB") for o in outs]
    tw = 640
    th = max(int(im.height * tw / im.width) for im in ims)
    sheet = Image.new("RGB", (tw * len(ims), th), INK)
    for i, im in enumerate(ims):
        sheet.paste(im.resize((tw, int(im.height * tw / im.width))), (i * tw, 0))
    sheet.save(vis / "face-sheet.png")


if __name__ == "__main__":
    main()
