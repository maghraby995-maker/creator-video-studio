# Autopilot runbook: the exact commands, short-form

The command-by-command version of `SKILL.md`, as run on short-02 to short-05 (2026-10-03 to 10-06). `SKILL.md` holds the stages and gates; each rule's home is linked. Run from the repo root in Git Bash, with this prefix on every command:

```bash
cd {{STUDIO_ROOT_BASH}} && export PATH="$PATH:$LOCALAPPDATA/Microsoft/WinGet/Links" && export PYTHONIOENCODING=utf-8
```

Long renders (WhisperX, `camera.py`, `kinetic.py`) go in the background with `run_in_background`. Run the camera layer and the graphics in parallel. Tell the creator one line per step, in Egyptian Arabic.

## 0 · Intake

The creator usually says "في فيديو في فولدر short-NN". The raw sits in `projects/Shot/` (or `projects/Short-NN/`). Finished jobs live in `projects/_archive/<kind>/`; `inbox.py` finds them there by name. Windows paths are case-insensitive, so the job name is lower-case `short-NN`.

```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,start_time,duration:stream_side_data=rotation:format=duration "projects/Short-NN/<file>.mp4"
python workflows/inbox.py intake "{{STUDIO_ROOT}}/projects/Short-NN/<file>.mp4" short-NN
sed -i 's/^- \*\*stage:\*\* 1-edit | .*/- **stage:** 1-edit/' projects/Short-NN/RUN.md
ffmpeg -v error -y -i projects/Short-NN/raw/Raw.mp4 -vf "fps=1/10,scale=180:-1,tile=9x2" -frames:v 1 <scratchpad>/sheet.jpg
```

Then look at the sheet and pick the mode:
- **Face**: the creator on camera. Measure the face luma with YuNet (`assets/models/face_detection_yunet_2023mar.onnx`).
  - Backlit, face median luma under ~60 (short-02): relight on, the preset default.
  - Already lit well, ~90 under accent light (short-05): `camera.src.json` → `"relight": false`.
  - Under the accent room light, relight stays off even at ~60: on short-020 (luma 61, seated at the desk) it burned the picture («الفيديو اتحرق»). Only a real backlight (a bright window behind) gets relight.
- **Screen**: a phone filming the monitor, no face (short-03, short-04): `"mode": "screen"`. Every non-scene graphic is anchored `bottom`.

### Two raws: an intro b-roll plus the talk (short-06)

The creator may drop a second file: a no-speech intro (walking in, lights switching on, the empty chair) and the talk.
Ask nothing; the talk is the job's raw, the intro is built on its own and prepended.

```bash
python workflows/inbox.py intake "G:/.../projects/Short-NN/<talk>.mp4" short-NN
mkdir -p projects/Short-NN/intro && cp projects/Short-NN/<intro>.mp4 projects/Short-NN/intro/Intro.raw.mp4   # copy, never move
```

1. Find the beats from per-frame luma and a accent measure ((R+B)/2 − G): the light switching on, a second light,
   the accent light, the camera's own whips, and the steadiest stretch of the final framing (it should match the talk's).
2. Write `intro/intro.json` (schema in `workflows/intro.py`): 1x on each beat, 4–6x ramps between, cut inside a
   camera whip to jump, hold ~1.5 s on the empty chair with a kinetic title ("اليوم N", said in the talk).
   Sound: mute the camera; `switch` on each light, `whoosh` on ramps, `boom` + accent tint on the accent light,
   `riser` into the cut, `hit-soft` on the cut ringing 1.2 s under the first words. Aim ~8 s.
3. `python workflows/intro.py projects/Short-NN`, then look at a 3 fps sheet. `preview.py` prepends it from here on.

### An intro from the creator's slides (short-011)

