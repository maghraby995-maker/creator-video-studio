"""An intro built from the creator's own slides (short-011: "ودي صور هتساعدك في الانترو اعمل بيها انيميشن حلو كا انترو")
-> projects/<job>/intro/intro-slides.mp4 (opaque, the job's canvas, 30 fps). intro.py then adds the sound and prepends it.

The slide images are the reference, not the picture: their text and layout are redrawn as HTML in the house look (the
house font, violet / green / white, kinetic.py's pops and glass) so every element animates on its own. On screen the
house rule holds: Arabic letters only (Claude -> كلود). The content and timing live in intro/slides.json:
 {"slides": [
   {"kind": "title", "at": 0.0, "pill": "...", "title": "استوديو [y]المونتاج[/y]", "sub": "...", "chips": ["..."]},
   {"kind": "flow", "at": 2.3, "label": "...", "title": "...", "cards": [{"who": "انت", "title": "...", "sub": "..."}],
    "foot": "..."},
   {"kind": "steps", "at": 4.9, "label": "...", "title": "...", "steps": ["..."], "hot": 3, "foot": "..."}],
  "end": 7.6}
Each slide whips in from the right at "at" (the first is already there: the video opens on it) and out to the left when
the next arrives; the last whips out at "end". Whips are motion-blurred like kinetic.py's scenes. [y]..[/y] is violet,
[g]..[/g] green. Prints the beats (pops, whips) for intro.json's sfx.

Usage: python workflows/intro-slides.py projects/<job>
"""
import html
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("kinetic", REPO / ".claude/skills/graphics-build/kinetic.py")
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)

FPS, W, H = 30, 1080, 1920
POP_GAP, CARD_GAP, ROW_GAP = 0.16, 0.16, 0.16   # seconds between words, flow cards, step rows

CSS = """
.stage{position:absolute;inset:0;background:radial-gradient(120% 80% at 70% 18%,#172C4D,#0B0F19 68%);overflow:hidden}
.leak{position:absolute;width:1400px;height:1400px;left:-160px;top:-420px;border-radius:50%;
  background:radial-gradient(closest-side,rgba(59,130,246,.42),rgba(59,130,246,0));animation:leak var(--dur) linear 0s both}
@keyframes leak{from{transform:translate(0,0) scale(1)}to{transform:translate(120px,160px) scale(1.15)}}
.sl{position:absolute;inset:0;direction:rtl;text-align:right;padding:0 84px;display:flex;flex-direction:column;justify-content:center;
  gap:34px;animation:sin %WHIP%s %INOUT% var(--a) both,sout %WHIP%s %INOUT% var(--b) forwards}
.sl.first{animation:sout %WHIP%s %INOUT% var(--b) forwards}
@keyframes sin{from{transform:translateX(100%)}to{transform:none}}
@keyframes sout{from{transform:none}to{transform:translateX(-100%)}}
.klab{font-size:46px;color:#60A5FA;animation:fade .3s ease-out var(--d) both}
.big{font-size:150px;line-height:1.08;text-shadow:0 0 50px rgba(59,130,246,.6)}
.big .y,.ttl .y{color:#60A5FA}
.ttl{font-size:108px;line-height:1.12;text-shadow:0 0 40px rgba(59,130,246,.45)}
.sub{font-size:54px;color:#9FCEFF;line-height:1.35;animation:slide .4s var(--back) var(--d) both}
.gpill{align-self:flex-start;padding:14px 40px;border-radius:44px;background:var(--money);color:#0B0F19;font-size:48px;
  box-shadow:0 0 36px rgba(34,197,94,.45);animation:popin .4s var(--back) var(--d) both}
.chips{display:flex;flex-wrap:wrap;gap:18px}
.chip2{padding:14px 30px;border-radius:30px;font-size:44px;background:linear-gradient(140deg,rgba(32,53,83,.92),rgba(10,15,22,.94));
  border:2px solid rgba(96,165,250,.7);box-shadow:0 0 26px rgba(59,130,246,.4);animation:popin .36s var(--back) var(--d) both}
.cards{display:flex;flex-direction:column;gap:0}
.card{display:flex;align-items:center;gap:30px;padding:22px 34px;border-radius:30px;background:#141B24;
  border:2px solid transparent;animation:glin .45s %EXPO% var(--d) both}
.card.me{border-color:rgba(59,130,246,.85);box-shadow:0 0 30px rgba(59,130,246,.3)}
.who{width:110px;flex:none;font-size:40px}
.who.me{color:var(--money)} .who.cl{color:var(--hl)}
.ctt{font-size:62px;line-height:1.1} .csb{font-size:38px;color:#BFDBFE;margin-top:4px}
.link{width:16px;height:30px;margin-right:150px;background:var(--violet);border-radius:3px;animation:grow2 .25s ease-out var(--d) both}
@keyframes grow2{from{transform:scaleY(0)}}
.foot{font-size:42px;color:#9FCEFF;line-height:1.35;animation:fade .4s ease-out var(--d) both}
.foot .g{color:var(--money)}
.rows{display:flex;flex-direction:column;gap:20px}
.row{display:flex;align-items:center;gap:30px;padding:26px 34px;border-radius:30px;background:#141B24;border:2px solid transparent;
  animation:slide .42s var(--back) var(--d) both}
.row.hot{border-color:rgba(59,130,246,.9);box-shadow:0 0 34px rgba(59,130,246,.35)}
.num{width:70px;flex:none;font-size:92px;line-height:1;color:var(--violet);text-align:center}
.row.hot .num{color:var(--money)}
.rtx{font-size:46px;line-height:1.3}
.handle{position:absolute;left:84px;bottom:120px;font-size:40px;color:#3B82F6;direction:ltr;animation:fade .5s ease-out .2s both}
"""


