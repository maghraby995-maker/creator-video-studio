# Chat-only lane (explicit yes only)

This lane is never inferred from the job. It is used only when an app-less client says yes to it.

1. Assemble the cut with ffmpeg from `cuts.json`: trim each segment, then use the concat demuxer.
2. Audio polish: apply the `workflows/voice-gain.py --json` filter to the assembled audio.
3. Graphics: render each graphic separately, then overlay them one at a time (`overlay=enable='between(t,s,e)'`) onto a cached intermediate, so a single fix re-renders only its own span.
4. SFX and music: mix them in with `amix`, using the levels baked from the preset.
5. Write `outputs/<job>.render.mp4`, then run `finalize.sh`.
