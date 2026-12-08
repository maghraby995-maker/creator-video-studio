# LANES.md: step × app

**The law.** The preset says WHAT. The lane says HOW. Adding an app must change no preset.

**Legend.** ✅ scripted · ✋ manual recipe · ⚠️ unvalidated · ⛔ gap

**⛔ procedure.** A gap does not block the step. Do it by hand from the preset's numbers, then add a line to RUN.md: `⛔ step N on <lane>: done by hand, <what>`.

| Step | Studio (default, no app: FFmpeg) | Premiere (clients) | CapCut (clients) |
|------|-----------------------------------|--------------------|------------------|
| 02 assemble the EDL | ✅ `workflows/preview.py` cuts the raw from `cuts.json` | ⚠️ `lanes/premiere/` | ⚠️ `lanes/capcut/` |
| 03 audio polish | ✅ `workflows/audio-polish.py` (bake into `raw/<name>.polished.<ext>`) | ⚠️ | ⚠️ bake-first |
| 04 grade | ✅ `workflows/preview.py` (preset LUT, lut3d, under the graphics) | ⚠️ | ⛔ |
| 05 place graphics | ✅ `workflows/preview.py` overlays `hf-graphics/` (`lanes/chat-only/incremental-graphics.md`) | ⚠️ | ⚠️ |
| 06 place SFX | ✅ `workflows/preview.py` mixes the `sfx-plan.py` cues | ⚠️ | ⛔ |
| pass music bed | ✅ `workflows/preview.py` | ⚠️ | ⛔ |
| 08 export | ✅ `workflows/preview.py --final` → `./finalize.sh` | ✋ the creator renders | ✋ |

The studio column is the path every job takes (runbook: `.claude/skills/autopilot/runbook.md`); no editing app is installed or needed. The Resolve lane was archived on 2026-10-18 (`_archive/resolve-lane/`).

Status starts at ⚠️ until a cell has been run on a real job. Promote a cell to ✅ only after that.

## Loop stations × app

| Station | App | Status | Blocker (2026-09-29) |
|---------|-----|--------|----------------------|
| 1 ideas: research | vidIQ (`lanes/vidiq/`) | ⚠️ | public research works; own-channel data needs the channel authorized in vidIQ |
| 1 ideas: scripts | chat (`egyptian-content-agent`) | ⚠️ | `voice.md` is not filled yet |
| 2 visuals | Canva (`lanes/canva/`) | ⚠️ | the masters haven't been built; there's no Brand Kit |
| 2 visuals: fallback | local render (`workflows/thumbnail.py`) | ✅ | none (used for episode-01 and short-01, 2026-09-30) |
| 3 copy: title scores | vidIQ | ⚠️ | none |
| 3 copy: chapters | `workflows/chapters.py` | ✅ | none |
| 5 publish | Metricool (`lanes/metricool/`) | ⛔ | Instagram, TikTok and YouTube are connected (2026-09-30); Facebook isn't. Videos still need a public link: Drive for desktop isn't installed or linked in Metricool |
| 6 analysis | Metricool + vidIQ | ⛔ | same as station 5, plus the vidIQ channel |
| calendar | Google Sheet (Drive connector) | ⚠️ | none |

## Universal targets

- **Step 3 audio:** kept speech at **−17 LUFS integrated** into a **−6 dBFS** true-peak limiter. It is measured with `workflows/voice-gain.py`, never set to a fixed gain. A fan or hum under the voice: run `workflows/denoise.py` on the raw first (RNNoise); voice-gain and audio-polish then use `<raw>.denoised.wav` and drop afftdn (long-02). denoise.py keeps a faint room under the words (−26 dB), voice-gain puts the low-mid body back, and when the speech's peaks sit over 15 dB above its loudness it compresses (3:1) before the limiter, so the limiter only catches the last 2–3 dB. A phrase the speaker trails off on: `<job>/voice.json` → `gain_s`. An echo (a phone far off in a bare room): `denoise.py <raw> --dereverb [rt60]`. When the creator wants their own sound with only a little noise off: `denoise.py <raw> --gentle`, then `voice.json` → `"source": "raw/Raw.gentle.wav"` (short-08: RNNoise, with or without dereverb, sounded wrong to them on a far phone; archive#gated-voice). **Before shipping any RNNoise bake, count clicks** (second difference over local RMS > 6, 10 ms windows) in `<raw>.denoised.wav` against the raw: on a hot phone track RNNoise put ~20x the raw's clicks in, which the creator heard as a broken mic; use `--gentle` then (long-03, archive#rnnoise-crackle).
- **Step 3 cleanup, before measuring:** `highpass=f=80`, then `afftdn=nr=12:nf=-40` (gentle, so there's no watery artifacting). Raise `nr` only if a room's noise floor is above −40 dBFS.
- **True peak:** `alimiter` only sees sample peaks, so `voice-gain.py` oversamples 4× around it. Encode AAC at 320k: 192k added +0.8 dB of overshoot on a −6 dBTP mix (measured 2026-09-29).
- **The bake:** `workflows/audio-polish.py <job>` writes `raw/<name>.polished.<ext>`; `preview.py` and the app lanes use that copy.
- **The bake never moves the speech:** `afftdn` delays it ~25 ms with no compensation, so `audio-polish.py` cross-correlates the bake with the raw and advances it by what the chain added (0.0 ms after). `alimiter` runs with `latency=1` everywhere. Story: archive#av-sync

## Short-form routing

On long-form screen work (`presets/youtube/screen-pip/`), step 4 is `workflows/pip.py`: it grades the face box only, so the screen recording keeps its true colours, and `preview.py` adds no LUT on top. On short-form, the LUT grade is skipped: step 4 is the camera layer instead (`workflows/camera.py`: relight, punch-ins, whips → `camera/base.mp4`, which `preview.py` uses as the footage). Run it after the graphics plan, because the scene whips come from it. Captions are built in step 5 as one more alpha graphic placed on top. SFX still runs.
