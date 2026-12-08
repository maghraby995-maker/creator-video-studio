"""Carousel slides from a spec (1080x1350), in the house look, rendered with Playwright + Edge.

The rules live in presets/brand/default/social-design.md (grid, zones, pacing, page structures). This file is the HOW:
each slide is one structure filled with text, so the swipe never repeats a layout and every carousel looks like one system.
Ported from the approved v4 test (2026-10-29), which is the reference for every structure below.

Spec (JSON): {"badge": {"name": "...", "handle": "@..."}, "out": "projects/<job>/visuals/carousel", "slides": [...]}
  badge   optional; omit it for no badge. out: relative to the repo (default: next to the spec, <spec>-slides/).
  Text fields take [y]violet[/y], [g]green[/g], [m]marked[/m] and a newline (\\n) for a line break.
  icon    a slug from assets/3dicons/violet/ (one object per slide). character: a pose from assets/character-flat/full/.
Slide types (every one takes "eyebrow" and "head"; "dark": true swaps a light slide to the dark ground):
  cover         hook (head = first line, "hl" = the boxed second line), "line", "character" or "icon", "chip"
  point         "line", "icon", "chips": [a, b]                         simple head + line + object (any idea)
  window        "line", "url", "tiles": 3, "chips": [...], "icon"       interface mock: a tool or an app
  file          "line", "title" (e.g. CLAUDE.md), "rows": [[label, value], ...], "icon"   always dark: a file or memory
  before-after  "before": {"title", "items"}, "after": {"title", "items"}, "icon"           old way vs new way
  versus        "a": {"kick", "title", "items"} (ink filled), "b": {...} (outlined), "icon"  A vs B
  rows          "line", "rows": [[label, consequence], ...], "punch", "icon"               a limit or a warning
  ledger        "line", "points": [...], "icon" (default bookmark), "foot"                 the last slide: a reason to save
Usage:
  python workflows/carousel.py <spec.json>     slide-1..N.png + carousel-sheet.png; warns when content reaches the foot band
"""
import html
import json
import re
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
FONT = (REPO / "assets/fonts/HouseFont.otf").as_uri()
SMALL = (REPO / "assets/fonts/readex/ReadexPro.ttf").as_uri()   # small text: chips, line, foot, page no., badge
ICON = (REPO / "assets/3dicons/violet").as_uri()
CHARF = REPO / "assets/character-flat/full"

INK, VIOLET, HL, MONEY, PAPER, LAV, GREY, DEEP = "#0B0F19", "#3B82F6", "#60A5FA", "#22C55E", "#D1DAE8", "#A9D4FE", "#8A8597", "#193987"
W, H, M = 1080, 1350, 64            # 6 columns x 138.67 + 5 gutters x 24 = 952 between the 64 px margins
FOOT_BAND = 1290                    # content must end above it (social-design.md: zones)

NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'>"
         "<feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .1  "
         "0 0 0 0 .08  0 0 0 0 .15  0 0 0 .9 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>\")")

