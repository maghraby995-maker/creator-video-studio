"""Turn a word-anchored plan into graphics-plan.json with times on the CUT timeline.

Input  projects/<job>/graphics-plan.src.json: graphics with "from"/"to" word indices
       (from words.json) and optional "<name>_at" word-index lists ("items_at" for list and
       checklist reveals, "words_at" for kinetic word pops), written out as "<name>" times.
Output projects/<job>/graphics-plan.json in the schema of graphics-plan/SKILL.md.

Usage: python .claude/skills/graphics-plan/plan-from-words.py <job>
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
LEAD_S, HOLD_S = 0.10, 0.40


MIN_GAP_S, MIN_ON_S = 0.3, 1.5  # graphics-qa.py / default-overlay-style.md


def tidy(out, total):
    """One graphic on screen at a time, without hand-tuning word numbers: a graphic ends MIN_GAP_S before the next
    one on its anchor, never runs under a full-frame scene (it starts after the scene, or ends before it), and never
    past the end of the cut. A graphic that would drop under MIN_ON_S is left alone for graphics-qa.py to flag."""
    scenes = [(g["start"], g["end"]) for g in out if g["move"] == "scene"]
    for g in out:
        if g["move"] in ("scene", "captions"):  # these end at the cut too (short-015 closed on a scene: QA 'outside cut')
            g["end"] = round(min(g["end"], total), 3)
            continue
        for a, b in scenes:
            if g["start"] < b and a < g["end"]:
                if g["start"] >= a:
                    g["start"] = round(b + 0.05, 3)  # it begins under the scene: start as the scene leaves
                else:
                    g["end"] = round(min(g["end"], a), 3)  # it would run into the scene: end as the scene arrives
        g["end"] = round(min(g["end"], total), 3)
    by_anchor = {}
    for g in out:
        if g["move"] not in ("scene", "captions"):
            by_anchor.setdefault(g.get("anchor"), []).append(g)
    for gs in by_anchor.values():
        gs.sort(key=lambda g: g["start"])
        for a, b in zip(gs, gs[1:]):
            if b["start"] - a["end"] < MIN_GAP_S and b["start"] - MIN_GAP_S - a["start"] >= MIN_ON_S:
                a["end"] = round(b["start"] - MIN_GAP_S - 0.01, 3)  # a hair under, so rounding never lands at 0.299
    for g in out:  # word pops stay inside the graphic
        for key in ("words", "items"):
            if g.get(key):
                g[key] = [min(max(t, g["start"]), g["end"] - 0.2) for t in g[key]]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = REPO / "projects" / sys.argv[1]
    words = json.loads((job / "transcript" / "words.json").read_text(encoding="utf-8-sig"))["words"]
    segs = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["segments"]
    src = json.loads((job / "graphics-plan.src.json").read_text(encoding="utf-8-sig"))

    def cut_time(t):
        acc = 0.0
        for s in segs:
            if s["in"] <= t <= s["out"]:
                return acc + (t - s["in"])
            acc += s["out"] - s["in"]
        return None

    def word_time(i, edge):
        t = cut_time(words[i][edge])
        if t is None and edge == "end":  # a sentence-final word stretched over the pause after it: end at its cut
            s = next((s for s in segs if s["in"] <= words[i]["start"] <= s["out"]), None)
            t = cut_time(s["out"]) if s else None
        if t is None:
            sys.exit(f"word {i} '{words[i]['word']}' is not in the cut; pick a kept word")
        return t

    out = []
    for g in src["graphics"]:
        g = dict(g)
        g["start"] = round(max(0.0, word_time(g.pop("from"), "start") - LEAD_S), 3)
        if "start_s" in g:  # cut seconds, e.g. 0 for a scene that opens the video on its first frame (short-010)
            g["start"] = g.pop("start_s")
        g["end"] = round(word_time(g.pop("to"), "end") + HOLD_S, 3)
        for key in [k for k in g if k.endswith("_at")]:  # items_at -> items, words_at -> words
            g[key[:-3]] = [round(max(g["start"], word_time(i, "start") - LEAD_S), 3) for i in g.pop(key)]
        out.append(g)
    tidy(out, sum(s["out"] - s["in"] for s in segs))
    plan = {"job": job.name, "format": src.get("format", "long-form"), "graphics": out}
    if src.get("canvas"):  # an explicit canvas size (kinetic.py canvas)
        plan["canvas"] = src["canvas"]
    if src.get("theme"):  # a client look (kinetic.py theme_css)
        plan["theme"] = src["theme"]
    (job / "graphics-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    for g in out:
        print(f"{g['id']:4} {g['start']:7.2f}-{g['end']:7.2f}  {g['move']:9} {g.get('label', '')} {g.get('text', '')}")


if __name__ == "__main__":
    main()
