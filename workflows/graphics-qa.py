"""Deterministic gate for step 5. Exit 0 = green, review rounds may start.

Checks graphics-plan.json against the preset's numbers and the built files:
known move, sane times, inside the cut, readable duration, no same-anchor overlap,
min gap, build exists with an alpha channel, and SFX plan not stale.

Usage: python workflows/graphics-qa.py projects/<job>
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MIN_ON_S, PER_WORD_S, WORDS_FREE, MIN_GAP_S = 1.5, 0.25, 6, 0.3  # mirror default-overlay-style.md


def moves(preset):
    f = preset / "creative-moves.md"
    if not f.exists():
        f = REPO / "presets/youtube/default/creative-moves.md"
    return set(re.findall(r"^\|\s*`([\w-]+)`", f.read_text(encoding="utf-8-sig"), re.M))


def preset_of(job):
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    m = re.search(r"\*\*preset:\*\*\s*(presets/[^\s|]+)", run)
    return REPO / (m.group(1) if m else "presets/youtube/default/")


def has_alpha(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    fmt = r.stdout.strip()
    return any(k in fmt for k in ("yuva", "rgba", "argb", "bgra", "abgr", "gbrap", "ya")), fmt


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    gp_path = job / "graphics-plan.json"
    plan = json.loads(gp_path.read_text(encoding="utf-8-sig"))
    cuts = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))
    cut_len = sum(s["out"] - s["in"] for s in cuts["segments"])
    known = moves(preset_of(job))
    defects = []

    def d(gid, msg):
        defects.append({"id": gid, "defect": msg})

    by_anchor = {}
    for g in plan["graphics"]:
        gid = g["id"]
        if g["move"] not in known:
            d(gid, f"unknown move '{g['move']}'")
        if gid == "captions":
            src = job / "hf-graphics" / "captions.mov"  # same path preview.py overlays
        else:
            s, e = g.get("start"), g.get("end")
            if s is None or e is None or s >= e:
                d(gid, "start/end missing or inverted")
                continue
            if s < 0 or e > cut_len + 0.01:
                d(gid, f"outside cut (0..{cut_len:.2f}s)")
            words = len(str(g.get("text", "")).split())
            need = MIN_ON_S + max(0, words - WORDS_FREE) * PER_WORD_S
            if e - s < need:
                d(gid, f"on screen {e - s:.2f}s < {need:.2f}s for {words} words")
            by_anchor.setdefault(g.get("anchor", "?"), []).append((s, e, gid))
            src = job / "hf-graphics" / f"{gid}.mov"
        if not src.exists():
            d(gid, f"build missing: {src.relative_to(job)}")
        else:
            ok, fmt = has_alpha(src)
            if not ok:
                d(gid, f"no alpha channel (pix_fmt={fmt})")

    for anchor, spans in by_anchor.items():
        spans.sort()
        for (s1, e1, a), (s2, e2, b) in zip(spans, spans[1:]):
            if s2 < e1:
                d(b, f"overlaps {a} at anchor {anchor}")
            elif s2 - e1 < MIN_GAP_S:
                d(b, f"gap {s2 - e1:.2f}s after {a} < {MIN_GAP_S}s")

    sfx = job / "sfx-plan.json"
    if sfx.exists():
        want = hashlib.sha256(gp_path.read_bytes()).hexdigest()[:16]
        if json.loads(sfx.read_text(encoding="utf-8-sig")).get("graphics_plan_hash") != want:
            d("sfx", "sfx-plan.json is stale (graphics moved); re-run workflows/sfx-plan.py")

    (job / "qa-report.json").write_text(json.dumps({"defects": defects}, indent=2), encoding="utf-8")
    if defects:
        for x in defects:
            print(f"FAIL {x['id']}: {x['defect']}")
        sys.exit(1)
    print(f"GREEN: {len(plan['graphics'])} graphics, 0 defects")


if __name__ == "__main__":
    main()
