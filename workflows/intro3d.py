"""The series open in 3D -> projects/<job>/intro/intro3d.mp4 (picture only, ~3.5 s, 1080x1920).

CSS 3D in Edge (Playwright), so Arabic shapes in the house font with no 3D package or download:
a thick green coin (stacked layers) flies in spinning from deep space with small coins orbiting it, the series
title builds in extruded 3D type while the goal counts up, a 3D day card flips from yesterday to today over a
progress bar of the days, then the whole world whips out to the left, motion-blurred, into the talk.
Behind it, never black (the creator, short-07): a deep violet gradient, a glowing 3D grid floor running toward the
camera, slow light rays behind the coin and glowing particles at different depths. It stays put while the
world whips out, so the cut into the talk lands on colour. Colours: violet, green, white only.

Spec projects/<job>/intro/intro3d.json:
  {"day": 6, "of": 60, "goal": 10000, "title": "تحدي", "unit": "جنيه", "days_word": "يوم"}
Then add sound with workflows/intro.py (source "intro/intro3d.mp4", one piece at 1x, SFX cues on the beats
printed below); preview.py prepends intro/intro.mp4.
Usage: python workflows/intro3d.py projects/<job>
"""
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
FONT = (REPO / "assets/fonts/HouseFont.otf").as_uri()
W, H, FPS, DUR = 1080, 1920, 30, 3.5
SAMPLES, SHUTTER = 4, 0.5          # sub-frames per frame across half a frame: motion blur on every move
# beats (seconds) for the sound design, printed for intro.json
BEATS = {"coin_in": 0.0, "coin_land": 0.62, "title": 0.75, "count_end": 1.45, "flip": 1.75, "bar": 2.15,
         "push": 2.9, "whip_out": 3.15}

SEEK_JS = ("t => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; }"
           " window.tick(t); }")

