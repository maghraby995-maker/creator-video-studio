---
name: edit-video
description: Entry point for any "edit this video" request. Takes one raw talking-head video to an upload-ready final. Steps are intake, a WhisperX rough cut, audio polish, the house grade, word-synced Arabic graphics in the creator's style, SFX, a 1080p preview for review, then the final plus finalize.sh. Proven end to end on episode-01 (2026-09-29).
---

# edit-video: the whole job, in order

Run everything from the repo root. `python` is 3.13, and ffmpeg/ffprobe live in `%LOCALAPPDATA%\Microsoft\WinGet\Links`: add that folder to PATH in Bash. Use Bash or Python for file writes, not PowerShell `Out-File`: it adds a BOM ([archive#bom-json](../../../docs/lab-notes-archive.md#bom-json)). Each step names its one home. Numbers come from the preset, never from here.

Tell the creator what you're doing in one line per step. They are watching.

## 0 · Setup check (once per machine)
`"C:\Program Files\Git\bin\bash.exe" ./check-setup.sh` must say `setup green`. The GPU must be visible: `python -c "import torch; print(torch.cuda.is_available())"`.

## 1 · Intake → `projects/<job>/`
1. Copy the raw (never move it) into `projects/<job>/raw/`. If station 1 already made the job folder (it has `script.md` and its calendar row is Approved), use that folder and keep its name. Otherwise use a temporary job name first, and rename it after the content once you have the transcript.
2. Run `python workflows/mp4probe.py raw/<file>` to get width, height, fps and duration. If width > height the job is long-form, otherwise short-form. The size is as displayed: phone videos store portrait as rotated landscape ([archive#phone-raw](../../../docs/lab-notes-archive.md#phone-raw)). Render short-form with `preview.py --width 1080`.
3. Copy `projects/_template/RUN.md` into the job and fill in the header. Lane: **studio** (FFmpeg through `workflows/`, no editing app) unless the creator asks to finish in Premiere or CapCut ([archive#free-resolve](../../../docs/lab-notes-archive.md#free-resolve) is why).
4. Write `transcript/cuts.json` as a placeholder with one full-length segment, so the tools can read the source.

## 2 · Rough cut (skill: `rough-cut`)
1. Transcribe once: `python -m whisperx raw/<file> --model large-v3 --device cuda --compute_type int8 --batch_size 8 --output_format json --output_dir transcript`. On a 5-minute video, expect about 3 minutes plus a one-time model download. Arabic is detected automatically. Ignore `"language": "en"` in the JSON ([archive#whisperx-lang](../../../docs/lab-notes-archive.md#whisperx-lang)).
2. Run `python .claude/skills/rough-cut/build-cuts.py <job> words`. It prints the transcript with a number on every word.
3. **Watch the non-speech parts before cutting anything.** That means everything before the first word, after the last word, and inside any gap over 2 s. Look at a 2 fps contact sheet (`ffmpeg -t <first word> -i raw -vf fps=2,scale=480:-1,tile=5x2`). Actions on camera (counting money, showing a product, a reaction) are **hooks, not dead air**. Add each one to `drops.json` as `"keep": [{"from_s", "to_s", "why"}]` ([archive#hook-cut](../../../docs/lab-notes-archive.md#hook-cut)).
4. **Read all of it.** Write `transcript/drops.json` with a reason for every drop: false starts, repeats, recaps of something just said, abandoned sentences, and cut-off last words. Keep the story. Dead air is removed automatically.
5. Run `build-cuts.py <job> cuts`, then check that 0 boundaries fall inside a word, and that the first segment starts where the hook starts.
6. Rename the job after its content, and flag any garbled spot for the creator instead of guessing.

## 3 · Audio polish
`python workflows/audio-polish.py <job>` does cleanup, measures, gains to −17 LUFS, and applies the true-peak limiter at −6. The chain is in `LANES.md` (universal targets).

**Sync check (phone raws):** if the picture looks late or early against the voice, run `python workflows/lipsheet.py projects/<job>` (after `camera.py` has tracked the face). Read the lips on each ب/م against the red stop-gap frames at 3–5 points, and write the offset and drift to `projects/<job>/sync.json` (`picture_late_ms`, `picture_late_ms_per_s`). `camera.py` corrects the picture from it. Story: archive#av-sync.

## 4 · Grade (long-form only)
Automatic at render time: `preview.py` applies the preset LUT to the footage under the graphics. The look lives in `presets/youtube/default/README.md#grade`. After changing it, rebuild with `python workflows/make-lut.py`.

## 5 · Graphics (skills: `graphics-plan` → `graphics-build` → `edit-review`)
1. **Look at a frame first** (`ffmpeg -ss 60 -i raw/<file> -frames:v 1 ...`) and find where the speaker sits. Graphics go on the empty side. Use `anchor: left` for the creator's centre-right framing.
2. Write `graphics-plan.src.json`, anchored to word numbers. The default is the kinetic layer (`presets/youtube/default/kinetic-style.md`). The moves and markup are in `creative-moves.md` and in the docstrings of `graphics-build/kinetic.py` and `render.py`. Every graphic must quote or tighten what is **said** at that moment:
   - the hook and key lines → `kinetic-title`, with `words_at` on every word, one `[y]` word, and money in `[g]`
   - supporting points → `side-note`, with an icon
   - enumerations → `checklist`, with `items_at` set to each spoken word
   - section starts → `chapter`, numbered, at most one per section
   - asides, twists, and the name tag → `sticker` (anchor `left`)
   - no-box moves go `low-left` in the centre-right framing. Keep one on screen at a time, about 6–8 a minute
3. Run `python .claude/skills/graphics-plan/plan-from-words.py <job>`, then `python .claude/skills/graphics-build/render.py <job>`. To re-render only some graphics, add their ids.
4. Composite a few frames over the footage and **look at them**. Check the Arabic word order around numbers ([archive#arabic-number-order](../../../docs/lab-notes-archive.md#arabic-number-order)) and that nothing covers the face.

## 6 · SFX
1. If `assets/sfx/` is empty, run `python workflows/synth-sfx.py`.
2. Run `python workflows/sfx-plan.py projects/<job>`, then `python workflows/graphics-qa.py projects/<job>`. The QA script must print **GREEN**.

## 7 · Review
1. Run `python workflows/preview.py projects/<job>` to get a **1080p** review copy ([archive#preview-bitrate](../../../docs/lab-notes-archive.md#preview-bitrate)). Send it to the creator along with the spots you flagged.
2. Apply their changes. Changing one graphic means re-running plan, render for that id, sfx-plan, and qa.

## 8 · Final
1. Run `python workflows/preview.py projects/<job> --final`. It writes `outputs/<job>.render.mp4`: H.264 High, CRF 16, 1080p30, AAC 320k, faststart.
2. Run `"C:\Program Files\Git\bin\bash.exe" ./finalize.sh <job>` as a dry run, then again with `--apply`. That produces `outputs/<job>.final.mp4` and hard-links it into `upload/`.
3. Verify before you say it's done: `ffprobe` must show 1920x1080, and `ebur128=peak=true` must show I ≈ −17 LUFS and peak ≤ −6 dBFS. Tick RUN.md.