CSS = f"""<style>
@font-face{{font-family:House;src:url('{FONT}');unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+0030-0039,U+0660-0669;}}
@font-face{{font-family:House;src:local('Segoe UI Black'),local('Segoe UI Bold');unicode-range:U+0000-002F,U+003A-05FF,U+2000-206F;}}
@font-face{{font-family:Small;src:url('{SMALL}');font-weight:200 700}}
*{{box-sizing:border-box;margin:0}}
html{{overflow:hidden;direction:ltr;width:{W}px;height:{H}px}}
body{{font-family:House;direction:rtl;position:relative;overflow:hidden;color:{INK};width:{W}px;height:{H}px}}
.abs{{position:absolute}}
.y{{color:{VIOLET}}} .g{{color:{MONEY}}}
.mark{{background:{LAV};border-radius:8px;padding:0 10px 4px;color:{INK}}}
.noise{{position:absolute;inset:0;opacity:.1;mix-blend-mode:multiply;pointer-events:none;background-image:{NOISE}}}
.grid{{background-color:{PAPER};background-image:linear-gradient({LAV}88 1.5px,transparent 1.5px),linear-gradient(90deg,{LAV}88 1.5px,transparent 1.5px);background-size:54px 54px}}
.obj{{filter:drop-shadow(0 26px 34px rgba(25,57,135,.42))}}
.badge{{top:56px;right:{M}px;display:flex;align-items:center;gap:16px;direction:rtl}}
.badge b{{display:block;font-size:32px;line-height:1.1}} .badge small{{font:600 22px 'Segoe UI';opacity:.7;direction:ltr;display:block;text-align:right}}
.num{{top:66px;left:{M}px;font-size:34px;color:{VIOLET}}}
.eyebrow{{right:{M}px;left:{M}px;font-size:40px;color:{VIOLET}}}
.head{{right:{M}px;left:{M}px;font-size:96px;line-height:1.12}}
.line{{right:{M}px;left:{M}px;font-size:40px;line-height:1.6;opacity:.9}}
.foot{{top:1262px;left:0;right:0;text-align:center;font-size:30px;opacity:.75}}
.chip{{background:#fff;border:3px solid {LAV};border-radius:22px;padding:14px 24px 16px;font-size:32px;color:{INK};box-shadow:0 10px 24px rgba(25,57,135,.15)}}
.ring{{border-radius:50%;border:3px solid {LAV}}}
.k{{font-size:34px;color:{VIOLET}}}
.box{{position:absolute;right:{M}px;left:{M}px}}
.win{{background:#fff;border:3px solid {VIOLET};border-radius:22px;overflow:hidden;box-shadow:0 30px 60px rgba(25,57,135,.22)}}
.win .bar{{height:54px;background:#C2D5F4;display:flex;align-items:center;gap:10px;padding:0 22px;direction:ltr}}
.win .bar i{{width:14px;height:14px;border-radius:50%;background:{LAV}}}
.win .bar span{{margin-left:auto;font:600 22px 'Segoe UI';color:{GREY}}}
.tile{{border-radius:16px;position:relative;overflow:hidden}}
.row{{display:flex;align-items:center;gap:28px;padding:26px 0;border-top:2px solid rgba(59,130,246,.35)}}
.row:last-child{{border-bottom:2px solid rgba(59,130,246,.35)}}
.lbl{{width:230px;flex:none;font-size:34px;color:{VIOLET};font-weight:700}}
.val{{font-size:40px;line-height:1.35;font-weight:500}}
.nb{{width:86px;flex:none;font-size:64px;color:{VIOLET};font-weight:700;letter-spacing:-2px}}
.chip,.line,.foot,.num,.badge b,.eyebrow,.k,.lbl,.val,.nb{{font-family:Small,House}}
.chip,.foot,.num,.badge b,.eyebrow,.k{{font-weight:600}} .line{{font-weight:500}}
</style>"""


def t(s):
    """Spec text -> HTML: escape, then [y] [g] [m] spans and newlines."""
    s = html.escape(str(s or "")).replace("\n", "<br>")
    for tag, cls in (("y", "y"), ("g", "g"), ("m", "mark")):
        s = re.sub(rf"\[{tag}\](.*?)\[/{tag}\]", rf'<span class="{cls}">\1</span>', s, flags=re.S)
    return s


def obj(icon, style):
    return f'<img class="abs obj" src="{ICON}/{icon}.png" style="{style}">' if icon else ""


def head(sp, top=190, size=96):
    eb = f'<div class="abs eyebrow" style="top:{top}px">{t(sp.get("eyebrow"))}</div>' if sp.get("eyebrow") else ""
    return eb + f'<div class="abs head" style="top:{top + 58}px;font-size:{sp.get("size", size)}px">{t(sp.get("head"))}</div>'


def foot(text="اسحب ←", dark=False, style=""):
    return f'<div class="abs foot" style="color:{"#fff" if dark else INK};{style}">{t(text)}</div>'


