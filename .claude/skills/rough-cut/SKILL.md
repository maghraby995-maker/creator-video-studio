---
name: rough-cut
description: Step 02. Transcribe the raw once with WhisperX, cut everything not needed for the story, and write the EDL (cuts.json) plus the canonical transcript. On an app finish it runs with RENDER=0 and produces the EDL only.
---

# rough-cut

## Procedure

1. **Transcribe once with Scribe v2** (the default: it keeps the dialect as spoken): `python workflows/scribe.py projects/<job>`. It writes `transcript/Raw.json` (every word, fillers and restarts included, so drops can find them) and `transcript/captions/Raw.json` (no filler sounds, Arabic script only), both WhisperX-shaped, then continue below. It prints any English word that has no Arabic spelling yet: add it to `transcript-corrections.json`. **Fallback** (no internet, no ElevenLabs credit): `whisperx raw/<file> --model large-v3 --output_format json --output_dir transcript/`. Then apply `transcript-corrections.json` and save the result as `transcript/words.json`. This is the canonical transcript, and nothing downstream transcribes again. On Windows, set `PYTHONIOENCODING=utf-8`, or WhisperX crashes printing Arabic before it writes the JSON.
   - **A stretch in formal Arabic** (ستختار، ليس، سأضع) inside Egyptian speech means Whisper translated it. Re-run with `--language ar --initial_prompt "فيديو باللهجة المصرية العامية..."` into `transcript/dialect/`, and use it only as caption text for that raw-time range (`text_from` on the captions graphic). The dialect pass drops English terms elsewhere, so never swap it in wholesale.
   - **One word stretched over a second or more** often hides a false start. Put the true times in `transcript/retime.json` (`{"retime": [{"word", "start", "end", "why"}]}`). `build-cuts.py words` applies it, and the false start becomes a pause the cut removes.
2. **Cut** everything the story does not need: false starts, repeats, dead air, and off-topic tangents. The creator wants it tight. Also cut restarts inside a sentence ("فيه ناس كتير منهم انا طبعا بنشوف ناس كتير" becomes "بنشوف ناس كتير"), rephrasings, and a thought left hanging before a silence. The pause limit is the preset's `max_pause`. Inner silences are found relative to the room tone, so noisy phone audio works too. Silence is not the same as dead air. First watch everything with no speech (the open especially), and keep any visual hook with a `keep` range in drops.json.
3. **Splice** the kept ranges into `transcript/cuts.json` (schema below).
4. **Measure every boundary on the waveform.** `build-cuts.py` snaps each in and out point to the nearest quiet gap in the sound (within 0.6 s of the word edge), keeps 50 ms of onset and 60 ms of tail, and cuts pauses from the sound, not from word gaps. Word timestamps alone clip words: on a noisy take WhisperX can be 0.3 s off (short-03). After `cuts`, check the level at every edge. An edge that lands on sound is a clipped word.
   - **Start and end drops at sentence pauses.** Cutting a filler or a self-correction out of continuous speech ("سريع | من أول يوم أو | تاني") leaves no gap to cut in, and it clips. Keep those, or widen the drop to the nearest pause (creator, short-03 round 2). `preview.py` fades every audio joint over 10 ms.
5. **Fresh-eyes second pass:** re-read the kept text end to end as a viewer would. Fix any jumps in logic.
   - **Repeats:** list every 3+ word phrase said twice within ~60 words of the kept text and drop the restart (at a pause; if there is none, keep it rather than clip).
   - **Breath pauses:** a pause full of breathing or chair noise sits above the room tone + 6 dB, so the cut keeps it (long-04: 10 of them, 17 s, mostly at joints). Scan the polished cut for runs under −38 dBFS of 0.7 s or more and cut each to ~0.25 s with `cut_s` (raw seconds). The creator heard them as «سكتة ملهاش لازمة».
6. Replay: on an app lane, `RENDER=0`. Hand off to the lane's replay (`LANES.md` step 02). On chat-only, ffmpeg assembles the cut.

## cuts.json (this file is the schema's one home)

```json
{
  "source": "raw/<file>.mp4",
  "fps": 30,
  "segments": [
    { "in": 12.340, "out": 27.910, "text": "first kept words ..." }
  ]
}
```

Times are in seconds on the source. Segments are ordered and do not overlap.

## Tool

`python .claude/skills/rough-cut/build-cuts.py <job> words` writes the canonical words and prints them with numbers. `... cuts` turns `drops.json` into `cuts.json`, with boundaries snapped to silences and kept out of neighbouring words.
