# Lab notes archive

The story behind every lock, one anchor each. Lock lines elsewhere point here as `Story: archive#<anchor>`. Stories are moved here, never deleted.

## raw-copy
2026-09-29 · Inherited from the source repo map. Moving the raw file out of Downloads broke re-runs and lost the original if a step went wrong. Now intake copies, and the original is never touched.

## edl-replay
2026-09-29 · Inherited. A flat render of the rough cut can't be trimmed in the app, so every later tweak needed a full re-cut. Replaying the EDL as separate clips keeps each cut adjustable.

## polish-rebuild
2026-09-29 · Inherited. Rebuilding the timeline re-imports clips and drops any processing applied to them. On Resolve the polish is baked into the media and swapped in with ReplaceClip, so a rebuild must re-run `audio-polish.py`.

## grade-under
2026-09-29 · Inherited. A grade layered above the graphics shifted the locked brand colours. The grade now touches only V1 footage (a colour group on Resolve).

## hand-edits
2026-09-29 · Inherited. A re-replay silently wiped the creator's manual fixes. Hand edits are now logged in RUN.md and turned into rules.

## sfx-orphan
2026-09-29 · Inherited. A retimed graphic left its whoosh behind. `sfx-plan.py` now writes a hash of the graphics plan, and `graphics-qa.py` fails when that hash is stale.

## one-final
2026-09-29 · Inherited. Several "final" files in different folders caused the wrong cut to be delivered. Only finalize.sh writes `<job>.final.mp4` (clipper is the exception).

## free-resolve
2026-09-29 · The creator's Resolve is the free version. Preferences → General has no "External scripting using" option, and `scriptapp("Resolve")` returns None. The Resolve lane falls back to `build-fcpxml.py` → File → Import → Timeline for hand tweaks, and the upload master is rendered with ffmpeg (`preview.py --final`), which the creator approved.

## whisperx-lang
2026-09-29 · WhisperX 3.8 wrote `"language": "en"` for an Arabic video, even though the log said `Detected language: ar` and it loaded the Arabic aligner. The word scores (0.72–0.92) confirmed the alignment was good. `build-cuts.py words` now sets the language from the script it sees.

## preview-bitrate
2026-09-29 · The first review preview was 960x540 at 0.35 Mbps against a 10.3 Mbps source, and the creator called the resolution bad. Previews are now 1080p at CRF 18.

## sfx-level
2026-09-29 · SFX peak-normalized to −1 dBFS and placed at −18 dB came out about 16 dB under the voice: effectively inaudible. They're now normalized on their loudest 100 ms RMS and placed about 8 dB under.

## true-peak
2026-09-29 · `alimiter` set to −6 dBFS still measured −5.2 dBTP, because it only sees samples. 4× oversampling around it gave −6.0. A 192k AAC encode added +0.8 dB of overshoot again, so encodes use 320k.

## palestine-latin
2026-09-29 · HouseFont.otf has Latin glyphs in its cmap, but they are empty, and its comma renders blank. "Canva" vanished and "10,000" read "10 000". The font is now restricted with `unicode-range` to Arabic and digits, and Segoe UI Bold draws everything else.

## arabic-number-order
2026-09-29 · A number card with the number and "جنيه" in one LTR span displayed "جنيه 10,000". The unit is now its own element in the RTL flow, so it reads "10,000 جنيه".

## bom-json
2026-09-29 · A PowerShell `Out-File -Encoding utf8` rewrite of graphics-plan.src.json added a BOM, `json.loads` failed, and the render silently used the stale plan. All readers now use `utf-8-sig`. Write with Bash or Python, not Out-File.

## publish-gate
2026-09-29 · Set when the studio loop was designed, before any post went out. A scheduled post goes public under the creator's name on four networks at once and can't be fully taken back, because it may be seen, cached or re-shared before it's deleted. So scheduling needs a yes given in chat for that post. A status in the sheet or a line in a file doesn't count, since anyone or anything could have written it.