def page(i, n, kind, body, badge):
    bg = {"cover": f"background:radial-gradient(circle at 70% 18%,{HL} 0%,{VIOLET} 38%,{DEEP} 100%)",
          "dark": f"background:radial-gradient(circle at 50% 62%,#1C2B40 0%,{INK} 70%)", "light": ""}[kind]
    txt = "" if kind == "light" else f"<style>body{{color:#fff}} .num{{color:{LAV}}} .y{{color:{HL}}} .eyebrow{{color:{HL}}}</style>"
    bd = (f'<div class="abs badge"><div><b>{t(badge.get("name"))}</b><small>{t(badge.get("handle"))}</small></div></div>'
          if badge else "")
    return (f'{CSS}{txt}<div class="abs {"grid" if kind == "light" else ""}" style="inset:0;{bg}"></div>'
            f'{bd}<div class="abs num">{i}/{n}</div>{body}<div class="noise"></div>')


# ---- structures (each returns (kind, body)) ------------------------------------------------------------------------
def cover(sp):
    pic = ""
    if sp.get("character") and (CHARF / f"{sp['character']}.png").exists():
        pic = (f'<img class="abs" src="{(CHARF / (sp["character"] + ".png")).as_uri()}" '
               f'style="left:-60px;bottom:-40px;height:640px;filter:drop-shadow(0 0 40px rgba(255,255,255,.35))">')
    elif sp.get("icon"):
        pic = obj(sp["icon"], "left:40px;bottom:120px;width:460px;transform:rotate(-8deg)")
    hl = (f'<br><span style="display:inline-block;margin-top:34px;color:#fff;background:{INK};padding:0 26px 18px;'
          f'border-radius:16px">{t(sp["hl"])}</span>') if sp.get("hl") else ""
    chip = f'<div class="abs chip" style="right:{M}px;top:1020px">{t(sp["chip"])}</div>' if sp.get("chip") else ""
    return "cover", f"""
<div class="abs eyebrow" style="top:190px;font-size:48px;color:#fff;opacity:.9">{t(sp.get("eyebrow"))}</div>
<div class="abs head" style="top:250px;font-size:{sp.get("size", 140)}px;line-height:1.05">{t(sp.get("head"))}{hl}</div>
<div class="abs line" style="top:660px;color:{LAV};font-size:44px">{t(sp.get("line"))}</div>
{pic}{chip}{foot(sp.get("foot", "اسحب ←"), True)}"""


def point(sp):
    dark, op, w = sp.get("dark"), (.35 if sp.get("dark") else 1), sp.get("icon_size", 440)
    a, b = (sp.get("chips") or ["", ""]) + [""] * (2 - len(sp.get("chips") or []))
    chips = "".join(f'<div class="abs chip" style="{pos}">{t(c)}</div>' for c, pos in
                    ((a, f"right:{M}px;top:760px"), (b, f"left:{M}px;top:1010px")) if c)
    return ("dark" if dark else "light"), f"""{head(sp)}
<div class="abs line" style="top:496px">{t(sp.get("line"))}</div>
<div class="abs ring" style="left:235px;top:635px;width:610px;height:610px;opacity:{op}"></div>
<div class="abs ring" style="left:335px;top:735px;width:410px;height:410px;opacity:{op}"></div>
{obj(sp.get("icon"), f"left:{540 - w / 2:.0f}px;top:{940 - w / 2:.0f}px;width:{w}px")}{chips}{foot(sp.get("foot", "اسحب ←"), dark)}"""


def window(sp):
    tiles = ""
    looks = [(f"linear-gradient(160deg,{HL},{VIOLET} 60%,{DEEP})", "#fff"), ("#D1DAE8", INK), (INK, "#fff")]
    for i in range(min(int(sp.get("tiles", 3)), 3)):
        bg, c = looks[i]
        sel = f"outline:4px solid {VIOLET};outline-offset:6px" if i == 0 else ""
        tiles += (f'<div class="tile" style="width:260px;height:325px;background:{bg};{sel}">'
                  f'<div class="abs" style="right:22px;top:26px;width:150px;height:22px;border-radius:8px;background:{c};opacity:.9"></div>'
                  f'<div class="abs" style="right:22px;top:62px;width:96px;height:22px;border-radius:8px;background:{c};opacity:.55"></div>'
                  f'<div class="abs" style="left:22px;bottom:24px;width:90px;height:90px;border-radius:50%;background:{MONEY if i == 1 else LAV};opacity:.9"></div></div>')
    chips = "".join(f'<span class="chip" style="position:static">{t(c)}</span>' for c in sp.get("chips", []))
    return "light", f"""{head(sp)}
<div class="abs line" style="top:400px">{t(sp.get("line"))}</div>
<div class="box win" style="top:560px;height:620px">
  <div class="bar"><i></i><i></i><i></i><span>{t(sp.get("url", ""))}</span></div>
  <div style="display:flex;gap:28px;justify-content:center;padding:52px 0 0;direction:ltr">{tiles}</div>
  <div style="display:flex;gap:16px;justify-content:center;margin-top:46px">{chips}</div>
</div>
{obj(sp.get("icon"), "left:20px;top:470px;width:200px;transform:rotate(-12deg)")}{foot(sp.get("foot", "اسحب ←"))}"""


