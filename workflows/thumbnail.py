"""Thumbnails and covers in the house look, rendered locally (Playwright driving Edge, the house font).

The Canva lane (lanes/canva/) needs master designs that don't exist yet; until they do, this is the ⛔ fallback
for station 2. The look lives in presets/brand/default/thumbnail.md. Colours: white, violet, green only.

Reads projects/<job>/visuals/thumbs.json:
  {"thumbs": [{
     "id": "A", "size": [1280, 720],
     "frame": {"src": "raw/Raw.mp4", "t": 83.3, "crop": [x, y, w, h], "lut": true},   # background, cropped then scaled to size
     "shade": "left" | "top" | "bottom",   # ink gradient behind the text side (bottom: a face high in a 9:16 frame)
     "spot": [0.72, 0.30],             # face position (0-1): the vignette centres on it
     "blocks": [{"text": "[g]10,000 جنيه[/g]", "size": 96, "x": 70, "y": 200}],   # x from left, "right": px, or "center": true; y = top
     "pill": {"text": "سلسلة جديدة", "x": 70, "y": 56},
     "card": {"frame": {"t": 4.4, "crop": [...]}, "x": 60, "y": 330, "w": 420, "tilt": -5},
     "blur": 14,                      # optional: blur and dim the frame so a character carries the cover
     "character": {"pose": "shocked", "x": 40, "y": 620, "h": 1300, "flip": false}   # assets/character/<pose>.png
  }]}
The character is the creator's 3D caricature (projects/_brand/character, poses listed in assets/character/README.md),
drawn over the frame and under the text, with a violet glow behind it.
Markup: [y]..[/y] highlight violet, [g]..[/g] money green. No outline on text: a soft ink shadow carries it.
Writes visuals/thumb-<id>.png and visuals/thumbs-sheet.png (every option, plus each at phone size).

Usage: python workflows/thumbnail.py <job> [id ...]
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FONT = (REPO / "assets/fonts/HouseFont.otf").as_uri()
LUT = REPO / "assets/luts/House-Moody.cube"
CHAR_DIR = REPO / "assets/character"
INK, VIOLET, HL, MONEY = "#0B0F19", "#3B82F6", "#60A5FA", "#22C55E"   # default-overlay-style.md

CSS = """
@font-face{font-family:House;src:url('%FONT%');unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+0030-0039;}
@font-face{font-family:House;src:local('Segoe UI Bold'),local('SegoeUI-Bold');unicode-range:U+0000-002F,U+003A-05FF,U+2000-206F,U+20A0-20CF;}
html,body{margin:0;width:%W%px;height:%H%px;overflow:hidden;background:%INK%}
body{font-family:House;color:#fff;direction:rtl;position:relative}
.bg,.layer{position:absolute;inset:0;width:100%;height:100%}
.bg{object-fit:cover}
.shade-left{background:linear-gradient(to right,rgba(11,15,25,.94) 0%,rgba(11,15,25,.78) 34%,rgba(11,15,25,0) 64%)}
.shade-top{background:linear-gradient(to bottom,rgba(11,15,25,.9) 0%,rgba(11,15,25,.6) 30%,rgba(11,15,25,0) 50%)}
.shade-bottom{background:linear-gradient(to top,rgba(11,15,25,.9) 0%,rgba(11,15,25,.65) 35%,rgba(11,15,25,0) 55%)}
.vig{background:radial-gradient(ellipse at %SX%% %SY%%,rgba(11,15,25,0) 28%,rgba(11,15,25,.6) 100%)}
.glow{background:radial-gradient(circle at 0% 100%,rgba(59,130,246,.5),rgba(59,130,246,0) 55%);mix-blend-mode:screen}
.blk{position:absolute;width:max-content;line-height:1.05;white-space:nowrap;
  text-shadow:0 2px 6px rgba(11,15,25,.85),0 6px 26px rgba(11,15,25,.9)}
.y{color:%HL%} .g{color:%MONEY%}
.pill{position:absolute;background:%VIOLET%;color:#fff;border-radius:999px;padding:8px 26px 12px;font-size:40px;
  box-shadow:0 0 30px rgba(59,130,246,.55)}
.card{position:absolute;border:5px solid %VIOLET%;border-radius:20px;box-shadow:0 0 40px rgba(59,130,246,.5),0 20px 40px rgba(0,0,0,.55)}
.char{position:absolute;filter:drop-shadow(0 0 46px rgba(59,130,246,.65)) drop-shadow(0 24px 40px rgba(11,15,25,.7))}
.pin{position:absolute;top:-22px;right:-22px;width:50px;height:50px;border-radius:50%;background:%VIOLET%;color:#fff;
  font:44px/48px 'Segoe UI';text-align:center;box-shadow:0 4px 12px rgba(0,0,0,.4)}
"""


def markup(s):
    return re.sub(r"\[(y|g)\](.*?)\[/\1\]", r'<span class="\1">\2</span>', html.escape(s))


def grab(job, fr, out, size=None):
    x, y, w, h = fr["crop"]
    vf = [f"crop={w}:{h}:{x}:{y}"]
    if fr.get("lut", True) and LUT.exists():
        vf.append("lut3d=file='" + str(LUT).replace("\\", "/").replace(":", "\\:") + "'")
    if size:
        vf.append(f"scale={size[0]}:{size[1]}:flags=lanczos")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(fr["t"]), "-i", str(job / fr["src"]),
                    "-frames:v", "1", "-vf", ",".join(vf), str(out)], check=True)
    return out


def pos(b):
    if b.get("center"):
        return "left:50%;transform:translateX(-50%)"
    return f'right:{b["right"]}px' if "right" in b else f'left:{b.get("x", 70)}px'


def page(t, bg, card_img):
    w, h = t["size"]
    sx, sy = t.get("spot", [0.7, 0.35])
    css = (CSS.replace("%FONT%", FONT).replace("%W%", str(w)).replace("%H%", str(h)).replace("%INK%", INK)
              .replace("%VIOLET%", VIOLET).replace("%HL%", HL).replace("%MONEY%", MONEY)
              .replace("%SX%", str(round(sx * 100))).replace("%SY%", str(round(sy * 100))))
    blur = t.get("blur")
    bg_style = f' style="filter:blur({blur}px) brightness(.62) saturate(1.2);transform:scale(1.06)"' if blur else ""
    parts = [f'<img class="bg" src="{bg.as_uri()}"{bg_style}>', f'<div class="layer shade-{t.get("shade", "left")}"></div>',
             '<div class="layer vig"></div>', '<div class="layer glow"></div>']
    if t.get("character"):
        ch = t["character"]
        pose = CHAR_DIR / f'{ch["pose"]}.png'
        if not pose.exists():   # a missing pose renders as a broken-image icon, silently (kit clean-room test, 2026-10-18)
            have = ", ".join(sorted(p.stem for p in CHAR_DIR.glob("*.png"))) or "none yet (assets/character/README.md)"
            sys.exit(f'thumb {t.get("id", "?")}: no character pose "{ch["pose"]}" in {CHAR_DIR}. Poses: {have}. '
                     'Pick one of them, or drop the "character" key for a frame-only cover.')
        img = pose.as_uri()
        flip = "transform:scaleX(-1);" if ch.get("flip") else ""
        parts.append(f'<img class="char" src="{img}" style="left:{ch.get("x", 0)}px;top:{ch.get("y", 0)}px;'
                     f'height:{ch.get("h", 1200)}px;{flip}">')
    if card_img:
        c = t["card"]
        parts.append(f'<div class="card" style="left:{c["x"]}px;top:{c["y"]}px;width:{c["w"]}px;transform:rotate({c.get("tilt", -5)}deg)">'
                     f'<img src="{card_img.as_uri()}" style="display:block;width:100%;border-radius:15px"><span class="pin">+</span></div>')
    for b in t.get("blocks", []):
        side = pos(b)
        parts.append(f'<div class="blk" style="{side};top:{b["y"]}px;font-size:{b["size"]}px">{markup(b["text"])}</div>')
    if t.get("pill"):
        p = t["pill"]
        side = pos(p)
        parts.append(f'<div class="pill" style="{side};top:{p["y"]}px;font-size:{p.get("size", 40)}px">{markup(p["text"])}</div>')
    return (f'<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head>'
            f'<body>{"".join(parts)}</body></html>')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    from playwright.sync_api import sync_playwright
    job = REPO / "projects" / sys.argv[1]
    only = set(sys.argv[2:])
    vis = job / "visuals"
    cache = vis / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    spec = json.loads((vis / "thumbs.json").read_text(encoding="utf-8-sig"))["thumbs"]
    outs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        for t in spec:
            if only and t["id"] not in only:
                continue
            w, h = t["size"]
            fr = {"src": "raw/Raw.mp4", **t["frame"]}
            bg = grab(job, fr, cache / f"bg-{t['id']}.png", (w, h))
            card = None
            if t.get("card"):
                card = grab(job, {"src": fr["src"], "lut": fr.get("lut", True), **t["card"]["frame"]}, cache / f"card-{t['id']}.png")
            html_path = cache / f"thumb-{t['id']}.html"
            html_path.write_text(page(t, bg, card), encoding="utf-8")
            pg = browser.new_page(viewport={"width": w, "height": h})
            pg.goto(html_path.as_uri())
            pg.evaluate("document.fonts.ready.then(() => true)")
            out = vis / f"thumb-{t['id']}.png"
            pg.screenshot(path=str(out))
            pg.close()
            outs.append(out)
            print(f"thumb-{t['id']}.png  {w}x{h}")
        browser.close()
    if not outs:
        return
    for name, height in (("thumbs-sheet.png", 360), ("thumbs-phone.png", 90)):  # options side by side; phone size = how it's judged
        args = [a for o in outs for a in ("-i", str(o))]
        n = len(outs)
        f = ";".join(f"[{i}]scale=-2:{height}[s{i}]" for i in range(n)) + ";" + \
            "".join(f"[s{i}]" for i in range(n)) + (f"hstack=inputs={n}" if n > 1 else "null")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args, "-filter_complex", f,
                        "-frames:v", "1", str(vis / name)], check=True)


if __name__ == "__main__":
    main()
