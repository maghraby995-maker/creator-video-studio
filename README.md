# Creator Video Studio

Open source (MIT, see `LICENSE`; third-party parts in `THIRD-PARTY.md`). A video-editing studio that runs on Claude Code: a raw from your phone in, an upload-ready video, cover and captions out.

It is also a weekly content system: ideas and scripts from a written strategy (`presets/brand/default/strategy.md`: positioning, pillars, named series, hook and story structures), covers and carousels, captions per platform, scheduling through Metricool, and a weekly analysis that feeds next week's ideas. Arabic transcripts come from ElevenLabs Scribe v2 when you add a key, or WhisperX on your own machine.

**New here? Open `START-HERE.html`** (double-click it): the whole setup in 6 simple steps, in Arabic.

**To install:** open the Claude desktop app → the **Code** tab, start a session in any folder, and paste the prompt from `setup/PROMPT.md`. Claude takes it from there: the folder, the installs, a check of every step, then a short interview about your style.

| Folder | What's in it |
|--------|--------------|
| `setup/` | the install prompt, the onboarding guide, `verify.py`, `personalize.py`, `recolor.py`, the skills to copy to `~/.claude/skills/` |
| `.claude/skills/` | the 17 studio skills (they load when a session runs in this folder) |
| `presets/` | your look: colours, font, captions, thumbnails, voice |
| `workflows/`, `lanes/` | the tools |
| `projects/` | your work: one folder per video. Drop raws in `projects/Shot/` |

Start with `CLAUDE.md` for the map.