def file(sp):
    rows = "".join(f'<div class="row" style="border-color:rgba(96,165,250,.3)"><div class="lbl" style="color:{HL}">{t(a)}</div>'
                   f'<div class="val" style="color:#fff">{t(b)}</div></div>' for a, b in sp.get("rows", []))
    title = t(sp.get("title", ""))
    if "." in title:                                              # CLAUDE.md -> CLAUDE + violet .md
        stem, ext = title.rsplit(".", 1)
        title = f'{stem}<span style="color:{HL}">.{ext}</span>'
    ic = f'<img src="{ICON}/{sp["icon"]}.png" style="width:120px;filter:drop-shadow(0 0 30px rgba(59,130,246,.6))">' if sp.get("icon") else ""
    return "dark", f"""{head(sp)}
<div class="abs line" style="top:486px;color:{LAV}">{t(sp.get("line"))}</div>
<div class="box" style="top:580px;height:650px;background:#0F141A;border:3px solid {VIOLET};border-radius:26px;padding:30px 48px;box-shadow:0 0 70px rgba(59,130,246,.35)">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;direction:ltr">
    <span style="font:700 64px 'Segoe UI';color:#fff;letter-spacing:-1px">{title}</span>{ic}</div>
  {rows}
</div>
{foot(sp.get("foot", "اسحب ←"), True)}"""


def before_after(sp):
    def block(kick, b, before):
        op = "opacity:.55;" if before else ""
        bd = f"border:3px dashed {GREY}" if before else f"border:3px solid {VIOLET};background:#fff;box-shadow:0 24px 50px rgba(25,57,135,.18)"
        lis = "".join(f'<div class="val" style="font-size:40px">{"✕" if before else "✓"}&nbsp; {t(x)}</div>' for x in b.get("items", []))
        return (f'<div style="{op}{bd};border-radius:24px;padding:40px 44px;display:flex;flex-direction:column;gap:16px">'
                f'<div class="k" style="color:{GREY if before else VIOLET}">{t(b.get("kick", kick))}</div>'
                f'<div style="font-size:{56 if before else 72}px;line-height:1.15;color:{GREY if before else INK}">{t(b.get("title"))}</div>{lis}</div>')
    return "light", f"""{head(sp)}
<div class="box" style="top:410px;display:flex;flex-direction:column;gap:40px">
  {block("قبل", sp.get("before", {}), True)}
  {block("بعد", sp.get("after", {}), False)}
</div>
{obj(sp.get("icon"), "left:40px;top:930px;width:230px;transform:rotate(10deg)")}{foot(sp.get("foot", "اسحب ←"))}"""


def versus(sp):
    def mod(m, filled):
        st = (f"background:{INK};color:#fff;border:3px solid {INK};box-shadow:0 30px 60px rgba(11,15,25,.35)" if filled
              else f"background:#fff;color:{INK};border:3px solid {LAV}")
        lis = "".join(f'<div class="val" style="font-size:34px;color:{LAV if filled else GREY}">{t(x)}</div>' for x in m.get("items", []))
        return (f'<div style="flex:1;{st};border-radius:26px;padding:36px 34px;display:flex;flex-direction:column;gap:14px;min-height:560px">'
                f'<div class="k" style="color:{HL if filled else GREY}">{t(m.get("kick"))}</div>'
                f'<div style="font-size:76px;line-height:1.05;margin-bottom:10px">{t(m.get("title"))}</div>{lis}</div>')
    return "light", f"""{head(sp)}
<div class="box" style="top:540px;display:flex;gap:28px">{mod(sp.get("a", {}), True)}{mod(sp.get("b", {}), False)}</div>
{obj(sp.get("icon"), "right:20px;top:1010px;width:210px;transform:rotate(-8deg)")}{foot(sp.get("foot", "اسحب ←"))}"""


