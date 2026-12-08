---
name: background-music
description: Opt-in pass after SFX and before review. Lay a flat music bed from projects/<job>/audio/ at the preset level, starting at the song's onset with a 2 s tail. Ducking and fade-in are opt-in on top of that.
---

# background-music

1. Only run this when the user asks for music.
2. Take the track from `projects/<job>/audio/`. Find the onset (the first sample above −40 dBFS) and trim the song to start there.
3. Lay a flat bed at the preset level (`presets/<...>/sfx.md` → Music bed), running to the end of the cut plus a 2 s tail with a fade-out.
4. Steps 2-4 are one command: `python workflows/music-bed.py projects/<job>` writes `audio/<song>.bed.wav`, and `preview.py` mixes it under the speech and SFX on the next render (`LANES.md` pass row). Delete the `.bed.wav` to take the music out.
5. Ducking and fade-in are separate opt-ins. Do not add them unless they are asked for.
