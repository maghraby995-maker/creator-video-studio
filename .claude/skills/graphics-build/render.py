"""Render every graphic in graphics-plan.json to hf-graphics/<id>.mov (ProRes 4444, alpha).

Engine: HTML sprites drawn by headless Edge (real Arabic shaping) + ffmpeg for the
background-video fill and the animation. Looks come from the preset
(default-overlay-style.md, animations.md); the constants below mirror it.

Moves: blue-card (label/text/sub), number (value/prefix/suffix/sub, count-up),
list (title/items revealed on the word), title (full-frame section break).
Kinetic moves (kinetic-title, side-note, checklist, sticker, chapter) are handed to kinetic.py,
which animates every element frame by frame.
Markup in any text: [y]..[/y] highlight (violet), [g]..[/g] money green.

Usage: python .claude/skills/graphics-build/render.py <job> [id ...]
"""
import html
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import kinetic

REPO = Path(__file__).resolve().parents[3]
EDGE = next((p for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                         r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists()), None)
FONT = (REPO / "assets/fonts/HouseFont.otf").as_uri()
BG = REPO / "assets/backgrounds/prism-leak.mp4"
FPS, IN_S, OUT_S, SLIDE_PX = 30, 0.35, 0.25, 40      # animations.md
COUNT_S, COUNT_STEPS = 0.6, 8
INK_WASH_CARD, INK_WASH_TITLE = 0.15, 0.30            # default-overlay-style.md
BG_EQ = "eq=brightness=0.04:saturation=1.35"          # lift the dark prism clip so the flare reads


def card_bbox(mask_png):
    """Card rectangle from the mask's alpha: the background clip is fitted into it."""
    from PIL import Image
    x0, y0, x1, y1 = Image.open(mask_png).getchannel("A").getbbox()
    return x0, y0, (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2

CSS = f"""
@font-face{{font-family:House;src:url('{FONT}');unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+0030-0039;}}
@font-face{{font-family:House;src:local('Segoe UI Bold'),local('SegoeUI-Bold');unicode-range:U+0000-002F,U+003A-05FF,U+2000-206F,U+20A0-20CF;}}
html,body{{margin:0;width:1920px;height:1080px;background:transparent;overflow:hidden}}
body{{font-family:House;color:#fff;direction:rtl}}
.wrap{{position:absolute;left:96px;top:380px;transform:translateY(-50%);max-width:860px}}
.card{{padding:32px 40px;border-radius:24px;border:2px solid rgba(59,130,246,.6);box-shadow:0 0 40px rgba(59,130,246,.35);line-height:1.35}}
.label{{font-size:36px;color:#60A5FA;margin-bottom:6px}}
.text{{font-size:64px}}
.sub{{font-size:40px;color:#BFDBFE;margin-top:8px}}
.num{{font-size:120px;line-height:1.1;display:inline-grid;direction:ltr}}
.num>span{{grid-area:1/1;text-align:right}}
.numrow{{display:flex;align-items:baseline;gap:20px}}
.unit{{font-size:72px}}
.ghost{{visibility:hidden}}
.ltitle{{font-size:40px;color:#BFDBFE;margin-bottom:10px}}
.item{{font-size:52px;display:flex;gap:18px;align-items:center}}
.item::before{{content:'';width:14px;height:14px;border-radius:50%;background:#3B82F6;box-shadow:0 0 12px #3B82F6;flex:none}}
.hide{{visibility:hidden}}
.y{{color:#60A5FA}} .g{{color:#22C55E}}
.full{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;font-size:120px;text-shadow:0 0 50px rgba(59,130,246,.6)}}
body.mask .card{{background:#fff;border-color:transparent;box-shadow:none;color:transparent}}
body.mask .card *{{color:transparent!important;text-shadow:none}}
body.mask .item::before{{background:transparent;box-shadow:none}}
"""


def markup(s):
    s = html.escape(s)
    return re.sub(r"\[(y|g)\](.*?)\[/\1\]", r'<span class="\1">\2</span>', s)


def fmt_num(v, g):
    return f"{g.get('prefix', '')}{int(round(v)):,}{g.get('suffix', '')}"


def card_html(g, stage=None, value=None):
    m = g["move"]
    if m == "title":
        return f'<div class="full"><div>{markup(g["text"])}</div></div>'
    parts = []
    if g.get("label"):
        parts.append(f'<div class="label">{markup(g["label"])}</div>')
    if m == "number":
        final = fmt_num(g["value"], g)
        cur = fmt_num(g["value"] if value is None else value, g)
        cls = "g" if g.get("money") else "y"
        unit = f'<span class="unit {cls}">{markup(g["unit"])}</span>' if g.get("unit") else ""
        parts.append(f'<div class="numrow"><div class="num {cls}"><span class="ghost">{html.escape(final)}</span>'
                     f'<span>{html.escape(cur)}</span></div>{unit}</div>')
    elif m == "list":
        parts.append(f'<div class="ltitle">{markup(g["title"])}</div>')
        for i, it in enumerate(g["items_text"]):
            hide = "" if stage is None or i < stage else " hide"
            parts.append(f'<div class="item{hide}">{markup(it)}</div>')
    else:
        parts.append(f'<div class="text">{markup(g["text"])}</div>')
    if g.get("sub"):
        parts.append(f'<div class="sub">{markup(g["sub"])}</div>')
    return f'<div class="wrap"><div class="card">{"".join(parts)}</div></div>'


def shoot(body, out, cache, mask=False):
    page = cache / (out.stem + ".html")
    page.write_text(f'<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head>'
                    f'<body class="{"mask" if mask else ""}">{body}</body></html>', encoding="utf-8")
    if out.exists():
        out.unlink()
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    f"--user-data-dir={cache.parent.parent / '.edge-profile'}", "--default-background-color=00000000",
                    "--virtual-time-budget=1500", "--window-size=1920,1080", f"--screenshot={out}", page.as_uri()],
                   capture_output=True, timeout=60)
    for _ in range(100):
        if out.exists() and out.stat().st_size > 0:
            return out
        time.sleep(0.1)
    sys.exit(f"Edge produced no screenshot for {out.name}")