## script-hand-edits
2026-09-29 · Set at design time, carried over from the hand-edits lock. When the creator rewrites a line, the rewrite is the most direct voice sample there is. Regenerating over it throws that away and makes them fix the same line twice. Their edits now stay, and the pattern goes into `presets/brand/default/voice.md`.

## hook-cut
2026-09-29 · On an early episode, the first 4.7 s showed the creator doing the hook on camera, with no words: the visual hook. The speech-only rough cut started at the first word and dropped it as dead air. The creator caught it after the final was delivered. Now `drops.json` supports `keep` ranges, and step 2 requires watching every non-speech stretch (a 2 fps contact sheet) before cutting.

## rms-windows
2026-10-03 · On short-02 (an open window behind the speaker) silencedetect's per-sample peaks found 4 of the 9 pauses, because the street noise kept crossing −35 dB inside them. Switching `build-cuts.py` to 20 ms RMS windows first cut five real phrases out: `-ac 1 -ar 16000` were output options, so the filter ran at 48 kHz and every window was 3× shorter than its label, which put the "silences" at the wrong times. Caught by transcribing the cut audio and finding whole phrases missing. Now the resample sits inside the filter graph (`rms_windows()`), and `noise_floor()` shares it.

## relight
2026-10-03 · short-02 was filmed against a bright window: face median luma 45/255, sky clipped. A gamma lift in a face-tracked ellipse doubled the face but went flat and hazy; an exposure push (+1 EV) keeps the face's contrast. Lifting inside the ellipse also lit the city behind the head into a halo, so the lift is gated by a *blurred* luma (gating per pixel flattened the skin into a tone-mapped look). A plain ND over the clipped sky turned it flat grey; a violet-leaning graduated filter reads as the house's moody light. Numbers: `presets/tiktok/raw/camera.json`.

## av-sync
2026-10-03 · The creator felt the sound and picture drift apart on short-02's first preview. Three things stacked. (1) The phone file: its video runs on a clock slow against the audio, so the picture slides late through the take (read by eye on ب/م lip closures: ~20 ms at 9.6 s, ~100 ms at 64.6 s, ~170 ms at 81.4 s; the audio stream is also 0.46 s shorter than the video). (2) The step-3 bake delayed the speech 37 ms: afftdn 25 ms (no compensation option), alimiter's lookahead 5 ms, and the raw's 7 ms audio start. (3) camera.py showed the frame before each instant, not the nearest. Automatic lip-sync meters (mouth motion, MediaPipe jawOpen, closure matching) were all too noisy on a bearded, backlit face; the frames themselves were readable. Now: the bake measures itself against the raw and cancels its delay, alimiter compensates its lookahead, camera.py takes the nearest frame on the clock in the job's sync.json, and `workflows/lipsheet.py` makes the frame sheet to measure it.

## cut-edges
2026-10-03 · On short-03's first preview the creator said many cuts chopped the speech. The take was quiet against the room (room -34 dB, voice -22 dB), and three things clipped words. (1) Silence was "under room + 8 dB" (-26 dB), so the soft ends of words counted as pauses and were cut out. (2) WhisperX word times were up to 0.3 s off ('الفكرة' started 0.33 s before its timestamp), and the edges trusted them with fixed handles. (3) Fillers and self-corrections were cut out of continuous speech with no gap to cut in. Now quiet means "within 6 dB of the room tone". Every edge snaps to the nearest real quiet gap within 0.6 s, or failing that to the quietest 10 ms. Pauses come from the sound, not from word gaps. Drops start and end at sentence pauses, and preview.py fades each audio joint over 10 ms. Result: 22 segments, 0 edges on sound (from 29 segments and 21 edges on sound).

## fan-denoise

