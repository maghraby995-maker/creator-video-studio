---
name: graphics-build
description: Step 5b. Build every graphic in graphics-plan.json as alpha video in hf-graphics/ (preview.py places them), and loop through the deterministic gate (graphics-qa.py) until it is green.
---

# graphics-build

1. For each plan entry, render an alpha clip (ProRes 4444 or PNG sequence) into `projects/<job>/hf-graphics/<id>.mov`, using the preset's `animations.md` and `text-animation/`.
2. Placing them is automatic: `workflows/preview.py` overlays every `hf-graphics/<id>.mov` at its plan time (`LANES.md` step 05). An app lane (Premiere, CapCut) imports them instead.
3. Run the gate with `python workflows/graphics-qa.py projects/<job>`. It must exit 0 before `edit-review` starts.
4. Keep the source files. finalize.sh keeps `hf-graphics/` when it cleans up.

## Tool

`python .claude/skills/graphics-build/render.py <job> [ids]` draws HTML sprites in headless Edge (for real Arabic shaping) and animates them with ffmpeg: slide and fade, count-up, list reveals, and the background video inside each card. Its docstring lists the moves and the `[y]`/`[g]` markup.

The kinetic moves (every move in its docstring) are handed to `kinetic.py`. It writes each graphic as a HyperFrames project (`hf-graphics/<id>/hf/index.html`: the page, the font and assets copied beside it, a paused GSAP timeline that seeks the CSS animations and `window.tick`) and renders it with `node tools/hf-test/node_modules/hyperframes/bin/hyperframes.mjs render` (Node in `C:/Program Files/nodejs`; kinetic.py sets `HYPERFRAMES_SKIP_SKILLS=1` and keeps the npm cache on G:). Expect 15–40 s a graphic. Files the page loads go through `asset()` (it serves the page over http, so `file://` URLs fail). The prism background and a site scene's recording are `<video>` layers, and a scene's whip blur is the composition's motion blur (`data-motion-blur`, shutter 180°). `KINETIC_ENGINE=edge` runs the old Playwright frame loop (`pip install playwright`, ~4 s a second, 3–4 min a divider) until HyperFrames has a few jobs behind it. HyperFrames' `--start/--end` renders only opaque MP4, so to fix one graphic re-render that id (`kinetic.py <job> <id>`) and re-run preview.py. Anchor words with `words_at` in `graphics-plan.src.json`. Structure items land 6 frames before their word and numbers on it (`animations.md` → Motion timing), so keep `words_at` on the spoken word: the lead is added in code.

## Motion libraries (installed 2026-10-29)

Two plugin skills from `claude-design-skillstack` are installed for this step; load them when a move needs more than CSS keyframes:

- **GSAP** (load from cdnjs; the plugin skills were removed 2026-10-29 to save context): sequenced timelines, staggers, custom eases, morphs. Build the timeline paused and let the frame capture drive it: `kinetic.py` calls `window.tick(t)` on every frame (`SEEK_JS`), so a scene sets `window.tick = t => tl.seek(t)`. Never let GSAP run on its own clock, or frames drift.
- **Lottie and Anime.js:** use **Lottie** for animated icons and stickers (`anim.goToAndStop(t * 1000, false)` inside `window.tick`) and **Anime.js** as a lighter GSAP for a single element (`animation.seek(t * 1000)`).

Load a library from a pinned cdnjs URL in the scene's HTML. The look still comes from the preset (`animations.md`, `kinetic-style.md`): a library changes how a move is timed, never the colours, fonts or move vocabulary.

## Standalone motion pieces (promo, launch, intro)

A piece with no talking head (a product promo, a launch, a channel intro) follows the showreel structure in `presets/youtube/default/kinetic-style.md` → Showreel layer: a cold open on one small thing, a beat every 0.8–1.5 s with a new technique each time, one accent colour, a HUD texture, real numbers, and an end lockup with the URL. Build it as one HTML scene file rendered frame by frame (as in `projects/tutorial-install/video/scene.html`), 15 s by default.

The brief for it is short: the length, what it is for, the real facts (stats, the UI, three claims), and full creative freedom on the look inside the house colours. The best references came from prompts that short (2026-10-19).