When the creator sends slide images for the intro ("ودي صور هتساعدك في الانترو اعمل بيها انيميشن حلو"), redraw them, don't paste them:
copy them to `intro/slides/`, write `intro/slides.json` (kinds `title`, `flow`, `steps`; their text with Latin words in Arabic letters, `|` for
the slide's line breaks, ~2-2.3 s a slide), `python workflows/intro-slides.py projects/Short-NN` (~3 min), look at a frame of each slide, then
`intro/intro.json` with `"source": "intro/intro-slides.mp4"` and SFX on the beats it prints, and `python workflows/intro.py projects/Short-NN`.

### The 3D series open (short-07)

When the creator asks for a 3D intro, or there is no b-roll intro: `intro/intro3d.json` = `{"day": N, "of": 60, "goal": 10000}`
(N as said in the talk), `python workflows/intro3d.py projects/Short-NN` (~2.5 min, motion-blurred frames), then
`intro/intro.json` with `"source": "intro/intro3d.mp4"`, one piece 0-3.4 s and SFX on the beats it prints, and
`python workflows/intro.py projects/Short-NN`. Cut the greeting in the talk so it opens on "النهارده اليوم N".

## 1 · Transcript

One WhisperX pass with the dialect hint. A plain pass drops every English word and can turn whole stretches into formal Arabic.

```bash
cd projects/Short-NN && python -m whisperx raw/Raw.mp4 --model large-v3 --device cuda --compute_type int8 --batch_size 8 \
  --output_format json --output_dir transcript --language ar \
  --initial_prompt "كلام باللهجة المصرية العامية مش فصحى، عن موضوع القناة. النهارده، بعمل، سكيل، ريسيرش، كلود، إتسي، جامرود، شوبيفاي، كانفا، فولو، كومنت، أبديت."
python .claude/skills/rough-cut/build-cuts.py short-NN words
```

Check what WhisperX skips. It's silent about it, and these all happened:
- **Before the first word:** look at it on a contact sheet. It's a hook (keep it) or thinking or walking in (cut it).
- **After the last word:** if the speech runs on, re-transcribe the tail alone with a dialect prompt and merge it in. short-03's tail came back as "فاااا…".
- **Inside a stretched word:** `build-cuts.py words` lists every word of 1 s or more. Transcribe each span alone, split at its pauses. On short-06 'اللي' (1.3 s) hid a whole repeated phrase that the creator caught at review; fix it with `retime.json` + `cut_s`.
- **Speech with no words on it:** a stretch of 1 s or more where the RMS level is speech but no word is timed. Transcribe that clip alone. On short-05 it was a false start.

English terms become Arabic letters through `transcript-corrections.json`. Add new terms there, one word per key.

## 2 · Cut ([rough-cut](../rough-cut/SKILL.md), archive#cut-edges)

1. Write `transcript/drops.json`. The drops are restarts, abandoned thoughts, repeats of a whole point, and unclear phrases.
   - **Every drop starts and ends at a pause.** Before writing a drop, trace the 10 ms RMS level at both edges (`rms_windows` in build-cuts.py). An edge with no quiet run under the room tone + 6 dB clips a word, and the creator hears it.
   - **Fillers and self-corrections inside a sentence stay.** "يعني" and "من أول يوم… أو تاني يوم" stay: cutting them out of continuous speech is what clipped words on short-03.
   - **A false start hidden inside a stretched word** is cut by time: `"cut_s": [{"from_s", "to_s", "why"}]`.
2. Run `build-cuts.py short-NN cuts`, then check every segment edge. The max level in the first and last 20 ms must be under the room tone + 10 dB. Any edge on sound is a defect.
3. Bake the audio: `python workflows/audio-polish.py short-NN`. It re-aligns itself to 0.0 ms against the raw.

## 3 · Plan

- **Captions:** write `transcript/captions/Raw.json` = words.json timing with text fixes: dialect spelling, hamza, garbled words. Flag the ones you're unsure of to the creator, never silently.
- **`graphics-plan.src.json`:**
  - List the scenes first, then the captions (`text_from` → the captions file over the whole raw), then the moves.
  - Scenes: 2–3 full-frame cutaways of 3–5 s each (`kind` title, counter or week; `items_at` after the title's `words_at`).
  - **Comments hook** (the creator: "خد كومنتات من البوست وخليها الهوك", short-08): a `scene` `kind` `comments` from word 0, `"whip_in": false`, `"sfx": {"in": "hit-soft.wav"}`, the comments in their own spelling (Latin words in Arabic letters, no emoji) with `items_at` ~0.5 s apart, ending as the face is needed. Facebook shows comments only signed in: ask for screenshots if no browser is signed in.
  - Between them, `glass-card`, `cascade`, `kinetic-title`, `sticker`: one every ~4–6 s. Anchor `top` in face mode, `bottom` in screen mode.
  - Every number on screen must be said in the video. On-screen text is Arabic letters only, in the brand colours.
- **Convert:** `python .claude/skills/graphics-plan/plan-from-words.py short-NN`. It tidies the result itself: a 0.3 s gap between moves, nothing under a scene, nothing past the end. Stretched last words end at their cut.
- **`camera.src.json`:**
  - Face mode: `punch_at` on word numbers inside long segments, about every 5–7 s; the jump cuts already toggle the punch. Punch only on the first word of a sentence (after a comma or a pause), never mid-phrase: a punch inside «اللي أنا | كنت» read as a bad cut to the creator (short-014, archive#punch-mid-phrase).
  - Screen mode: `focus` boxes `[x, y, w, h]` in 1080x1920 frame pixels, picked from gridded frames (`cv2` grid every 100 px) at the raw times of the spoken words. Split a focus where the phone pans.
- **Check:** `python workflows/camera.py projects/Short-NN --plan`.
- **Site B-roll** (the creator: "خد لقطات من الموقع", short-012): a `scene` `kind` `site` with `"video": "broll/<name>.mp4"` and a
  `label` on the words that name the page; convert, then record each clip at the scene's printed length:
  `python workflows/site-broll.py projects/Short-NN <url> <name> <scroll_px> <seconds>` (look at a sheet: it ends on what is said).
- **Circles on what's named on screen** (the creator, short-010: "متنساش تحط دواير او هايلايت في الاماكن الي بتكلم عليها"): in screen mode
  every thing the creator points at ("ده الفيديو أهو", "الليبشيت", "رسالتي") gets a `callout` (anchor `callout`, a `label`) with
  `"raw_t"` and `"raw_box"` read off a gridded RAW frame at that moment; after `camera.py`, run `python workflows/callouts.py projects/Short-NN`
  (it finds each box in `camera/base.mp4` and tracks it, so the loop stays on its target as the phone moves), then `kinetic.py`.
  Re-run `callouts.py` after any `plan-from-words.py` (it rewrites graphics-plan.json).

## 4 · Render, QA, preview

```bash
python -u workflows/camera.py projects/Short-NN > projects/Short-NN/camera/log.txt 2>&1     # background
python .claude/skills/graphics-build/kinetic.py short-NN 2>&1 | tail -25                     # background, in parallel
python workflows/sfx-plan.py projects/Short-NN && python workflows/graphics-qa.py projects/Short-NN   # must print GREEN
python workflows/preview.py projects/Short-NN --width 1080
```

1. Look at a 20-frame contact sheet of the preview before sending it:
   - nothing cut off at the frame edges
   - no graphic over the face or over the screen subject
   - scene titles fit
2. Measure the loudness: `ebur128` should read about −17 LUFS, peak ≤ −6.
3. Send the preview with SendUserFile.
   - **Over 30 MB, phones can't receive it.** Also send `Short-NN.preview.phone.mp4`: 1080 wide, two-pass x264 at 1500k video and 128k AAC. Say it's the lighter copy, and delete it after gate A.
4. Run `python workflows/inbox.py stage short-NN 2-review`.

## 5 · After gate A ("تمام", "export", "اعمله اكسبورت")

```bash
python workflows/preview.py projects/Short-NN --final --width 1080
"C:/Program Files/Git/bin/bash.exe" ./finalize.sh short-NN --apply
python workflows/inbox.py stage short-NN 3-package "gate A passed, final exported"
```

1. **Covers:** `visuals/thumbs.json` with 2 options (S1, S2), each a frame from `camera/base.mp4`.
   - **Since 2026-10-08 both options use the 3D character** (`presets/brand/default/thumbnail.md` → The 3D character):
     `"blur": 16` on the frame, `"character": {"pose", "x": 30, "y": 680, "h": 1260}`, two different poses that fit
     the story (short-07: `shocked` under «منتجات أطفال / بتتباع بكام؟»). The face/screen rules below are the fallback.
   - Face mode: pick a smile from a face contact sheet. Put the text where the frame is dark: `shade` `top`, or `bottom` when the face sits high.
   - Screen mode: use the strongest screen. Keep accent text off pink or accent backgrounds.
   - Text: 4 words max, one accent word, and a pill "يوم N". The title never repeats the cover text.
   - Render: `python workflows/thumbnail.py short-NN`, then check `thumbs-sheet.png`.
2. **Copy:** write `copy.json` for TikTok, Shorts, Instagram and Facebook, with the lengths from `presets/brand/default/copy.md`. Finish with the series tag from `presets/brand/default/copy.md`.
3. **Hand-off** (the creator publishes by hand):
   - Run `python workflows/inbox.py handoff short-NN`: `upload/` gets the final (a hard link), `cover-S1.png`/`cover-S2.png` and `copy.txt` built from copy.json. Don't write copy.txt by hand, and don't copy anything to Downloads.
   - For short-form it also builds `<job>.cover-first.mp4`: cover-S1 as the first 2 frames, so the platforms show the cover with no picking by hand. That's the file the creator uploads to TikTok, Instagram and Facebook (the creator, 2026-11-06). A new cover? Run handoff again and it rebuilds.
   - Paste every platform's title and caption in chat, inside code blocks.
   - Flag anything private on screen, such as file paths or tool names in a chat.
   - Run `python workflows/inbox.py stage short-NN done "handed off …"` and tick RUN.md.
4. When the creator says "نشرته", log it in RUN.md, write `publish.json`: `{"posts": [{"networks", "date", "by": "creator, by hand"}]}`, and run `python workflows/inbox.py archive short-NN --apply`.

## Long-form screen work: intro + talk + screen recording (long-02)

The creator drops three files in `projects/long-NN/`: `1` the intro (talking at the desk, ends turning to the computer),
`2` the talk (face, 4K), `3` the screen recording (OBS, no sound). Preset: `presets/youtube/screen-pip/` (the look,
the minute rhythm, the subscribe cadence). Copies, never moves:

```bash
python workflows/inbox.py intake "{{STUDIO_ROOT}}/projects/long-NN/2.mp4" long-NN
mkdir -p projects/long-NN/intro projects/long-NN/screen
cp projects/long-NN/1.mp4 projects/long-NN/intro/Intro.raw.mp4 && cp projects/long-NN/3.mp4 projects/long-NN/screen/Screen.raw.mp4
sed -i 's#^- \*\*preset:\*\* presets/youtube/default/#- **preset:** presets/youtube/screen-pip/#' projects/long-NN/RUN.md
```

0. **Listen for a fan or hum** under the voice (the pauses between words): if there is one, `python workflows/denoise.py projects/long-NN/raw/Raw.mp4` before the bake (LANES.md step 3).
1. **Transcribe** the talk (step 1 above) and the intro (`intro16k.wav` from the intro raw, same prompt). Cut the talk as usual (`max_pause` 0.45). The talk's audio is a hot, AGC'd camera track (speech only ~10 dB over the room): read edges on the polished track, not the raw.
2. **Sync the screen.** It has no sound, so find a moment the creator types or opens what they name ("نكتب هنا في إتسي كيدزي" → «kids» typed at screen 436.2 s, raw 434.2 s on long-02) and set `pip.src.json` → `"screen_offset_s"` (screen t = raw t + offset). Check a second named site.
3. **Intro:** `intro/intro.json` with the cleanest greeting take as `pieces` (cut before the creator turns away; a jump between takes gets `"zoom": 1.12`), `"audio": "polish"`, `"denoise": "rnnoise"` when a fan is audible, the house LUT as `grade`, a `push` into the accent light of the monitor over the last 1.3 s (`center` on a spot the turning body never covers), and glass cards (not bare text: the monitor is pink) anchored away from the face. `python workflows/intro.py projects/long-NN`, then a 10 fps sheet of the push.
4. **Plan:** `graphics-plan.src.json` with ~5 explanation moves a minute (`flow` for steps, `versus` for comparisons, `callout` with `pip.py --where` for things named on screen, `stat` for counts), a `scene` `chapter` divider at every new topic (2.5–4 s, numbered), a `subscribe` about every 3 minutes of the final (intro included) and on the creator's own call to subscribe, and 2–3 key lines a minute as `glass-card` / `cascade` (bare kinetic text and checklists vanish on white pages). Add `face_spans` to pip.src.json: the full-face stretches on opinions, stories, promises and calls to act, about one a minute, ≤ 8 s each (presets/youtube/screen-pip/README.md → Full face). Convert, run `python workflows/pip.py projects/long-NN --plan`, then anchor each graphic and subscribe away from the face box's side at its start (box right → `low-left` / `"side": "left"`).
5. **Focus zooms** in `pip.src.json` → `focus` (cut seconds, screen pixels) on what is named on screen: consecutive boxes pan from one to the next. Check with `--still <t>`.
6. **Render** `python -u workflows/pip.py projects/long-NN` (~20 ms a frame plus decode) and `kinetic.py` in parallel (HyperFrames: ~35 s a divider, 15–25 s a card or subscribe; long-05's 21 graphics in 9 min), then sfx-plan, qa, `preview.py` (no `--width`: it is 16:9).

### No screen recording: build the screen (long-03)

The creator may film the intro and the talk but lose the screen recording («طلع بايظ ... حط مكان الشرح موقع للي بقوله أو حتى انيميشن»).
The talk can also come from the phone held upright (a portrait raw stored rotated): intake reads it as short-form, so set the
format and the `screen-pip` preset by hand.

1. Cut the talk as usual, and drop what only made sense with the screen («خلينا نبص على السكرين», silences watching it, a
   tutorial playing on it: WhisperX writes its sound as formal Arabic and hallucinates «اشتركوا في القناة» on the quiet).
2. `screen/screen.json`: one part per beat of the talk, starting on its word (`"w"`), either a real page (`"site"`, eased
   `"keys"`) or an explainer (`"anim"`: title, list, flow, chat, graph, progress, versus, terminal, player, grid, calc) whose
   items land on their words. Check every site with `--still` first: Etsy shows a CAPTCHA (never solve it), cookie walls
   stay up; draw those instead. `python workflows/screen-build.py projects/long-NN --plan`, then render (~10 min for 13 min).
   The creator's own proof goes in as `"image"` (dashboard screenshots taken through Claude in Chrome: views, subscribers,
   Canva items) or `"video"` (a clip they or we recorded; `"from"`, `"speed"`, `"crop"`), each in a rounded window with a
   slow push to `"focus"` (long-04). Blur emails and account data before use; never show a page that contradicts the talk.
3. `pip.src.json`: `"screen_map": [{"cut_from": 0, "cut_to": 100000, "screen_from": 0}]`, `"cycle": ["circle-r", "circle-l"]`
   (the face in a circle beside the window, never over the explainer), and `"face"` overrides when the phone framed the
   creator at its edge (`"edge_fill"`). Keep the kinetic layer light: dividers, subscribes, a few cards over the sites.

### A recording that only covers part of the talk: hybrid screen (long-06)

The recording may show things only in some stretches (long-06: an empty Claude window at the start, the cartoon short
looping for the last 6 minutes). Sync it by sound when it has its own track (cross-correlate 30 s of the talk against
it at 3 points: `screen_offset_s`). Build the other stretches with `screen-build.py` (a blank `image` part over the
real stretches, `"size": [1920, 1080]`), re-encode the recording to 30 fps, concat recording + build into
`screen/Hybrid.mp4`, and point `pip.src.json` → `"screen": "screen/Hybrid.mp4"` with `screen_map` entries only for
the built stretches (`screen_from` = recording length + `cut_from`); the rest falls back to `screen_offset_s`.
`reel-from-long.py` follows the long job's own mapping.

### Reels from it (long-03)

`projects/_reels-<long>/reel-N.json` = `{"ranges": [[a, b]], "spell": {"252": "قناة"}, "undrop": [], "title": ""}` (long-job word
indices; start and end on sentence pauses; `spell` fixes the captions: Latin words in Arabic letters, "" hides one), then
`python workflows/reel-from-long.py <long> <long>-reel-N <spec>`: no copy of the raw, no new transcript; the long job's polished
audio, built screen (per-segment `screen_map`) and face track are reused, and the face is full-frame for the hook and the close.
Check the first and last edge levels, write `graphics-plan.src.json` (captions with `y_spans` 0.5 in split, a hook card, one mid
card, a close card, anchored `bottom`), then pip.py + kinetic.py in parallel, sfx-plan, qa, `preview.py --final --width 1080`,
finalize.sh, 2 covers (a 9:16 crop of the long job's screen behind the character) and the copy per platform.
