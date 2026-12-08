# workflows/: tools that are true on every lane and every format

| Tool | Status | Purpose |
|------|--------|---------|
| `audio-polish.py` | built | step 3 on every lane: bakes the voice chain (from voice-gain.py) into `raw/<name>.polished.<ext>`, re-aligned to 0.0 ms against the raw |
| `music-bed.py` | built | opt-in music pass: the song trimmed to its onset, flat at the preset level, faded over the cut's last 2 s → `audio/<song>.bed.wav`; preview.py mixes it |
| `voice-gain.py` | built | measures kept speech and prints the step-3 gain and limiter filter |
| `sfx-plan.py` | built | turns the graphics as placed into SFX cues on A2–A4, with a staleness hash |
| `graphics-qa.py` | built | the step-5 deterministic gate |
| `inbox.py` | built | autopilot ledger: new raws in projects/Shot → job folders, stage tracking, next publish slot |
| `carousel.py` | built | loop station 2: carousel slides (1080x1350) from a JSON spec, one page structure per slide (cover, point, window, file, before-after, versus, rows, ledger) in the house look; `carousel-example.json` shows every type |
| `thumbnail.py` | built | loop station 2 fallback: thumbnails and 9:16 covers from a frame + text spec, in the house font and colours |
| `intro.py` | built | an intro filmed as its own raw → `intro/intro.mp4`; `preview.py` prepends it. No-speech b-roll (speed ramps, flashes, tint, SFX, a kinetic title), or a talking intro (`"audio": "polish"`, 16:9 on long-form, a `push` into the monitor to hand off to the screen, long-02) |
| `pip.py` | built | long-form screen work (`presets/youtube/screen-pip/`): the screen recording in a window on the violet stage, the face in a box that changes look every minute, focus zooms on the screen, the scene whips → `camera/base.mp4` |
| `screen-build.py` | built | no usable screen recording (long-03): builds the screen for `pip.py` on the cut timeline from real pages (eased scrolls) and explainer animations (`screen-anim.html`, the house look) timed to the spoken words → `screen/Screen.raw.mp4` |
| `reel-from-long.py` | built | clipper for a screen-work long video (long-03): a 9:16 reel job from word ranges of the long job, reusing its raw, transcript, polished audio, built screen and face track |
| `declip.py` | built | redraws clipped tops of a hot recording as cubic domes → `<media>.declipped.wav` (unused on long-03: the crackle was RNNoise, archive#rnnoise-crackle) |
| `intro3d.py` | built | the series open in 3D (CSS 3D in Edge: a spinning coin, the extruded title counting to the goal, the day card flipping, the days bar) → `intro/intro3d.mp4`; sound it with `intro.py` |
| `site-broll.py` | built | site B-roll (short-012): a smooth phone-size scroll of a web page → `broll/<name>.mp4`, played in a `scene` kind `site` |
| `chapters.py` | built | loop station 3: word-anchored chapter titles → YouTube timestamps on the final cut, rule-checked |
| `face-frame.py` | planned | face box per frame (for graphic-over-face checks and clipper crops) |
| `chin-line.py` | planned | the lowest safe line for lower-thirds |
| `hand-track.py` | planned | hand positions for callouts |
| `behind-text.py` | planned | subject matte for text-behind-subject |
| `bake-emoji.py` | planned | emoji rendered to alpha PNG |
| `window-grab.sh` | planned | screen capture of an app window |
