"""A 9:16 reel from a finished podcast job (the creator, 2026-12-06: «من كل واحد 2 ريلز، 45 ثانية لدقيقة»).

Makes projects/<job>-reel-<n> from projects/<job>: the raws (with the polished and denoised sound) are hard links, the
transcript, face scan and speaker fixes are copies, and the cut keeps only the given word ranges (each a whole thought,
start and end on a sentence). The camera reframes the 4K at the 9:16 window (a wide becomes a split, guest above host:
workflows/podcast.py), the key-line cards inside the ranges come along (the name card opens the reel), and the video sits
in presets/brand/<client>/frame-9x16.png with the reel's title written on the paper under the window. No hook, no promo.

  python workflows/podcast-reel.py podcast-ep2 1 "الإيه آي بيسرّع.. بس الفكرة مننا" 39-48 63-169
  J=podcast-ep2-reel-1; build-cuts.py $J cuts; plan-from-words.py $J; kinetic.py $J; podcast.py projects/$J;
  sfx-plan.py; graphics-qa.py; preview.py projects/$J --final --width 1080      # 1080x1920
"""
import json
import os
import shutil
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
BOX = [36, 172, 1008, 1360]                    # the window in 1080x1920 units (presets/brand/<client>/make-frame.py --9x16)
BASE = [BOX[2], BOX[3]]                        # the camera's size = the window at --width 1080
CARDS = [1200, round(1200 * BASE[1] / BASE[0])]
FONT = REPO / "assets/fonts/readex/ReadexPro.ttf"


def title_frame(dst, title, name):
    """frame-9x16.png with the reel's title (and the guest's name) on the paper under the window. Arabic is shaped
    by the browser (PIL here has no libraqm), the same way as the thumbnails."""
    from playwright.sync_api import sync_playwright
    im = Image.open(REPO / "presets/brand/<client>/frame-9x16.png").convert("RGBA")
    S = im.width / 1080
    top = round((BOX[1] + BOX[3] + 30) * S)
    html = dst / "_title.html"
    html.write_text(f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:NG;src:url('{FONT.as_uri()}')}}