CSS = """
@font-face{font-family:House;src:url('%FONT%');unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+0030-0039;}
@font-face{font-family:House;src:local('Segoe UI Bold');unicode-range:U+0000-002F,U+003A-05FF,U+2000-206F;}
html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:#0A1A2E}
.bgbase{position:absolute;inset:0;background:radial-gradient(ellipse 90% 60% at 50% 34%,#2E68B7 0%,#16457D 34%,#0D2947 62%,#0A1A2E 100%)}
.rays{position:absolute;left:50%;top:470px;width:2600px;height:2600px;margin:-1300px;border-radius:50%;opacity:.32;
 background:repeating-conic-gradient(from 0deg,rgba(191,219,254,.55) 0deg 5deg,rgba(191,219,254,0) 5deg 18deg);
 -webkit-mask-image:radial-gradient(circle,#000 0%,rgba(0,0,0,.6) 22%,transparent 55%);animation:rays 3.5s linear both}
@keyframes rays{from{transform:rotate(0)}to{transform:rotate(38deg)}}
.floorstage{position:absolute;inset:0;perspective:700px;perspective-origin:50% 40%;overflow:hidden}
.floor{position:absolute;left:50%;top:1180px;width:3600px;height:3000px;margin-left:-1800px;transform-origin:50% 0;
 transform:rotateX(76deg);background-size:120px 120px;animation:floor 3.5s linear both;
 background-image:linear-gradient(rgba(96,165,250,.75) 3px,transparent 3px),linear-gradient(90deg,rgba(96,165,250,.75) 3px,transparent 3px);
 -webkit-mask-image:linear-gradient(to bottom,transparent 0%,#000 12%,#000 100%)}
@keyframes floor{from{background-position:0 0}to{background-position:0 840px}}
.ceil{top:auto;bottom:1240px;transform-origin:50% 100%;transform:rotateX(-76deg);opacity:.35;
 -webkit-mask-image:linear-gradient(to top,transparent 0%,#000 14%,#000 100%)}
.horizon{position:absolute;left:0;right:0;top:1120px;height:160px;
 background:radial-gradient(ellipse 60% 50% at 50% 50%,rgba(191,219,254,.55),rgba(59,130,246,0) 70%)}
.pt{position:absolute;border-radius:50%;animation:drift 3.5s linear both}
@keyframes drift{from{transform:translate3d(0,0,0)}to{transform:translate3d(var(--dx),var(--dy),0)}}
body{font-family:House;color:#fff;direction:ltr;position:relative}
.bgwrap{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden}
.stage{position:absolute;inset:0;perspective:1500px;perspective-origin:50% 46%}
.world{position:absolute;inset:0;transform-style:preserve-3d;animation:cam 3.5s linear both}
@keyframes cam{0%{transform:translateZ(-180px) rotateX(8deg) rotateY(-14deg)}
 75%{transform:translateZ(0) rotateX(3deg) rotateY(6deg)}
 83%{transform:translateZ(140px) rotateX(0) rotateY(10deg) translateX(0)}
 90%{transform:translateZ(260px) rotateX(0) rotateY(14deg) translateX(0)}
 100%{transform:translateZ(300px) rotateX(0) rotateY(24deg) translateX(-1500px)}}
.abs{position:absolute;left:50%;transform-style:preserve-3d}
/* the coin: 18 layers make the rim */
.coinpos{top:470px;animation:coinIn .62s cubic-bezier(.12,.7,.2,1) both}
@keyframes coinIn{0%{transform:translate3d(-50%,-50%,-3200px) rotateX(30deg)}100%{transform:translate3d(-50%,-50%,0) rotateX(0)}}
.coin{position:relative;width:300px;height:300px;transform-style:preserve-3d;animation:spin 3.5s cubic-bezier(.05,.6,.3,1) both}
@keyframes spin{0%{transform:rotateY(-900deg) rotateZ(-12deg)}40%{transform:rotateY(-20deg) rotateZ(4deg)}
 60%{transform:rotateY(18deg) rotateZ(0)}100%{transform:rotateY(-12deg) rotateZ(-3deg)}}
.lay{position:absolute;inset:0;border-radius:50%;background:#188B41}
.face{position:absolute;inset:0;border-radius:50%;display:flex;align-items:center;justify-content:center;
 background:radial-gradient(circle at 35% 30%,#58F692 0%,#22C55E 38%,#178940 100%);
 box-shadow:inset 0 0 0 16px #1B9A4B,inset 0 0 0 22px #127335,0 0 60px rgba(34,197,94,.45)}
.face span{font-size:96px;color:#0B0F19;opacity:.82;margin-top:-8px}
.back{transform:translateZ(-36px) rotateY(180deg)}
.mini{position:absolute;left:50%;top:470px;width:0;height:0;transform-style:preserve-3d;animation:orbit 3.5s linear both}
@keyframes orbit{0%{transform:rotateX(70deg) rotateZ(0)}100%{transform:rotateX(70deg) rotateZ(300deg)}}
.mc{position:absolute;width:70px;height:70px;margin:-35px;border-radius:50%;
 background:radial-gradient(circle at 35% 30%,#58F692,#22C55E 45%,#178940);box-shadow:0 0 24px rgba(34,197,94,.6);
 animation:mcIn .9s ease-out both}
@keyframes mcIn{0%{opacity:0}100%{opacity:1}}
/* the title: every word extruded by 14 copies stepping back in z */
.title{top:930px;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:6px;transform-style:preserve-3d}
.line{display:flex;gap:30px;direction:rtl;align-items:baseline;white-space:nowrap;transform-style:preserve-3d}
.word{position:relative;transform-style:preserve-3d;animation:wIn .45s cubic-bezier(.2,1.5,.4,1) both}
@keyframes wIn{0%{transform:rotateX(-95deg) translateZ(-200px);opacity:0}100%{transform:rotateX(0) translateZ(0);opacity:1}}
.word .ex{position:absolute;inset:0;color:#1B3B6F}
.word .top{position:relative;text-shadow:0 0 30px rgba(59,130,246,.6)}
.big{font-size:128px;line-height:1}
.g .top{color:#22C55E;text-shadow:0 0 34px rgba(34,197,94,.55)}
.g .ex{color:#0E4F25}
.cnt{direction:ltr;unicode-bidi:isolate}
/* the day card flips on its X axis: yesterday on the front, today on the back */
.daypos{top:1330px;transform:translate(-50%,-50%);animation:dIn .5s cubic-bezier(.2,1.4,.4,1) both;animation-delay:1.25s}
@keyframes dIn{0%{transform:translate(-50%,-50%) translateZ(-600px) rotateY(60deg);opacity:0}
 100%{transform:translate(-50%,-50%) translateZ(0) rotateY(0);opacity:1}}
.card{position:relative;width:560px;height:250px;transform-style:preserve-3d;animation:flip .55s cubic-bezier(.3,1.35,.5,1) both;animation-delay:1.75s}
@keyframes flip{0%{transform:rotateX(0)}100%{transform:rotateX(-180deg)}}
.side{position:absolute;inset:0;border-radius:44px;backface-visibility:hidden;display:flex;direction:rtl;align-items:center;justify-content:center;gap:26px;
 background:linear-gradient(160deg,rgba(59,130,246,.95),rgba(35,84,155,.95));
 box-shadow:inset 0 2px 0 rgba(255,255,255,.35),0 30px 60px rgba(11,15,25,.55),0 0 50px rgba(59,130,246,.55)}
.side .n{font-size:150px;line-height:1}
.side .l{font-size:84px;opacity:.9}
.side.b{transform:translateZ(-24px) rotateX(180deg)}
.thick{position:absolute;inset:0;border-radius:44px;background:#1B4882}
/* days progress: today's share of the series */
.barpos{top:1560px;transform:translate(-50%,-50%);width:760px;animation:bIn .4s ease-out both;animation-delay:2.05s}
@keyframes bIn{0%{opacity:0;transform:translate(-50%,-30%)}100%{opacity:1;transform:translate(-50%,-50%)}}
.track{height:34px;border-radius:17px;background:rgba(59,130,246,.22);border:3px solid #3B82F6;overflow:hidden;direction:rtl}
.fill{height:100%;width:0;border-radius:14px;background:#22C55E;box-shadow:0 0 24px rgba(34,197,94,.7);
 animation:fill .6s cubic-bezier(.2,.8,.3,1) both;animation-delay:2.15s}
@keyframes fill{to{width:%PCT%%}}
.of{margin-top:18px;text-align:center;font-size:52px;color:#BFDBFE;direction:rtl}
.glow{position:absolute;inset:0;background:radial-gradient(circle at 50% 30%,rgba(59,130,246,.30),rgba(59,130,246,0) 55%)}
.blob{position:absolute;border-radius:50%;filter:blur(110px);opacity:.45;mix-blend-mode:screen}
.b1{width:900px;height:900px;left:-300px;top:-200px;background:#3B82F6;animation:b1 3.5s ease-in-out both}
.b2{width:800px;height:800px;right:-320px;bottom:-160px;background:#2966BD;animation:b2 3.5s ease-in-out both}
@keyframes b1{0%{transform:translate(0,0)}100%{transform:translate(220px,260px)}}
@keyframes b2{0%{transform:translate(0,0)}100%{transform:translate(-200px,-300px)}}
.vig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 42%,rgba(11,15,25,0) 55%,rgba(11,15,25,.55) 100%)}
"""

