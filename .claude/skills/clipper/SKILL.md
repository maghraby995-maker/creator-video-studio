---
name: clipper
description: Second entry point. Turn a finished long-form final into 9:16 clips. Each clip is a standard job folder that re-enters the pipeline at step 01.
---

# clipper

1. Read `projects/<job>/transcript/words.json` and pick 20 to 60 s moments that stand alone: a hook in the first 2 s and a complete thought.
2. For each clip, create `projects/<job>-clip-NN/raw/` and write a 9:16 crop from `outputs/<job>.final.mp4`. Centre the crop on the speaker: read the face position off a contact sheet of the final (`ffmpeg -i <final> -vf fps=0.5,scale=480:-1,tile=6x4`), and follow it if they move.
3. Each clip then re-enters at 01 as short-form. clipper is the only tool that may write a `.final.mp4` directly, and it does so only when the user asks for clips without the full pipeline.

## Reels from a screen-work long video (long-02, 2026-10-09)

When the long video is the screen + face layout (`presets/youtube/screen-pip/`), don't crop the final: rebuild each reel
from the sources in 9:16 with `presets/tiktok/screen-pip/` (the face full-frame for the hook and the close, the face over
the screen in between).
1. Pick 40-55 s: a hook line (it may come from later in the talk: move its segments first in `cuts.json` by hand;
   `pip.py` seeks back), then one idea, ending on a sentence end.
2. Cut the 4K talk range and the screen range 2.0 s later (the long video's screen sync) into a new job with
   `inbox.py intake`; set RUN.md to short-form and the preset above. Derive `transcript/Raw.json` from the long one
   (shift the times), denoise, then `build-cuts.py` (it reads pauses on the denoised track) and check every edge.
3. `pip.src.json`: `looks` (face / split, `morph`) by cut time, focus zooms only where the screen is still for the whole
   zoom (a page that scrolls mid-zoom shows the wrong thing). Captions with `y_spans` (0.5 in split). Callouts via
   `pip.py --where` at their mid-time.
4. Render as a short (`preview.py --width 1080`), 2 covers (`thumbnail.py`, a 9:16 crop of the screen behind the 3D
   character), copy per platform.

When the long job's screen was built (long-03, `workflows/screen-build.py`) and its talk is a portrait phone raw, use
`workflows/reel-from-long.py` (runbook → "Reels from it"): the reel reads the long job's raw and screen in place.
