"""Thumbnail design language «الدليل» (2026-10-29): tokens, components and 8 archetypes, rendered with Playwright + Edge.

The rules live in presets/brand/default/thumbnail.md. This file is the HOW: every thumbnail is one archetype filled
with a spec, so the channel looks like one system while each video gets the layout that fits its idea.

Spec (JSON, a list or {"thumbs": [...]}), one per thumbnail:
  {"id": "A", "type": "verdict|command|split|number|versus|steps|question|mistake", "ground": "night|paper|violet",
   ...type fields (see the archetype functions)..., "out": "path/to/file.png"}
Images in specs are paths relative to the repo. 3D objects are slugs from assets/3dicons/violet/.
Usage:
  python workflows/thumbkit.py <spec.json>            render each spec (1280x720) + <spec>-sheet.png (full + phone size)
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
SMALL = (REPO / "assets/fonts/readex/ReadexPro.ttf").as_uri()   # labels and pills (approved 2026-10-29)
ICON = REPO / "assets/3dicons/violet"

# ---- tokens -------------------------------------------------------------------------------------------------------
INK, NIGHT2, VIOLET, HL, LAV, PAPER, MONEY, GREY = "#0B0F19", "#141922", "#3B82F6", "#60A5FA", "#A9D4FE", "#D1DAE8", "#22C55E", "#8A8597"
W, H, MARGIN = 1280, 720, 56
DIGITS = "font-family:Small,House;font-weight:700;letter-spacing:-6px;"   # big numbers in Readex Bold (approved 2026-10-29); spec "digits": "house" keeps Palestine
SIZES = {"verdict": 210, "head": 150, "sub": 92, "label": 40}   # the only four type sizes

GROUNDS = {
    "night": f"background:{INK};color:#fff",
    "paper": f"background:{PAPER};color:{INK}",
    "violet": f"background:radial-gradient(circle at 70% 25%,{HL},{VIOLET} 45%,#193987);color:#fff",
}
GROUND_LAYERS = {
    "night": f"""<div class="abs" style="inset:0;background:radial-gradient(circle at 25% 50%,rgba(59,130,246,.45),transparent 55%),radial-gradient(circle at 90% 100%,rgba(59,130,246,.2),transparent 45%)"></div>
<div class="abs" style="inset:0;opacity:.16;background-image:linear-gradient({HL}44 1px,transparent 1px),linear-gradient(90deg,{HL}44 1px,transparent 1px);background-size:48px 48px"></div>""",
    "paper": f"""<div class="abs" style="inset:0;background:radial-gradient(ellipse at 30% 40%,#fff 0%,{PAPER} 60%,#BFCCDF 100%)"></div>