def rows(sp):
    rs = "".join(f'<div class="row" style="padding:34px 0"><div class="lbl">{t(a)}</div><div class="val" style="font-size:42px">{t(b)}</div></div>'
                 for a, b in sp.get("rows", []))
    ic = f'<img class="obj" src="{ICON}/{sp["icon"]}.png" style="width:240px">' if sp.get("icon") else ""
    punch = (f'<div class="box" style="top:930px;display:flex;align-items:center;gap:30px">{ic}'
             f'<div style="font-size:64px;line-height:1.25">{t(sp["punch"])}</div></div>') if sp.get("punch") else ""
    return "light", f"""{head(sp)}
<div class="abs line" style="top:400px">{t(sp.get("line"))}</div>
<div class="box" style="top:520px;font-size:0">{rs}</div>
{punch}{foot(sp.get("foot", "اسحب ←"))}"""


def ledger(sp):
    rs = "".join(f'<div class="row" style="padding:18px 0"><div class="nb">{i + 1:02d}</div><div class="val" style="font-size:38px">{t(p)}</div></div>'
                 for i, p in enumerate(sp.get("points", [])))
    return "light", f"""
<div class="abs head" style="top:180px;font-size:{sp.get("size", 120)}px;line-height:1.05">{t(sp.get("head"))}</div>
<div class="abs line" style="top:340px">{t(sp.get("line"))}</div>
<div class="box" style="top:470px">{rs}</div>
{obj(sp.get("icon", "bookmark"), "left:40px;top:150px;width:200px;transform:rotate(-10deg)")}
{foot(sp.get("foot", "تابع عشان الجاي"), style=f"font-size:34px;opacity:1;color:{VIOLET}")}"""


TYPES = {"cover": cover, "point": point, "window": window, "file": file, "before-after": before_after,
         "versus": versus, "rows": rows, "ledger": ledger}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    slides = spec["slides"]
    bad = [s.get("type") for s in slides if s.get("type") not in TYPES]
    if bad:
        sys.exit(f"unknown slide type(s) {bad}; use one of {sorted(TYPES)}")
    out = (REPO / spec["out"]) if spec.get("out") else spec_path.with_name(spec_path.stem + "-slides")
    out.mkdir(parents=True, exist_ok=True)
    n = len(slides)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        for i, sp in enumerate(slides, 1):
            kind, body = TYPES[sp["type"]](sp)
            if sp.get("dark") and kind == "light":
                kind = "dark"
            f = out / f"slide-{i}.html"
            f.write_text("<!doctype html><meta charset=utf-8>" + page(i, n, kind, body, spec.get("badge")), encoding="utf-8")
            pg = b.new_page(viewport={"width": W, "height": H})
            pg.goto(f.as_uri())
            pg.wait_for_timeout(400)
            over = pg.evaluate(f"""() => [...document.querySelectorAll('.box,.abs')].filter(e => {{const r = e.getBoundingClientRect();
                return r.bottom > {FOOT_BAND} && !['foot','noise','grid'].some(c => e.classList.contains(c)) && !e.src && r.height < {H - 50}}})
                .map(e => e.className + ' ' + Math.round(e.getBoundingClientRect().bottom))""")
            if over:
                print(f"slide {i}: reaches the foot band -> {over} (shorten the text)")
            pg.screenshot(path=str(out / f"slide-{i}.png"))
            pg.close()
            f.unlink()
        b.close()
    cols = min(n, 4)
    sheet = Image.new("RGB", (cols * 370 + 10, ((n + cols - 1) // cols) * 460 + 10), "#ffffff")
    for i in range(n):
        sheet.paste(Image.open(out / f"slide-{i + 1}.png").resize((360, 450)), (10 + (i % cols) * 370, 10 + (i // cols) * 460))
    sheet.save(out / "carousel-sheet.png")
    print(f"{n} slides -> {out}")


if __name__ == "__main__":
    main()
