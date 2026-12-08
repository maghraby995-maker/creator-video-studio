"""Cold-open hook for a podcast job: one or more word ranges of the CUT, played before the episode (podcast-*, 2026-12-05).

Takes the picture from camera/base.mp4 (workflows/podcast.py) and the sound from the polished audio laid on the cut
timeline, joins the ranges with short fades and writes intro/intro.mp4, which preview.py prepends.

  python workflows/podcast-hook.py projects/<job> 139-150 [366-376 ...]     # word indices from words.json, inclusive
"""
import json
import subprocess
import sys
from pathlib import Path

PAD_IN, PAD_OUT = 0.06, 0.08


def main():
    job = Path(sys.argv[1])
    ranges = [tuple(int(v) for v in r.split("-")) for r in sys.argv[2:]]
    w = json.loads((job / "transcript" / "words.json").read_text(encoding="utf-8-sig"))
    w = w["words"] if isinstance(w, dict) else w
    segs = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["segments"]
    m, acc = [], 0.0
    for s in segs:
        m.append((s["in"], s["out"], acc))
        acc += s["out"] - s["in"]

    def cut_t(t):
        for a, b, c in m:
            if a - 0.3 <= t <= b + 0.3:
                return c + min(max(t, a), b) - a
        sys.exit(f"raw {t:.2f} s is cut out: pick words that are kept")

    raw = job / json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["source"]
    pol = raw.with_name(raw.stem + ".polished" + raw.suffix)
    cut_audio = job / "camera" / "cut-audio.wav"
    parts = "".join(f"[0:a]atrim={s['in']}:{s['out']},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                    f"afade=t=out:st={s['out'] - s['in'] - 0.01:.3f}:d=0.01[a{i}];" for i, s in enumerate(segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pol if pol.exists() else raw), "-filter_complex",
                    parts + "".join(f"[a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[o]",
                    "-map", "[o]", "-ar", "48000", str(cut_audio)], check=True)
    fg, cat = [], ""
    for i, (a, b) in enumerate(ranges):
        t0, t1 = cut_t(w[a]["start"]) - PAD_IN, cut_t(w[b]["end"]) + PAD_OUT
        d = t1 - t0
        fg.append(f"[0:v]trim={t0:.3f}:{t1:.3f},setpts=PTS-STARTPTS[v{i}]")
        fg.append(f"[1:a]atrim={t0:.3f}:{t1:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,"
                  f"afade=t=out:st={d - 0.08:.3f}:d=0.08[x{i}]")
        cat += f"[v{i}][x{i}]"
        print(f"hook {a}-{b}: cut {t0:.2f}-{t1:.2f} ({d:.1f} s)")
    fg.append(f"{cat}concat=n={len(ranges)}:v=1:a=1[v][a]")
    (job / "intro").mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(job / "camera" / "base.mp4"), "-i", str(cut_audio),
                    "-filter_complex", ";".join(fg), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "12",
                    "-preset", "medium", "-r", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                    str(job / "intro" / "intro.mp4")], check=True)
    print(f"hook -> {job / 'intro' / 'intro.mp4'}")


if __name__ == "__main__":
    main()
