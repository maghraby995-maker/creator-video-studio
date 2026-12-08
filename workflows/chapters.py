"""YouTube chapters from the final cut: word-anchored titles -> timestamps on the edited timeline.

Reads projects/<job>/chapters.src.json:
  {"chapters": [{"word": 0, "title": "..."}, {"word": 212, "title": "..."}]}
`word` is the [i] number printed by `build-cuts.py <job> words` (0-based, raw timeline).
Maps each word through transcript/cuts.json to the edited timeline (shifted by intro/intro.mp4's length when preview.py
prepends one, long-02; the first chapter then covers the intro), checks YouTube's rules
(first at 0:00, at least 3, each at least 10 s), and writes transcript/chapters.txt.

Usage: python workflows/chapters.py <job>
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MIN_CHAPTERS, MIN_LEN = 3, 10.0


def stamp(t):
    t = int(t)
    h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def to_edit_time(raw_t, segs):
    """Raw-timeline seconds -> edited-timeline seconds, or None if that moment was cut."""
    acc = 0.0
    for seg in segs:
        if seg["in"] <= raw_t < seg["out"]:
            return acc + raw_t - seg["in"]
        acc += seg["out"] - seg["in"]
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = REPO / "projects" / sys.argv[1]
    words = json.loads((job / "transcript" / "words.json").read_text(encoding="utf-8-sig"))["words"]
    segs = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["segments"]
    src = json.loads((job / "chapters.src.json").read_text(encoding="utf-8-sig"))["chapters"]
    intro = job / "intro" / "intro.mp4"
    off = 0.0
    if intro.exists():  # preview.py prepends it, so the talk starts this late in the final
        import subprocess
        off = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                    "-of", "csv=p=0", str(intro)], capture_output=True, text=True, check=True).stdout.strip())
    total = sum(s["out"] - s["in"] for s in segs) + off

    rows, errors = [], []
    for i, ch in enumerate(src):
        if i == 0:
            rows.append((0.0, ch["title"]))
            continue
        t = to_edit_time(words[ch["word"]]["start"], segs)
        if t is None:
            errors.append(f"word {ch['word']} ({words[ch['word']]['word']}) was cut from the edit")
            continue
        rows.append((t + off, ch["title"]))

    rows.sort()
    if len(rows) < MIN_CHAPTERS:
        errors.append(f"{len(rows)} chapters, YouTube needs at least {MIN_CHAPTERS}")
    for (a, ta), (b, _) in zip(rows, rows[1:] + [(total, "end")]):
        if b - a < MIN_LEN:
            errors.append(f"'{ta}' is {b - a:.1f}s long, YouTube needs at least {MIN_LEN:.0f}s")

    for e in errors:
        print("ERROR", e)
    if errors:
        sys.exit(1)
    text = "\n".join(f"{stamp(t)} {title}" for t, title in rows)
    (job / "transcript" / "chapters.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\n{len(rows)} chapters over {stamp(total)} -> transcript/chapters.txt")


if __name__ == "__main__":
    main()