html,body{{margin:0;background:transparent}}
.t{{width:{im.width}px;padding:0 {round(48*S)}px {round(28*S)}px;box-sizing:border-box;font-family:NG;direction:rtl;text-align:center}}
.n{{color:#B8462E;font-weight:700;font-size:{round(32*S)}px;line-height:1.3}}
.h{{color:#111;font-weight:800;font-size:{round(58*S)}px;line-height:1.4;margin-top:{round(6*S)}px}}
</style></head><body><div class="t" id="t"><div class="n">{name}</div><div class="h">{title}</div></div></body></html>""",
                    encoding="utf-8")
    shot = dst / "_title.png"
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        pg = b.new_page(viewport={"width": im.width, "height": im.height - top})
        pg.goto(html.as_uri()); pg.wait_for_timeout(400)
        pg.locator("#t").screenshot(path=str(shot), omit_background=True)
        b.close()
    t = Image.open(shot).convert("RGBA")
    im.alpha_composite(t, (0, top))
    out = dst / "frame-9x16.png"
    im.save(out)
    return out.relative_to(REPO).as_posix()


CAP_MID, CAP_LOW = 0.5, 0.86     # caption card centre, as a fraction of the window's height


def caption_spans(job):
    """Captions follow the camera (the creator, 2026-12-08): in the middle on a split (wide: guest above host), at the
    bottom on one face, and back in the middle while a low-left card is up so the two never overlap.
    Reads camera-plan.json and graphics-plan.json (cut seconds), writes c01's y_spans into graphics-plan.src.json;
    then plan-from-words.py and kinetic.py re-render the captions."""
    shots = json.loads((job / "camera-plan.json").read_text(encoding="utf-8-sig"))["shots"]
    gp = json.loads((job / "graphics-plan.json").read_text(encoding="utf-8-sig"))["graphics"]
    cards = [(g["start"], g["end"]) for g in gp if g.get("move") != "captions"]
    marks = sorted({0.0, *[s["start"] for s in shots], *[s["end"] for s in shots], *[t for c in cards for t in c]})
    spans = []
    for a, b in zip(marks, marks[1:]):
        mid = (a + b) / 2
        sh = next((s for s in shots if s["start"] <= mid < s["end"]), None)
        split = sh is None or sh.get("subj") is None
        y = CAP_MID if split or any(c0 <= mid < c1 for c0, c1 in cards) else CAP_LOW
        if spans and spans[-1]["y"] == y:
            spans[-1]["to"] = round(b, 3)
        else:
            spans.append({"from": round(a, 3), "to": round(b, 3), "y": y})
    if spans:
        spans[-1]["to"] = 9999
    p = job / "graphics-plan.src.json"
    gs = json.loads(p.read_text(encoding="utf-8-sig"))
    for g in gs["graphics"]:
        if g.get("move") == "captions":
            g["y_spans"] = spans
    p.write_text(json.dumps(gs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{job.name}: captions " + " ".join(f"{s['from']:.1f}{'M' if s['y'] == CAP_MID else 'B'}" for s in spans))


def main():
    if sys.argv[1] == "--caps":                # python workflows/podcast-reel.py --caps <reel job>
        return caption_spans(REPO / "projects" / sys.argv[2])
    src = REPO / "projects" / sys.argv[1]
    n, title = sys.argv[2], sys.argv[3]
    ranges = [tuple(int(v) for v in r.split("-")) for r in sys.argv[4:]]
    dst = REPO / "projects" / f"{src.name}-reel-{n}"
    for d in ("raw", "transcript", "camera"):
        (dst / d).mkdir(parents=True, exist_ok=True)
    for f in list((src / "raw").glob("*.mp4")) + list((src / "raw").glob("*.denoised.wav")):
        t = dst / "raw" / f.name
        if t.exists():
            t.unlink()
        os.link(f, t)
    words = json.loads((src / "transcript/words.json").read_text(encoding="utf-8-sig"))
    for f in ("words.json", "cuts.json"):         # cuts.json: build-cuts.py reads its source and fps, then rewrites it
        shutil.copy2(src / "transcript" / f, dst / "transcript" / f)
    nw = len(words.get("words", words) if isinstance(words, dict) else words)
    drops = json.loads((src / "transcript/drops.json").read_text(encoding="utf-8-sig"))
    keep, prev = [], 0
    for a, b in ranges:                       # everything outside the ranges goes
        if a > prev:
            keep.append({"from": prev, "to": a - 1, "why": f"outside reel {n}"})
        prev = b + 1
    if prev < nw:
        keep.append({"from": prev, "to": nw - 1, "why": f"outside reel {n}"})
    drops["drops"] = drops["drops"] + keep
    (dst / "transcript/drops.json").write_text(json.dumps(drops, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy2(src / "camera/faces.json", dst / "camera/faces.json")
    inside = lambda i: any(a <= i <= b for a, b in ranges)
    ps = json.loads((src / "podcast.src.json").read_text(encoding="utf-8-sig"))
    ps["size"] = BASE
    ps["push_at"] = [w for w in ps.get("push_at", []) if inside(w)]
    (dst / "podcast.src.json").write_text(json.dumps(ps, ensure_ascii=False), encoding="utf-8")
    gs = json.loads((src / "graphics-plan.src.json").read_text(encoding="utf-8-sig"))
    cards = []
    for g in gs["graphics"]:
        if g["id"] == "n01" and not inside(g["from"]):       # the name card opens the reel
            g = dict(g, **{"from": ranges[0][0], "to": min(ranges[0][0] + 10, ranges[0][1])})
        if inside(g["from"]) and inside(g["to"]):
            cards.append(g)
    n01 = next((c for c in cards if c["id"] == "n01"), None)
    for c in cards:              # a key card on the name card's words: the card takes the first line, the name follows (rehab reel 1)
        if n01 and c is not n01 and c["from"] <= n01["from"] <= c["to"]:
            c["to"] = c["from"] + 10
            end = next(b for a, b in ranges if a <= n01["from"] <= b)
            n01["from"], n01["to"] = c["to"] + 1, min(c["to"] + 15, end)
    # captions through the whole reel in a a client's card; middle until --caps reads the camera plan (the creator, 2026-12-08)
    cards.append({"id": "c01", "move": "captions", "from": ranges[0][0], "to": ranges[-1][1],
                  "y_spans": [{"from": 0, "to": 9999, "y": CAP_MID}]})
    gs["graphics"], gs["canvas"] = cards, CARDS
    gs.setdefault("theme", {})["extra"] = (
        f".low-left{{top:{round(CARDS[1] * 0.80)}px}}"
        # a long key line ran off the window (hadir reel 2, 2026-12-08): cap the card, smaller text, wrap to 2 lines
        ".low-left .glass{max-width:1040px}.low-left .gtxt{white-space:normal;font-size:56px;line-height:1.25}"
        ":root{--hl:#B8462E}"
        ".cap{color:#111;text-shadow:none;font-size:60px;line-height:1.35;padding:14px 34px 20px;border-radius:16px;"
        "background-color:#FBF9F4;border:3px solid #111;box-shadow:8px 8px 0 #111;max-width:1000px}"
        "@keyframes cold{to{color:#111;transform:none}}")
    (dst / "graphics-plan.src.json").write_text(json.dumps(gs, ensure_ascii=False, indent=1), encoding="utf-8")
    name = next((g["text"] for g in gs["graphics"] if g["id"] == "n01"), "")
    png = title_frame(dst, title, name + "  ·  a client's Podcast" if name else "a client's Podcast")
    (dst / "frame.json").write_text(json.dumps({"png": png, "box": BOX, "canvas": [1080, 1920]}), encoding="utf-8")
    run = (src / "RUN.md").read_text(encoding="utf-8-sig").split("\n")[0].replace(src.name, dst.name)
    (dst / "RUN.md").write_text(f"{run}\n\n- format: short-form 9:16 reel of {src.name} (workflows/podcast-reel.py)\n"
                                "- **preset:** presets/youtube/podcast/ (the episode's grade: neutral, no violet LUT)\n"
                                f"- title: {title}\n- words: {' '.join(sys.argv[4:])}\n", encoding="utf-8")
    print(f"{dst.name}: {len(cards)} cards, camera {BASE[0]}x{BASE[1]}, render --width 1080")


if __name__ == "__main__":
    main()