def words_html(text, t0):
    """Word pops; '|' breaks the line where the slide does, so no word is left alone on a line (short-011)."""
    lines, out, t = text.split("|"), [], t0
    for ln in lines:
        out.append(f'<div>{K.word_spans(ln.strip(), t)}</div>')
        t += K.STAGGER_S * len(ln.split())
    return "".join(out)


def slide_html(s, a, b, first, beats):
    k = s["kind"]
    t = a + (0.05 if first else K.WHIP_S * 0.7)   # content starts as the whip settles
    parts = []
    if k == "title":
        if s.get("pill"):
            parts.append(f'<span class="gpill" style="--d:{t:.3f}s">{K.markup(s["pill"])}</span>')
            beats.append(("pop", t))
        parts.append(f'<div class="big">{words_html(s["title"], t + 0.18)}</div>')
        beats.append(("hit", t + 0.18))
        if s.get("sub"):
            parts.append(f'<div class="sub" style="--d:{t + 0.62:.3f}s">{K.markup(s["sub"])}</div>')
        if s.get("chips"):
            chips = []
            for i, c in enumerate(s["chips"]):
                d = t + 0.85 + POP_GAP * i
                chips.append(f'<span class="chip2" style="--d:{d:.3f}s">{K.markup(c)}</span>')
                beats.append(("pop", d))
            parts.append(f'<div class="chips">{"".join(chips)}</div>')
    elif k == "flow":
        parts.append(f'<div class="klab" style="--d:{t:.3f}s">{K.markup(s.get("label", ""))}</div>')
        parts.append(f'<div class="ttl">{words_html(s["title"], t + 0.1)}</div>')
        cards, d = [], t + 0.55
        for i, c in enumerate(s["cards"]):
            if i:
                cards.append(f'<i class="link" style="--d:{d - 0.06:.3f}s"></i>')
            me = c["who"] == "انت"
            cards.append(f'<div class="card {"me" if me else ""}" style="--d:{d:.3f}s"><span class="who {"me" if me else "cl"}">'
                         f'{html.escape(c["who"])}</span><div><div class="ctt">{K.markup(c["title"])}</div>'
                         f'<div class="csb">{K.markup(c.get("sub", ""))}</div></div></div>')
            beats.append(("pop", d))
            d += CARD_GAP
        parts.append(f'<div class="cards">{"".join(cards)}</div>')
        if s.get("foot"):
            parts.append(f'<div class="foot" style="--d:{d + 0.1:.3f}s">{K.markup(s["foot"])}</div>')
    elif k == "steps":
        parts.append(f'<div class="klab" style="--d:{t:.3f}s">{K.markup(s.get("label", ""))}</div>')
        parts.append(f'<div class="ttl">{words_html(s["title"], t + 0.1)}</div>')
        rows, d = [], t + 0.55
        for i, st in enumerate(s["steps"]):
            hot = i == s.get("hot", -1)
            rows.append(f'<div class="row {"hot" if hot else ""}" style="--d:{d:.3f}s"><span class="num">{i + 1}</span>'
                        f'<span class="rtx">{K.markup(st)}</span></div>')
            beats.append(("pop", d))
            d += ROW_GAP
        parts.append(f'<div class="rows">{"".join(rows)}</div>')
        if s.get("foot"):
            parts.append(f'<div class="foot" style="--d:{d + 0.1:.3f}s">{K.markup(s["foot"])}</div>')
    cls = "sl first" if first else "sl"
    return f'<div class="{cls}" style="--a:{a:.3f}s;--b:{b:.3f}s">{"".join(parts)}</div>'


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1]).resolve()
    spec_ = json.loads((job / "intro" / "slides.json").read_text(encoding="utf-8-sig"))
    slides, end = spec_["slides"], spec_["end"]
    beats = []
    body = []
    for i, s in enumerate(slides):
        a = s["at"]
        b = slides[i + 1]["at"] if i + 1 < len(slides) else end
        body.append(slide_html(s, a, b, i == 0, beats))
        beats.append(("whip", b))
    css = K.CSS.replace("%FONT%", K.FONT).replace("%BACK%", K.BACK).replace("%POP%", str(K.POP_S)) \
        .replace("%DRAW%", str(K.DRAW_S)).replace("%OUT%", str(K.OUT_S)).replace("%W%", str(W)).replace("%H%", str(H)) \
        .replace("%CAPY%", "0").replace("%CAPPX%", "10").replace("%EXPO%", K.EXPO).replace("%INOUT%", K.INOUT) \
        .replace("%WHIP%", f"{K.WHIP_S:.4f}")
    css += CSS.replace("%WHIP%", f"{K.WHIP_S:.4f}").replace("%INOUT%", K.INOUT).replace("%EXPO%", K.EXPO)
    handle = f'<div class="handle">{html.escape(spec_.get("handle", ""))}</div>' if spec_.get("handle") else ""
    page_html = (f'<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head><body class="v">'
                 f'<div class="stage" style="--dur:{end:.3f}s"><i class="leak"></i><div class="sgrid"></div>{handle}'
                 f'{"".join(body)}</div>{K.TICK_JS}</body></html>')
    cache = job / "intro" / "slides-cache"
    shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True)
    (cache / "intro.html").write_text(page_html, encoding="utf-8")
    whips = [s["at"] for s in slides[1:]] + [end]
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto((cache / "intro.html").as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        n = round(end * FPS)
        for i in range(n):
            t = i / FPS
            if any(w - 0.02 <= t <= w + K.WHIP_S + 0.02 for w in whips):
                K.whip_frame(page, t, cache / f"f_{i:05d}.png")
            else:
                page.evaluate(K.SEEK_JS, t)
                page.screenshot(path=str(cache / f"f_{i:05d}.png"))
        browser.close()
    out = job / "intro" / "intro-slides.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", str(cache / "f_%05d.png"),
                    "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "16", "-preset", "slow", str(out)], check=True)
    print(f"intro: {out} ({end:.2f} s)")
    for kind, t in sorted(beats, key=lambda x: x[1]):
        print(f"  {kind:5} {t:5.2f}")


if __name__ == "__main__":
    main()