def stages(g, dur, cache):
    """-> list of (png, seconds) for the content layer."""
    gid, m = g["id"], g["move"]
    if m == "number":
        out, step = [], COUNT_S / COUNT_STEPS
        for k in range(1, COUNT_STEPS + 1):
            v = g["value"] * (1 - (1 - k / COUNT_STEPS) ** 3)
            png = shoot(card_html(g, value=v), cache / f"{gid}_n{k:02d}.png", cache)
            out.append((png, step if k < COUNT_STEPS else dur - COUNT_S))
        return out
    if m == "list":
        times = [t - g["start"] for t in g["items"]] + [dur]
        out = [(shoot(card_html(g, stage=0), cache / f"{gid}_s0.png", cache), max(times[0], 1 / FPS))]
        for k in range(1, len(g["items"]) + 1):
            out.append((shoot(card_html(g, stage=k), cache / f"{gid}_s{k}.png", cache), times[k] - times[k - 1]))
        return [(p, d) for p, d in out if d > 0.5 / FPS]
    return [(shoot(card_html(g), cache / f"{gid}.png", cache), dur)]


def render(g, job):
    gid, dur = g["id"], round(g["end"] - g["start"], 3)
    out_dir = job / "hf-graphics"
    cache = out_dir / gid / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    content = stages(g, dur, cache)
    full = g["move"] == "title"

    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-stream_loop", "-1", "-i", str(BG)]
    if not full:
        mask = shoot(card_html(g), cache / f"{gid}_mask.png", cache, mask=True)
        args += ["-loop", "1", "-framerate", str(FPS), "-t", str(dur), "-i", str(mask)]
    first = 1 if full else 2
    for png, d in content:
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.4f}", "-i", str(png)]

    wash = INK_WASH_TITLE if full else INK_WASH_CARD
    if full:
        fit = "scale=1920:1080"
    else:
        x, y, w, h = card_bbox(mask)
        fit = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
               f"pad=1920:1080:{x}:{y}:color=black")
    f = [f"[0:v]trim=duration={dur},setpts=PTS-STARTPTS,fps={FPS},{BG_EQ},{fit},format=rgba,"
         f"drawbox=x=0:y=0:w=iw:h=ih:color=0x0B0A10@{wash}:t=fill[bg]"]
    if full:
        f.append("[bg]null[card]")
    else:
        f.append("[1:v]format=rgba,alphaextract[m]")
        f.append("[bg][m]alphamerge[card]")
    ins = "".join(f"[{first + i}:v]" for i in range(len(content)))
    f.append(f"{ins}concat=n={len(content)}:v=1:a=0,format=rgba,setpts=PTS-STARTPTS[txt]")
    motion = "" if full else (f"pad=1920:{1080 + SLIDE_PX}:0:{SLIDE_PX}:color=black@0,"
                              f"crop=1920:1080:0:'{SLIDE_PX}*(1-pow(1-min(t/{IN_S},1),3))',")
    f.append(f"[card][txt]overlay=format=rgb:shortest=1,format=rgba,{motion}"
             f"fade=t=in:st=0:d={IN_S}:alpha=1,fade=t=out:st={dur - OUT_S:.3f}:d={OUT_S}:alpha=1,"
             f"format=yuva444p10le[out]")
    mov = out_dir / f"{gid}.mov"
    subprocess.run(args + ["-filter_complex", ";".join(f), "-map", "[out]", "-t", str(dur),
                           "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", str(mov)], check=True)
    return mov


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if not EDGE:
        sys.exit("Microsoft Edge not found (needed for Arabic text rendering)")
    job = REPO / "projects" / sys.argv[1]
    only = set(sys.argv[2:])
    plan = json.loads((job / "graphics-plan.json").read_text(encoding="utf-8-sig"))
    for g in plan["graphics"]:
        if only and g["id"] not in only:
            continue
        t0 = time.time()
        mov = kinetic.render(g, job) if g["move"] in kinetic.MOVES else render(g, job)
        print(f"{g['id']:4} {g['move']:9} {g['end'] - g['start']:5.1f}s -> {mov.name} ({time.time() - t0:.0f}s)")
    shutil.rmtree(job / "hf-graphics" / ".edge-profile", ignore_errors=True)


if __name__ == "__main__":
    main()