TICK = """<script>window.tick = t => {
 for (const e of document.querySelectorAll('.cnt')) { const a = +e.dataset.t0, b = +e.dataset.t1;
   const u = Math.min(1, Math.max(0, (t - a) / (b - a))), k = 1 - Math.pow(1 - u, 3);
   e.textContent = Math.round(+e.dataset.to * k).toLocaleString('en-US'); } };</script>"""


def extruded(text, cls="", delay=0.0, counter=None):
    inner = (f'<span class="cnt" data-t0="{counter[0]}" data-t1="{counter[1]}" data-to="{counter[2]}">0</span>'
             if counter else text)
    layers = "".join(f'<span class="ex" style="transform:translateZ({-k * 3}px);opacity:{1 - k / 18:.2f}">{inner}</span>'
                     for k in range(14, 0, -1))
    return f'<span class="word big {cls}" style="animation-delay:{delay}s">{layers}<span class="top">{inner}</span></span>'


def particles(n=46, seed=7):
    """Glowing dots at three depths: far ones small, dim and slow; near ones big, bright and fast."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        depth = rng.choice([0, 1, 2], p=[.5, .35, .15])
        size, alpha, move = (5, .45, 40), (9, .7, 110), (16, .9, 240)
        sz, a, mv = (size, alpha, move)[depth]
        col = "34,229,91" if rng.random() < .22 else "196,181,253"
        x, y = rng.uniform(0, 1080), rng.uniform(0, 1700)
        out.append(f'<i class="pt" style="left:{x:.0f}px;top:{y:.0f}px;width:{sz}px;height:{sz}px;'
                   f'background:rgba({col},{a});box-shadow:0 0 {sz * 2}px rgba({col},{a});'
                   f'--dx:{rng.uniform(-.3, .3) * mv:.0f}px;--dy:{-mv:.0f}px"></i>')
    return "".join(out)


def page_html(spec):
    day, of, goal = spec["day"], spec["of"], spec["goal"]
    coin = "".join(f'<div class="lay" style="transform:translateZ({-2 * k}px)"></div>' for k in range(1, 18))
    coin += f'<div class="face"><span>{spec.get("unit", "جنيه")}</span></div><div class="face back"><span>{spec.get("unit", "جنيه")}</span></div>'
    minis = "".join(f'<div class="mc" style="transform:rotateZ({a}deg) translateX(250px) rotateX(-70deg);animation-delay:{0.25 + k * 0.12}s"></div>'
                    for k, a in enumerate((20, 140, 260)))
    title = (f'<div class="line">{extruded(spec.get("title", "تحدي"), delay=0.75)}</div>'
             f'<div class="line">{extruded("", "g", 0.87, counter=(0.8, 1.45, goal))}'
             f'{extruded(spec.get("unit", "جنيه"), "g", 0.99)}</div>')
    dw = spec.get("days_word", "يوم")
    edge = "".join(f'<div class="thick" style="transform:translateZ({-z}px)"></div>' for z in range(2, 24, 2))
    card = (f'{edge}<div class="side"><span class="l">{dw}</span><span class="n">{day - 1}</span></div>'
            f'<div class="side b"><span class="l">{dw}</span><span class="n">{day}</span></div>')
    css = CSS.replace("%FONT%", FONT).replace("%PCT%", f"{100 * day / of:.1f}")
    return (f'<!doctype html><html dir="ltr"><head><meta charset="utf-8"><style>{css}</style></head><body>'
            f'<div class="bgwrap"><div class="bgbase"></div><div class="rays"></div>'
            f'<div class="floorstage"><div class="floor"></div><div class="floor ceil"></div></div><div class="horizon"></div>'
            f'<div class="blob b1"></div><div class="blob b2"></div><div class="glow"></div>{particles()}<div class="vig"></div></div>'
            f'<div class="stage"><div class="world">'
            f'<div class="mini">{minis}</div><div class="abs coinpos"><div class="coin">{coin}</div></div>'
            f'<div class="abs title">{title}</div>'
            f'<div class="abs daypos"><div class="card">{card}</div></div>'
            f'<div class="abs barpos"><div class="track"><div class="fill"></div></div>'
            f'<div class="of">{day} من {of} {dw}</div></div>'
            f'</div></div>{TICK}</body></html>')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    from playwright.sync_api import sync_playwright
    job = Path(sys.argv[1]).resolve()
    spec = json.loads((job / "intro" / "intro3d.json").read_text(encoding="utf-8-sig"))
    cache = job / "intro" / "cache3d"
    shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True)
    (cache / "intro3d.html").write_text(page_html(spec), encoding="utf-8")
    n = round(DUR * FPS)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto((cache / "intro3d.html").as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        for i in range(n):
            acc = None
            for j in range(SAMPLES):  # average across the shutter
                page.evaluate(SEEK_JS, i / FPS + (j / (SAMPLES - 1) - 0.5) * SHUTTER / FPS)
                a = np.asarray(Image.open(io.BytesIO(page.screenshot())).convert("RGB"), np.float32)
                acc = a if acc is None else acc + a
            Image.fromarray((acc / SAMPLES + 0.5).clip(0, 255).astype(np.uint8), "RGB").save(cache / f"f_{i:05d}.png")
        browser.close()
    out = job / "intro" / "intro3d.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS),
                    "-i", str(cache / "f_%05d.png"), "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                    "-crf", "15", "-r", str(FPS), str(out)], check=True)
    print(f"intro3d: {out} ({n / FPS:.2f} s)")
    print("beats: " + ", ".join(f"{k} {v:.2f}" for k, v in BEATS.items()))


if __name__ == "__main__":
    main()