<div class="abs" style="inset:0;opacity:.5;background-image:linear-gradient({LAV}88 1.5px,transparent 1.5px),linear-gradient(90deg,{LAV}88 1.5px,transparent 1.5px);background-size:48px 48px"></div>""",
    "violet": "",
}
FRAMES = {"paper": f'<div class="abs" style="inset:0;box-shadow:inset 0 0 0 12px {VIOLET};pointer-events:none"></div>'}

CSS = f"""<style>
@font-face{{font-family:House;src:url('{FONT}');unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+0030-0039,U+0660-0669,U+061F;}}
@font-face{{font-family:Small;src:url('{SMALL}');font-weight:200 700}}
@font-face{{font-family:House;src:local('Segoe UI Black'),local('Segoe UI Bold');unicode-range:U+0000-002F,U+003A-05FF,U+2000-206F;}}
*{{box-sizing:border-box;margin:0}} html{{overflow:hidden;direction:ltr}}
html,body{{width:{W}px;height:{H}px}}
body{{font-family:House;direction:rtl;position:relative;overflow:hidden}}
.abs{{position:absolute}}
.hl{{color:{HL}}} .vi{{color:{VIOLET}}} .gr{{color:{MONEY}}} .gy{{color:{GREY}}}
.ground-paper .hl{{color:{VIOLET}}}
.t{{line-height:1.02;white-space:nowrap;-webkit-text-stroke:10px {INK};paint-order:stroke fill}}
.ground-paper .t{{-webkit-text-stroke:10px #fff}}
.shadow{{text-shadow:0 8px 30px rgba(0,0,0,.55)}}
.win{{border-radius:18px;overflow:hidden;border:3px solid {VIOLET};background:#000;
  box-shadow:0 0 0 8px rgba(59,130,246,.18),0 30px 60px rgba(0,0,0,.55),0 0 80px rgba(59,130,246,.45)}}
.win .bar{{height:34px;background:{NIGHT2};display:flex;gap:9px;align-items:center;padding:0 14px;direction:ltr}}
.win .bar i{{width:13px;height:13px;border-radius:50%;background:#2E3A48}}
.win img{{display:block;width:100%}}
.term{{background:#0C1016;padding:30px 32px 40px;font-size:84px;line-height:1.1;color:#fff}}
.term b{{font:700 64px Consolas,monospace;color:{MONEY};margin-left:18px}}
.cursor{{display:inline-block;width:38px;height:80px;background:{VIOLET};vertical-align:-14px;margin-right:12px}}
.pill,.bar-ink{{font-family:Small,House;font-weight:700}}
.pill{{font-size:{SIZES['label']}px;padding:2px 24px 12px;border-radius:999px;white-space:nowrap}}
.bar-ink{{background:{INK};color:#fff;padding:2px 26px 12px}}
.obj{{filter:drop-shadow(0 22px 28px rgba(0,0,0,.45))}}
.card{{background:#fff;border:3px solid {LAV};border-radius:24px;box-shadow:0 14px 30px rgba(25,57,135,.18);color:{INK}}}
</style>"""


def esc(s):
    return html.escape(str(s))


def tone(s):
    """[h]..[/h] highlight, [g]..[/g] good/money, [x]..[/x] grey (the old way). Newline -> <br>."""
    s = esc(s).replace("\n", "<br>")
    for k, c in (("h", "hl"), ("g", "gr"), ("x", "gy")):
        s = s.replace(f"[{k}]", f'<span class="{c}">').replace(f"[/{k}]", "</span>")
    return s


def uri(p):
    return (REPO / p).as_uri()


# ---- components ---------------------------------------------------------------------------------------------------
def window(src, style, tilt=""):
    return f'<div class="abs win" style="{style};transform:{tilt or "none"}"><div class="bar"><i></i><i></i><i></i></div><img src="{uri(src)}"></div>'


def timeline(style, tilt=""):
    """A bold, simple editing timeline (reads as 'editing' at 120 px): 3 tracks of clips, one cut, a playhead."""
    tracks = [[(0, 30, HL), (32, 26, VIOLET), (60, 40, HL)],
              [(0, 18, "#3460A0"), (20, 44, "#3460A0"), (66, 34, "#3460A0")],
              [(0, 100, MONEY)]]
    rows = "".join(
        f'<div style="position:relative;height:{70 if i < 2 else 34}px;margin-bottom:16px">' +
        "".join(f'<div style="position:absolute;left:{x}%;width:{w}%;top:0;bottom:0;border-radius:12px;background:{c};{"opacity:.85;background:repeating-linear-gradient(90deg," + c + " 0 6px,transparent 6px 10px)" if i == 2 else ""}"></div>' for x, w, c in t) +
        "</div>" for i, t in enumerate(tracks))
    return (f'<div class="abs" style="{style};transform:{tilt or "none"};background:{NIGHT2};border:3px solid {VIOLET};border-radius:22px;padding:30px 26px 14px;'
            f'box-shadow:0 0 0 8px rgba(59,130,246,.18),0 30px 60px rgba(0,0,0,.55),0 0 80px rgba(59,130,246,.45)">{rows}'
            f'<div style="position:absolute;left:58%;top:10px;bottom:10px;width:8px;border-radius:4px;background:#fff;box-shadow:0 0 18px #fff"></div>'
            f'<div style="position:absolute;left:calc(58% - 14px);top:0;width:36px;height:24px;border-radius:6px;background:#fff"></div></div>')


def proof(s, style, tilt=""):
    p = s.get("proof", "timeline")
    if s.get("face"):
        return f'<img class="abs" src="{uri(s["face"])}" style="{s.get("face_style", "left:-20px;bottom:-40px;height:780px")};filter:drop-shadow(0 0 40px rgba(59,130,246,.6))">'
    return timeline(style, tilt) if p == "timeline" else window(p, style, tilt)


def obj(slug, style):
    return f'<img class="abs obj" src="{(ICON / (slug + ".png")).as_uri()}" style="{style}">'


def arrow(style, color=HL, flip=False):
    d = "M10 70 C 60 10, 120 100, 180 30" if not flip else "M180 70 C 130 10, 70 100, 10 30"
    head = "M156 30 L184 26 L178 54" if not flip else "M34 30 L6 26 L12 54"
    return (f'<svg class="abs" style="{style}" width="200" height="110" viewBox="0 0 200 110">'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="{head}" fill="none" stroke="{color}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def underline(style, color=MONEY):
    return (f'<svg class="abs" style="{style}" viewBox="0 0 300 30" preserveAspectRatio="none">'
            f'<path d="M4 20 C 70 6, 150 26, 296 10" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round"/></svg>')


def strike(style, color=VIOLET):
    return (f'<svg class="abs" style="{style}" viewBox="0 0 300 60" preserveAspectRatio="none">'
            f'<path d="M6 40 C 90 20, 200 50, 294 18" fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round"/></svg>')


def tag(text, style, kind="violet"):
    bg = {"violet": f"background:{VIOLET};color:#fff", "white": f"background:#fff;color:{INK}",
          "grey": "background:#2A2633;color:#bbb", "green": f"background:{MONEY};color:{INK}"}[kind]
    return f'<div class="abs pill" style="{bg};{style}">{tone(text)}</div>'


# ---- archetypes (each returns the body HTML) ----------------------------------------------------------------------
def verdict(s):
    """Question + one-word verdict + the real proof window. The default for tool videos."""
    return (proof(s, "left:50px;top:170px;width:560px", "perspective(1400px) rotateY(-16deg) rotate(2deg)") +
            (obj(s["object"], "left:440px;top:120px;width:220px;transform:rotate(-30deg)") if s.get("object") else "") +
            f'<div class="abs t shadow" style="right:{MARGIN}px;top:40px;font-size:{SIZES["head"]}px">{tone(s["question"])}</div>'
            f'<div class="abs t" style="right:{MARGIN}px;top:220px;font-size:{SIZES["verdict"]}px;color:{HL};text-shadow:0 0 40px rgba(59,130,246,.7)">{tone(s["verdict"])}</div>' +
            (tag(s["label"], f"right:{MARGIN + 4}px;top:540px", "white") if s.get("label") else ""))


def command(s):
    """The literal command typed in a terminal -> the result. For 'how' videos about the system."""
    return (f'<div class="abs t" style="right:{MARGIN}px;top:46px;font-size:{SIZES["head"] + 20}px">{tone(s["headline"])}</div>'
            f'<div class="abs win" style="right:{MARGIN}px;top:300px;width:600px;border-color:#2E3A48;box-shadow:0 30px 60px rgba(0,0,0,.6)">'
            f'<div class="bar"><i></i><i></i><i></i></div><div class="term"><b>&gt;</b>{esc(s["command"])}<span class="cursor"></span></div></div>' +
            arrow("left:500px;top:390px", flip=True) +
            proof(s, "left:40px;top:300px;width:470px", "perspective(1200px) rotateY(-14deg)"))


def split(s):
    """Before (grey) | after (vivid). Before on the right: Arabic reads right to left."""
    return (f'<img class="abs" src="{uri(s["before"])}" style="right:0;top:0;width:640px;height:720px;object-fit:cover;object-position:{s.get("before_pos", "50% 50%")};filter:grayscale(1) brightness(.7)">'
            f'<img class="abs" src="{uri(s["after"])}" style="left:0;top:0;width:640px;height:720px;object-fit:cover;object-position:{s.get("after_pos", "50% 50%")}">'
            f'<div class="abs" style="left:632px;top:0;width:16px;height:720px;background:{VIOLET};box-shadow:0 0 30px {VIOLET}"></div>' +
            tag(s.get("before_label", "قبل"), "right:40px;top:40px", "grey") + tag(s.get("after_label", "بعد"), "left:40px;top:40px") +
            obj("forward", "left:560px;top:250px;width:160px;transform:scaleX(-1)") +
            f'<div class="abs" style="left:0;right:0;bottom:0;height:240px;background:linear-gradient(transparent,rgba(11,15,25,.92) 55%)"></div>'
            f'<div class="abs t" style="left:0;right:0;bottom:40px;text-align:center;font-size:{SIZES["sub"] + 26}px;color:#fff">{tone(s["headline"])}</div>')


def number(s):
    """One real number, huge, + its unit + one object. For results, prices, counts."""
    return (f'<div class="abs t" style="right:{MARGIN}px;top:20px;font-size:330px;line-height:1;color:{s.get("color", HL)};{DIGITS if s.get("digits", "readex") == "readex" else ""}text-shadow:0 0 50px rgba(59,130,246,.6)">{esc(s["number"])}</div>'
            f'<div class="abs t" style="right:{MARGIN + 10}px;top:370px;font-size:{SIZES["sub"] + 20}px">{tone(s["unit"])}</div>' +
            (f'<div class="abs" style="right:{MARGIN + 10}px;top:530px;font-size:{SIZES["label"] + 6}px"><span class="bar-ink" style="background:{VIOLET}">{tone(s["label"])}</span></div>' if s.get("label") else "") +
            (window(s["proof"], "left:50px;top:150px;width:520px", "rotate(-4deg)") if s.get("proof") else "") +
            obj(s.get("object", "video-camera"), f"left:{'380px;top:420px;width:260px' if s.get('proof') else '120px;top:140px;width:460px'}"))


def versus(s):
    """A vs B: the loser grey with its object desaturated, the winner violet. For choices and comparisons."""
    a, b = s["a"], s["b"]   # a = right (read first), b = left
    def side(x, right, win):
        pos = "right:0" if right else "left:0"
        col = HL if win else GREY
        f = "" if win else "filter:grayscale(1) brightness(.75);"
        return (f'<div class="abs" style="{pos};top:0;width:640px;height:720px;{"background:rgba(59,130,246,.12)" if win else ""}"></div>'
                f'<img class="abs obj" src="{(ICON / (x["object"] + ".png")).as_uri()}" style="{"right" if right else "left"}:170px;top:170px;width:300px;{f}">'
                f'<div class="abs t" style="{"right" if right else "left"}:0;width:640px;text-align:center;top:500px;font-size:{SIZES["sub"] + 8}px;color:{col}">{tone(x["label"])}</div>')
    return (side(a, True, s.get("winner") == "a") + side(b, False, s.get("winner") == "b") +
            f'<div class="abs" style="left:575px;top:250px;width:130px;height:130px;border-radius:50%;background:{VIOLET};color:#fff;font:900 54px/120px Segoe UI;text-align:center;direction:ltr;box-shadow:0 0 0 10px {INK},0 0 40px {VIOLET}">VS</div>'
            f'<div class="abs t" style="left:0;right:0;top:40px;text-align:center;font-size:{SIZES["label"] + 20}px">{tone(s.get("headline", ""))}</div>')


def steps(s):
    """A numbered row of 3 cards with objects (paper ground). For tutorials and lists."""
    items = s["items"][:3]
    cards = "".join(
        f'<div class="abs card" style="right:{MARGIN + i * 400}px;top:300px;width:370px;height:330px">'
        f'<div class="abs" style="right:22px;top:14px;font-size:60px;color:{VIOLET}">{i + 1}</div>'
        f'<img class="obj" src="{(ICON / (it["object"] + ".png")).as_uri()}" style="position:absolute;left:105px;top:40px;width:170px">'
        f'<div class="abs t" style="left:0;right:0;top:225px;text-align:center;font-size:{SIZES["label"] + 8}px">{tone(it["label"])}</div></div>'
        for i, it in enumerate(items))
    return f'<div class="abs t" style="right:{MARGIN}px;left:{MARGIN}px;top:60px;font-size:{SIZES["sub"] + 18}px">{tone(s["headline"])}</div>' + cards


def question(s):
    """A search question, word for word, with two objects that answer it. For 'ازاي' videos."""
    return (f'<div class="abs t" style="right:{MARGIN}px;top:80px;font-size:{SIZES["sub"] + 28}px;line-height:1.1">{tone(s["question"])}</div>'
            f'<div class="abs" style="right:{MARGIN}px;top:430px;font-size:{SIZES["label"] + 10}px"><span class="bar-ink">{tone(s["label"])}</span></div>' +
            obj(s["objects"][0], "left:40px;top:250px;width:270px;transform:rotate(-8deg)") +
            obj("link", "left:210px;top:360px;width:150px;transform:rotate(20deg)") +
            obj(s["objects"][1], "left:250px;top:150px;width:220px;transform:rotate(8deg)") +
            f'<div class="abs" style="left:80px;top:30px;font:900 170px Segoe UI;color:{VIOLET};opacity:.9">?</div>')


def mistake(s):
    """The old way struck through, the right way in violet. For myths and 'you're doing it wrong'."""
    return (f'<div class="abs t" style="right:{MARGIN}px;top:60px;font-size:{SIZES["head"]}px;color:{GREY}">{tone(s["wrong"])}</div>' +
            strike(f"right:{MARGIN - 10}px;top:120px;width:{s.get('strike_w', 560)}px;height:80px") +
            f'<div class="abs t" style="right:{MARGIN}px;top:290px;font-size:{SIZES["head"]}px;color:{HL};text-shadow:0 0 40px rgba(59,130,246,.6)">{tone(s["right"])}</div>' +
            (tag(s["label"], f"right:{MARGIN + 4}px;top:520px", "white") if s.get("label") else "") +
            obj(s.get("object", "computer"), "left:50px;top:180px;width:340px"))


def cover(s):
    """9:16 short cover (1080x1920): eyebrow pill, one huge number or word, a sub line, an optional CTA bar, and the flat
    character in whatever height is left below the text (at most char_h), so text and character never overlap.
    The text is one flex column, so each line sits under the one above whatever its size: Palestine's descenders
    (ي، ج) and dots reach far past the line box, so line heights stay generous (fixed positions overlapped on reel 11, 2026-10-29).
    Digit runs in the big line use Readex Bold (approved 2026-10-29); spec "digits": "house" keeps Palestine."""
    big = s.get("big_size", 300)
    big_html = tone(s["big"])
    if s.get("digits", "readex") == "readex":
        big_html = re.sub(r"(?<![#\w])(\d[\d.,%]*)", lambda m: f'<span style="{DIGITS}">{m.group(1)}</span>', big_html)
    cta = (f'<div style="font-size:{SIZES["label"] + 16}px;margin-top:20px"><span class="bar-ink" style="background:#fff;color:{INK}">{tone(s["cta"])}</span></div>'
           if s.get("cta") else "")
    return (f'<div class="abs" style="left:40px;right:40px;top:{s.get("text_top", 290)}px;bottom:0;display:flex;flex-direction:column;align-items:center;text-align:center">'
            f'<span class="pill" style="background:{VIOLET};color:#fff">{tone(s.get("eyebrow", ""))}</span>'
            f'<div class="t fit" style="font-size:{big}px;line-height:1.3;margin-top:18px;max-width:100%;color:{HL};text-shadow:0 0 50px rgba(59,130,246,.6)">{big_html}</div>'
            f'<div class="t" style="font-size:{SIZES["sub"] + 12}px;line-height:1.75;margin-top:30px">{tone(s["sub"])}</div>{cta}'
            f'<div style="flex:1 1 0;min-height:0;width:100%;display:flex;justify-content:center;align-items:flex-end;margin-top:30px">'
            f'<img src="{uri(s["character"])}" style="height:{s.get("char_h", 1000)}px;max-height:100%;object-fit:contain;object-position:bottom;filter:drop-shadow(0 0 50px rgba(96,165,250,.55))"></div></div>')


ARCHETYPES = {"cover": cover, "verdict": verdict, "command": command, "split": split, "number": number,
              "versus": versus, "steps": steps, "question": question, "mistake": mistake}


def page(s):
    g = s.get("ground", "paper" if s["type"] == "steps" else "night")
    w, h = s.get("size", (W, H))
    css = CSS.replace(f"width:{W}px;height:{H}px", f"width:{w}px;height:{h}px")
    return (f'<!doctype html><meta charset=utf-8>{css}<body class="ground-{g}" style="{GROUNDS[g]}">'
            f'{GROUND_LAYERS[g]}{ARCHETYPES[s["type"]](s)}{FRAMES.get(g, "")}</body>')


def render(specs, browser):
    outs = []
    for s in specs:
        out = REPO / s["out"]
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".html")
        tmp.write_text(page(s), encoding="utf-8")
        w, h = s.get("size", (W, H))
        pg = browser.new_page(viewport={"width": w, "height": h})
        pg.goto(tmp.as_uri()); pg.wait_for_timeout(450)
        # .fit lines shrink until they fit their column (a wide big line on a cover ran off both edges, 2026-10-29)
        pg.evaluate("""async () => { await document.fonts.ready; for (const e of document.querySelectorAll('.fit')) {
            let f = parseFloat(getComputedStyle(e).fontSize); const w = e.parentElement.clientWidth;
            while (e.scrollWidth > w && f > 60) { f -= 6; e.style.fontSize = f + 'px'; } } }""")
        pg.wait_for_timeout(100)
        pg.screenshot(path=str(out)); pg.close()
        outs.append(out)
    return outs


def sheet(paths, out):
    cols = 2
    rows = (len(paths) + 1) // 2
    im = Image.new("RGB", (cols * 650 + 10, rows * 520 + 10), "#ffffff")
    for i, p in enumerate(paths):
        t = Image.open(p).convert("RGB")
        x, y = 10 + (i % cols) * 650, 10 + (i // cols) * 520
        big = t.copy(); big.thumbnail((640, 360)); im.paste(big, (x, y))
        small = t.copy(); small.thumbnail((240, 135)); im.paste(small, (x, y + 368))   # phone feed size
        tiny = t.copy(); tiny.thumbnail((120, 68)); im.paste(tiny, (x + 252, y + 368))   # the 120 px test
    im.save(out)


def main(argv):
    if not argv:
        sys.exit(__doc__)
    spec_path = REPO / argv[0]
    data = json.loads(spec_path.read_text(encoding="utf-8"))
    specs = data["thumbs"] if isinstance(data, dict) else data
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        paths = render(specs, b)
        b.close()
    sheet(paths, spec_path.with_name(spec_path.stem + "-sheet.png"))
    print("\n".join(str(x) for x in paths))


if __name__ == "__main__":
    main(sys.argv[1:])
