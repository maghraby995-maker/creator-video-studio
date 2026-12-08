"""The 4:5 cut of a finished podcast job, for Instagram and Facebook (the creator, 2026-12-06: «نسخة طولي 4:5»).

Makes a sister job projects/<job>-4x5 from projects/<job>: the raws are hard links (no extra space), the transcript, cuts,
face scan, speaker fixes and cards are copies, and only the shape changes: the camera reframes the 4K at the 4:5 window
(a wide becomes a split, guest above host: workflows/podcast.py), the cards are drawn on a 4:5 canvas, and the video sits
in presets/brand/<client>/frame-4x5.png. Then run the usual chain in the new job:

  python workflows/podcast-4x5.py podcast-ep2
  J=podcast-ep2-4x5; plan-from-words.py $J; kinetic.py $J; podcast.py projects/$J; podcast-hook.py projects/$J <same ranges>;
  sfx-plan.py; graphics-qa.py; preview.py projects/$J --final --width 1440      # 1440x1800
"""
import json
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FRAME = {"png": "presets/brand/<client>/frame-4x5.png", "box": [36, 36, 1008, 1178], "canvas": [1080, 1350],
         "promo": "presets/brand/<client>/promo/promo-4x5.mp4"}   # hook -> promo -> episode -> promo (preview.py)
WIDTH = 1440                                   # the render width: 1440x1800, Instagram scales it to 1080x1350
SC = WIDTH / FRAME["canvas"][0]
BASE = [round(FRAME["box"][2] * SC) // 2 * 2, round(FRAME["box"][3] * SC) // 2 * 2]   # the camera's size = the window
CARDS = [1200, round(1200 * BASE[1] / BASE[0])]                                      # the cards' canvas, same aspect


def main():
    src = REPO / "projects" / sys.argv[1]
    dst = REPO / "projects" / (src.name + "-4x5")
    for d in ("raw", "transcript", "camera"):
        (dst / d).mkdir(parents=True, exist_ok=True)
    for f in list((src / "raw").glob("*.mp4")) + list((src / "raw").glob("*.denoised.wav")):
        t = dst / "raw" / f.name               # always relink: a re-baked polished/denoised file is a new file
        if t.exists():
            t.unlink()
        os.link(f, t)
    for f in ("cuts.json", "words.json", "drops.json"):
        if (src / "transcript" / f).exists():
            shutil.copy2(src / "transcript" / f, dst / "transcript" / f)
    shutil.copy2(src / "camera" / "faces.json", dst / "camera" / "faces.json")
    run = (src / "RUN.md").read_text(encoding="utf-8-sig")
    (dst / "RUN.md").write_text(run.replace(f"# RUN: {src.name}", f"# RUN: {dst.name}", 1)
                                + f"\n## 4:5 cut\n- Sister of {src.name} (workflows/podcast-4x5.py): same cut, cards and"
                                  " speakers; 4:5 framing for Instagram and Facebook.\n", encoding="utf-8")
    ps = json.loads((src / "podcast.src.json").read_text(encoding="utf-8-sig"))
    ps["size"] = BASE
    (dst / "podcast.src.json").write_text(json.dumps(ps, ensure_ascii=False), encoding="utf-8")
    gs = json.loads((src / "graphics-plan.src.json").read_text(encoding="utf-8-sig"))
    gs["canvas"] = CARDS
    gs.setdefault("theme", {})["extra"] = f".low-left{{top:{round(CARDS[1] * 0.79)}px}}"   # low on the chest, under the face
    (dst / "graphics-plan.src.json").write_text(json.dumps(gs, ensure_ascii=False, indent=1), encoding="utf-8")
    (dst / "frame.json").write_text(json.dumps(FRAME), encoding="utf-8")
    print(f"{dst.name}: camera {BASE[0]}x{BASE[1]}, cards {CARDS[0]}x{CARDS[1]}, render --width {WIDTH}")


if __name__ == "__main__":
    main()
