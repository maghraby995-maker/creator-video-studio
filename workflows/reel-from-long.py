"""clipper for a screen-work long video: a 9:16 reel job from word ranges of the long job, without copying the 4K raw
or transcribing again (long-03).

  python workflows/reel-from-long.py <long job> <reel job> <spec.json>

spec.json:
  {"ranges": [[191, 357]],                 # long-job word indices (words.json), kept in this order
   "hook": [[1199, 1210]],                 # optional: ranges played first (a hook from later in the talk)
   "undrop": [1579],                       # optional: long-job drops kept here
   "spell": {"252": "قناة"},               # optional: caption spelling by word index ("" hides a word)
   "title": "...", "why": "..."}

Writes projects/<reel>/: RUN.md (short-form, presets/tiktok/screen-pip/), transcript/ (the long job's Raw.json,
words.json with the caption spelling fixes in spec "spell", retime.json, drops.json = the long job's drops + everything
outside the ranges, its cut_s, max_pause 0.30), cuts.json built by build-cuts.py against the long job's raw
("source": "../<long>/raw/Raw.mp4", so preview.py takes its polished audio), and pip.src.json: the long job's
screen (built, or hybrid as long-06, through its own pip.src.json) mapped segment by segment ("screen_map"), the face full-frame for the first sentence and the last ~4 s and
over the screen in between, the face track from the long job (camera/faces-pip.json, scaled to the 4K decode).
Then: graphics-plan.src.json by hand, plan-from-words, pip.py, kinetic.py, sfx-plan, qa, preview --width 1080.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def load(p, d=None):
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else d


def cut_time(segs, t):
    acc = 0.0
    for s in segs:
        if s["in"] <= t <= s["out"]:
            return acc + t - s["in"]
        acc += s["out"] - s["in"]
    return None


def main():
    sys.path.insert(0, str(REPO / "workflows"))
    from inbox import job_dir                      # the long job may already be in projects/_archive/long/
    long_job, reel = job_dir(sys.argv[1]), sys.argv[2]
    spec = load(Path(sys.argv[3]))
    job = REPO / "projects" / reel
    (job / "transcript").mkdir(parents=True, exist_ok=True)
    (job / "camera").mkdir(exist_ok=True)
    lt = long_job / "transcript"
    words = load(lt / "words.json")
    for i, text in spec.get("spell", {}).items():  # caption spelling (Latin -> Arabic letters, dialect)
        words["words"][int(i)]["word"] = text
    (job / "transcript" / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in ("Raw.json", "retime.json"):
        if (lt / f).exists():
            (job / "transcript" / f).write_bytes((lt / f).read_bytes())
    n = len(words["words"])
    order = spec.get("hook", []) + spec["ranges"]
    keep = set()
    for a, b in order:
        keep.update(range(a, b + 1))
    ld = load(lt / "drops.json", {})
    undrop = set(spec.get("undrop", []))  # a long-job drop this reel keeps (a repeat that reads as emphasis here)
    drops = [d for d in ld.get("drops", []) if any(a <= d["from"] <= b for a, b in order)
             and not undrop & set(range(d["from"], d["to"] + 1))]
    out, run = [], None
    for i in range(n):
        if i not in keep:
            run = [i, i] if run is None else [run[0], i]
        elif run:
            out.append(run)
            run = None
    if run:
        out.append(run)
    drops += [{"from": a, "to": b, "why": "outside this reel"} for a, b in out]
    lo, hi = min(words["words"][a]["start"] for a, _ in order), max(words["words"][b]["end"] for _, b in order)
    cut_s = [c for c in ld.get("cut_s", []) if lo <= c["from_s"] <= hi]
    (job / "transcript" / "drops.json").write_text(json.dumps({"drops": sorted(drops, key=lambda d: d["from"]), "keep": [],
                                                              "cut_s": cut_s, "max_pause": 0.30}, ensure_ascii=False, indent=1),
                                                  encoding="utf-8")
    rel = lambda p: os.path.relpath(long_job / p, job).replace("\\", "/")
    src = rel("raw/Raw.mp4")
    (job / "transcript" / "cuts.json").write_text(json.dumps({"source": src, "fps": 30, "segments": []}), encoding="utf-8")
    subprocess.run([sys.executable, str(REPO / ".claude/skills/rough-cut/build-cuts.py"), reel, "cuts"], check=True)
    cuts = load(job / "transcript" / "cuts.json")
    segs = cuts["segments"]
    if spec.get("hook"):  # the hook's segments play first
        h0, h1 = words["words"][spec["hook"][0][0]]["start"] - 0.5, words["words"][spec["hook"][-1][1]]["end"] + 0.5
        first = [s for s in segs if h0 <= s["in"] and s["out"] <= h1]
        segs = first + [s for s in segs if s not in first]
        cuts["segments"] = segs
        (job / "transcript" / "cuts.json").write_text(json.dumps(cuts, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(s["out"] - s["in"] for s in segs)
    # the long job's screen, segment by segment, through its own pip.src.json mapping (a built screen on the cut
    # timeline, long-03/05; or a hybrid of the real recording at raw t + offset and built stretches, long-06)
    lsegs = load(lt / "cuts.json")["segments"]
    lspec = load(long_job / "pip.src.json", {})

    def long_screen(lc, raw_t):
        for m in lspec.get("screen_map", []):
            if m["cut_from"] <= lc < m["cut_to"]:
                return m["screen_from"] + lc - m["cut_from"]
        return raw_t + lspec.get("screen_offset_s", 0.0)
    smap, acc = [], 0.0
    for s in segs:
        lc = cut_time(lsegs, s["in"] + 0.01)
        smap.append({"cut_from": round(acc, 3), "cut_to": round(acc + s["out"] - s["in"], 3),
                     "screen_from": round(long_screen(lc or 0.0, s["in"] + 0.01) - 0.01, 3)})
        acc += s["out"] - s["in"]
    # looks: face for the first sentence (~3-6 s), split, face for the close
    acc, first_end = 0.0, None
    for s in segs:
        acc += s["out"] - s["in"]
        if acc >= 3.0 and first_end is None:
            first_end = acc
    split_at = round(min(first_end or 4.0, 6.0), 2)
    looks = [{"at": 0, "look": "face"}, {"at": split_at, "look": "split", "move": "morph"},
             {"at": round(max(split_at + 10, total - 4.0), 2), "look": "face", "move": "morph"}]
    # the 4K decode follows the long raw's displayed orientation: long-03/04 were upright phones (2160x3840),
    # long-05 a landscape camera (3840x2160); a portrait decode of a landscape raw put the face off-frame
    import re
    m = re.search(r"\*\*format:\*\*[^(]*\((\d+)x(\d+) as displayed", (long_job / "RUN.md").read_text(encoding="utf-8-sig"))
    landscape = bool(m) and int(m.group(1)) > int(m.group(2))
    pip = {"screen": rel(lspec.get("screen", "screen/Screen.raw.mp4")), "screen_map": smap, "looks": looks,
           "face": {"decode": [3840, 2160] if landscape else [2160, 3840], "head_frac": 0.3},
           "_why": f"reel from {long_job.name} (workflows/reel-from-long.py): its screen, mapped per segment"}
    (job / "pip.src.json").write_text(json.dumps(pip, ensure_ascii=False, indent=1), encoding="utf-8")
    lf = load(long_job / "camera" / "faces-pip.json")
    if lf:  # the long job's track is in its own decode (1920x1080 or 1080x1920): x2 to the 4K decode
        lf["track"] = [[r[0]] + [v * 2 for v in r[1:]] for r in lf["track"]]
        (job / "camera" / "faces-pip.json").write_text(json.dumps(lf), encoding="utf-8")
    tpl = (REPO / "projects" / "_template" / "RUN.md").read_text(encoding="utf-8")
    head = (f"# RUN: {reel}\n\nRead this file first. It is the state file for this job.\n\n"
            f"- **platforms:** tiktok, shorts, instagram, facebook\n"
            f"- **raw:** {src} (the long job's raw, not copied; word ranges {order})\n"
            f"- **format:** short-form (9:16 reel from {long_job.name}, {total:.1f} s)\n"
            f"- **preset:** presets/tiktok/screen-pip/\n- **lane:** resolve (free: ffmpeg render)\n- **stage:** 1-edit\n\n")
    body = tpl[tpl.find("## Autopilot gates"):] if "## Autopilot gates" in tpl else ""
    if not (job / "RUN.md").exists():
        (job / "RUN.md").write_text(head + body + f"\n## Source\n\n- {spec.get('title', '')}: {spec.get('why', '')}\n",
                                    encoding="utf-8")
    print(f"{reel}: {len(segs)} segments, {total:.1f} s, split at {split_at} s")


if __name__ == "__main__":
    main()
