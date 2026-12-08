"""Plan SFX cues from the graphics AS PLACED. Universal; the lane places the result.

Reads graphics-plan.json and the job preset's sfx.json. Writes sfx-plan.json with
a hash of the graphics plan, so graphics-qa.py can flag a stale SFX plan after a
graphic moves. Captions are silent. Unknown moves use the preset's fallback.

Usage: python workflows/sfx-plan.py projects/<job>
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TRACKS = (2, 3, 4)


def job_preset(job):
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    m = re.search(r"\*\*preset:\*\*\s*(presets/[^\s|]+)", run)
    return REPO / (m.group(1) if m else "presets/youtube/default/")


def sfx_config(preset):
    for cand in (preset / "sfx.json", REPO / "presets/youtube/default/sfx.json"):
        if cand.exists():
            return json.loads(cand.read_text(encoding="utf-8-sig"))
    sys.exit("No sfx.json found")


def duration(name):
    f = REPO / "assets" / "sfx" / name
    if not f.exists():
        return 1.0
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 1.0


def plan_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    gp_path = job / "graphics-plan.json"
    plan = json.loads(gp_path.read_text(encoding="utf-8-sig"))
    cfg = sfx_config(job_preset(job))
    lead, level = cfg.get("lead_s", 0.05), cfg.get("level_db", -22)
    out_lead = cfg.get("out_lead_s", lead)

    raw_cues, missing = [], set()
    for g in plan["graphics"]:
        if g["move"] == "captions":
            continue
        sounds = dict(cfg["map"].get(g["move"]) or cfg.get("fallback", {}))
        sounds.update(g.get("sfx", {}))  # per graphic: a sound swapped, or null to leave it out (short-08's hook)
        sounds = {k: v for k, v in sounds.items() if v}
        lvl = g.get("sfx_level_db", level)  # per graphic: quieter pops when they land under the first words
        if "in" in sounds:
            raw_cues.append((g["start"] - lead, sounds["in"], g["id"], lvl))
        if "out" in sounds:
            raw_cues.append((g["end"] - out_lead, sounds["out"], g["id"], lvl))
        for t in g.get("items", []):
            if "item" in sounds:
                raw_cues.append((t - lead, sounds["item"], g["id"], lvl))
        for t in g.get("clicks_s", []):  # subscribe: the cursor's clicks, seconds from the graphic's start
            if "click" in sounds:
                raw_cues.append((g["start"] + t - 0.01, sounds["click"], g["id"], lvl))
        if sounds.get("in") and not (REPO / "assets" / "sfx").joinpath(sounds["in"]).is_file():
            missing.add(sounds.get("in", "?"))

    track_free = {t: -1e9 for t in TRACKS}
    cues = []
    for t, name, gid, lvl in sorted(raw_cues):
        t = max(0.0, t)
        track = min(TRACKS, key=lambda k: (track_free[k] > t, track_free[k]))
        if track_free[track] > t:
            print(f"warn: 4+ overlapping sounds at {t:.2f}s; stacking on A{track}")
        track_free[track] = t + duration(name)
        cues.append({"t": round(t, 3), "file": name, "track": track, "level_db": lvl, "graphic": gid})

    out = {"graphics_plan_hash": plan_hash(gp_path), "cues": cues}
    (job / "sfx-plan.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"{len(cues)} cues -> {job / 'sfx-plan.json'}")
    if missing - {"", "?"}:
        print(f"warn: not in assets/sfx: {sorted(missing)}")


if __name__ == "__main__":
    main()
