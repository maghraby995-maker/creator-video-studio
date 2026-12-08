"""Swap the house colours for the creator's own, everywhere they are written (code, presets, pip.json).

The kit ships the original look: ink #0B0A10, violet #8B5CF6, lavender #C4B5FD, highlight #A78BFA, money #22E55B.
Every colour literal (#rrggbb, rgb()/rgba()) is sorted into a family by hue: violets follow --accent
(their hue and saturation shift with it, their lightness keeps its relation to violet), greens follow --money.
The five tokens themselves map exactly when you pass them. Greys, black and white never change.
Default is a dry run that prints every change; add --apply to write.

Usage: python setup/recolor.py --accent "#E11D48" --money "#22C55E" [--lavender ...] [--highlight ...] [--ink ...] [--apply]
"""
import argparse
import colorsys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPE = ["presets", "workflows", ".claude/skills", "lanes"]
TEXT = {".py", ".json", ".md", ".html", ".css", ".js"}   # .html: workflows/screen-anim.html kept the house violet (2026-11-06)
BASE = {"ink": "#0B0A10", "accent": "#8B5CF6", "lavender": "#C4B5FD", "highlight": "#A78BFA", "money": "#22E55B"}
HEX = re.compile(r"#([0-9a-fA-F]{6})\b")
RGB = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")


def to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hls(rgb):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb))


def family(rgb):
    h, l, s = hls(rgb)
    if s < 0.15 or l < 0.02 or l > 0.98:
        return None
    deg = h * 360
    if 235 <= deg <= 300:
        return "accent"
    if 95 <= deg <= 165:
        return "money"
    return None


def shift(rgb, old, new):
    h, l, s = hls(rgb)
    oh, ol, os_ = hls(old)
    nh, nl, ns = hls(new)
    h2 = (h + nh - oh) % 1.0
    s2 = min(1.0, s * (ns / os_ if os_ else 1))
    l2 = min(1.0, l * (nl / ol)) if ol else l
    return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h2, l2, s2))


def build_map(a):
    exact = {}
    for k in BASE:
        v = getattr(a, k)
        if v:
            exact[to_rgb(BASE[k])] = to_rgb(v)

    def map_rgb(rgb):
        if rgb in exact:
            return exact[rgb]
        fam = family(rgb)
        target = getattr(a, fam) if fam else None
        return shift(rgb, to_rgb(BASE[fam]), to_rgb(target)) if target else rgb
    return map_rgb


def main():
    ap = argparse.ArgumentParser()
    for k in BASE:
        ap.add_argument(f"--{k}")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    m = build_map(a)
    total = 0
    for d in SCOPE:
        for f in (ROOT / d).rglob("*"):
            if not f.is_file() or f.suffix not in TEXT:
                continue
            text = f.read_text(encoding="utf-8")
            hits = []

            def hex_sub(mo):
                old = to_rgb(mo.group(1))
                new = m(old)
                if new == old:
                    return mo.group(0)
                out = "#%02X%02X%02X" % new
                hits.append(f"#{mo.group(1)} -> {out}")
                return out

            def rgb_sub(mo):
                old = tuple(int(x) for x in mo.groups())
                new = m(old)
                if new == old:
                    return mo.group(0)
                hits.append(f"rgb{old} -> rgb{new}")
                head = mo.group(0)[: mo.group(0).index("(") + 1]
                return f"{head}{new[0]},{new[1]},{new[2]}"

            new_text = RGB.sub(rgb_sub, HEX.sub(hex_sub, text))
            if hits:
                total += len(hits)
                print(f"{f.relative_to(ROOT)}: {len(hits)} change(s)  e.g. {hits[0]}")
                if a.apply:
                    f.write_text(new_text, encoding="utf-8", newline="")
    print(f"{total} colour literals {'changed' if a.apply else 'would change (dry run, add --apply)'}")


if __name__ == "__main__":
    main()