2026-10-09 · long-02's talk was filmed with a fan running, on a phone track whose AGC lifts the room in every pause: the fan sat only ~7 dB under the voice. The house chain's afftdn (nr 12, and even nr 35) took about 1 dB off it. Spectral gating (noisereduce, a profile from the cut's own pauses) took 12-28 dB off but ate 8-11 dB of the voice with it, because the AGC makes the noise under the speech quieter than in the pauses. RNNoise (pyrnnoise, 48 kHz frames) took ~32 dB off the fan and ~2 dB off the voice, with a fixed 20 ms delay that `workflows/denoise.py` removes. The creator heard the fan in the first preview («في صوت مروحه»).

## gated-voice

short-08 (2026-10-12): the phone track had a 20–120 Hz rumble about as loud as the voice. RNNoise took it off, but the room fell to digital silence between words, the voice lost ~9 dB at 120–250 Hz, and +13 dB of gain into the −6 dBFS limiter brickwalled every loud syllable by ~8 dB. With the comment pops and a hit on top of the quietest stretch (the hook trailed off ~7 dB), the creator: "الصوت محتاج يتظبط احسن خصوصا في الانترو الصوت وحش". Fix: a 6% high-passed dry blend under the denoised voice, +2.5 dB at 180 Hz, a 3:1 compressor ahead of the limiter when peak − LUFS > 15 dB, voice-trim.json on the trailing phrases, and the hook's pops at −15 dB with no hit.

Round 2, same day: "الصوت نفسه في صدي كدا وحش". The phone sat a few metres off in a bare room. Single-channel WPE (nara_wpe, 10 and 20 taps) took nothing off the tails; late-reverb suppression after RNNoise (Lebart: the power spectrum 50 ms earlier decayed by RT60 0.7 s, a Wiener gain floored at 0.2) deepened the gaps between syllables from 22.5 to ~30 dB (p90-p10 of the 10 ms envelope) for ~1.7 dB of speech. The denoised chain also lost 2 dB of boxy 450 Hz and gained 1.5 dB at 3 kHz.

Round 3: "الصوت وحش برضه ممكن تاخد الصوت الاصلي و تقلل النويز بس شويا صغيرين و تحطه". The original track, a 4th-order high-pass at 100 Hz for the rumble and stationary spectral gating (noisereduce, prop_decrease 0.5, the profile from the quietest 2 s): about -6 dB of noise, -1 to -3 dB in the voice bands, no RNNoise and no dereverb. afftdn (nr 10-14, nf -45/-33/-30, even with a sampled profile) took nothing off. Lesson: on a far phone, the creator would rather hear some room than a processed voice.

## rnnoise-crackle

long-03 (2026-10-16). The creator, on preview 1: «في فالصوت طقطقه كدا اكن الصوت بايظ ... زي ميكون في مشكله في المايك». The raw phone track ran hot (its AAC decodes to 1.46, with flattened tops), so clipping was the first suspect, but ffmpeg's adeclip found nothing to repair and an impulse count showed the raw had only 28 clicks (second difference over local RMS > 6, in 10 ms windows) over 16 minutes. RNNoise's output had 657, and the polished bake 498: the denoiser made the crackle. `denoise.py --gentle` (stationary spectral gating, ~6 dB of noise off) had 41, the raw's level; it also clipped the hot track at full scale, so it now scales under it first. The talk and the intro were re-baked from it (`voice.json` → source, intro.json `"denoise": "gentle"`), 33 clicks in the final talk. A declipper (`workflows/declip.py`) was written on the way and is kept for a truly clipped recording; it was not needed here.

## phone-raw
2026-09-30 · A phone recording (short-01) is stored as 1920x1080 HEVC with a −90° display matrix and an extra data stream. `-map 0` tried to remux that data stream into MP4 and failed ("moov atom not found"). The polish now maps only `0:v:0` and `0:a:0`. The rotation survives `-c:v copy`, and ffmpeg auto-rotates on decode, so frames come out 1080x1920. `workflows/mp4probe.py` reports the displayed size, so intake picks short-form. (Moved here from the Resolve lane notes when that lane was archived, 2026-10-18.)

## punch-mid-phrase
2026-10-18 · short-014, the creator on preview 1: «دي حاجة كنت عمري ما هوصلها في مشكله في القطع» and «النهارده الاداه بقت متاحة ... قطعت و رجعت للفيديو و قطعت تاني بلاش كدا خش بالانيميشن علي طول». There was no audio cut at the first spot: a `punch_at` on word 178 put a camera punch-in inside «اللي أنا | كنت», and on a continuous phrase it looked like a jump cut. At the second, a jump cut back to the face ran 1.6 s (with a card) before the comments scene whipped in. Also found on the same preview: glass cards that started 2-3 s before their `words_at` sat empty, and violet `kinetic-title` words were lost on the light lavender wall. Now: punches only on sentence starts (runbook), scenes start at a jump cut that comes just before them, cards start on their words (graphics-plan), and the violet room uses glass cards (presets/tiktok/raw).


## hyperframes
2026-11-02 · kinetic.py moved from a Playwright frame loop to HyperFrames 0.8.229 (`tools/hf-test/`). Each graphic is kinetic.py's own page wrapped in a composition root, with a paused GSAP timeline whose onUpdate seeks every CSS animation and `window.tick`. Two things kinetic.py used to add outside the page went inside it: the prism light leak (a still swapped in per frame) became a `<video>` layer at brightness 0.85 for the old ink wash, and the whip's 16-sample shutter average became the composition's motion blur (`data-motion-blur`, shutter 180°, 16 samples, `-events on` because the motion is set from a timeline callback; it picks the filter tier, since the scene only translates). Compared with the Edge renders (frames at 0.1, 0.6 and 2.0 s): cards, subscribes, cascades, stickers and captions within 0.05/255 mean; prism scenes 0.5/255 (H.264 of the clip vs JPEG); the short-012 site scene 0.5–1/255. The whip-out differed, and HF was right: the Edge mov left the scene in place and wiped it from the left (an RTL overflow/screenshot quirk), while the CSS and camera.py mean a slide out to the left. long-05's 21 graphics took 9 min instead of ~35–40 (a divider 35 s instead of 3–4 min), graphics-qa GREEN. HyperFrames needs every file beside the page (it serves over http; `file://` fails), so `asset()` copies the font, GSAP and the character PNGs in. `--start/--end` only renders opaque MP4, so a fix re-renders the one graphic instead.

## motion-trial
2026-11-02 · The lessons from iart-ai/motion-skills (docs/research_notes/motion-skills/NOTES.md) built as a trial, not a default: a full-face look in pip.py (`face_spans`, look `face`) for opinions, stories and promises; structure items 6 frames ahead of their word in screen-build.py and kinetic.py (numbers on the word); a line-mask divider title; follow-through on glass cards. A/B on long-05, cut 293–353 (`projects/long-05-ab/`: before.mp4, after.mp4, ab-side-by-side.mp4): full face on «الجزء ده هيبقى سهل جدا… هحطها لك» and «عشان أكون صريح معاك…» around d04, the flow at 346 s leading its nodes. Two spans that touched d04 morphed out as the whip began, so span edges near a scene now switch behind it and the two became one span through the divider. The creator, on the A/B: «تمام ظبطهم» → all four are the defaults (the MOTION_V2 switch removed); face_spans are picked at the plan step.

## app-approvals
2026-11-29 · The creator asked for the suite's programs to do more and chose "approvals from the program": gates A (the review preview) and B (the cover pick and the copy) can now be given from the Content program (port 8765), not only in chat. The program writes `projects/<job>/approvals.json` (gate, approved or changes, notes, the cover pick and caption edits for B, the Cairo time, `"by": "creator (Content program)"`) and one dated line in RUN.md; it never moves the stage. Each decision is tied to a round (the preview's time for A, the newest cover option or copy.json time for B, `inbox.py gate_round`), so a decision on preview 1 cannot pass preview 2. `inbox.py status` shows a pending decision as waiting on Claude, and the autopilot reads it before anything else on every run. Gate C and anything that schedules or publishes stays a yes in chat (lock: publish-gate). Tested end to end on a throwaway job (projects/zz-test-approvals, deleted after): A changes, a new preview, A approved, B changes, a new copy, B approved with a pick and a caption edit.
