# Preset: youtube/screen-pip (long-form 16:9, the creator working on screen)

The WHAT for a long-form video where the creator films an intro, talks on camera, and records their screen while they work (first used on long-02, 2026-10-09). Everything not listed here comes from `presets/youtube/default/` (colours, type, kinetic moves, SFX).

| Step | Where |
|------|-------|
| 03 audio | the universal target in `LANES.md` |
| 04 grade | the face only, inside `workflows/pip.py` (`pip.json` → `face_grade_lut`, the default preset's moody LUT). `preview.py` does not grade the frame: a LUT on the screen recording would tint the websites |
| footage | `workflows/pip.py` → `camera/base.mp4`, numbers in `pip.json` |
| 05 graphics | `presets/youtube/default/` moves, plus `scene` dividers and `subscribe` (below) |
| 06 sfx | `presets/youtube/default/sfx.json` |

## The frame

- **Stage:** ink with a accent glow from the top and a faint grid, the house stage from the motion layer.
- **Screen:** the screen recording in a rounded window in the middle (1792 px wide in the default look), a thin light accent rim and a soft accent glow. It is the background of the whole talk and is never graded.
- **Face:** a small rounded box over a corner of the window (380 px square by default), cropped around the face with the head at ~30% of its height, a accent border, a shadow, and a glow that breathes with the voice. It floats a few pixels.

## The rhythm (the creator, 2026-10-09: "كل دقيقه يبقي في انيميشن مختلف علشان الزهق")

- **Open:** the intro is cut on the last word, before the creator turns to the computer (the turn read as a bad transition, round 2); over its last ~0.75 s the frame pushes into the accent light of the monitor, then the screen window lands from full frame and the face box pops in. A jump between two takes in the intro gets a 1.12x punch-in.
- **Every minute something changes:** the face box moves to a new look (corner box, tall card beside a smaller window, circle), each time with a different move (`slide`, `morph`, `pop`, `flip`). The order is `pip.json` → `cycle` and `moves`.
- **A divider at every new topic** (`فاصل`): a `scene` cutaway (kind `chapter`: a numbered diamond and the topic in the creator's words) that whips in and out over the talk, 2.5–3.5 s. The frame comes back from it in the next look.
- **Subscribe every 3 minutes** (`subscribe` move): the 3D character pops up beside a channel card, a cursor clicks «اشترك», it turns to «مشترك» with a tick, and the bell rings. Each one uses a different pose, side and line. Keep it clear of the face box and of the dividers.
- **The explanation moves (round 2, the creator: «زود انيميشن أكتر في الشرح … موشن او رسومات»):** about 5 a minute. Every process said in steps is a `flow` diagram that draws itself; every comparison a `versus`; every thing named on the screen gets a hand-drawn `callout` loop (and a focus zoom when it is small); every count a `stat`. Key lines in between are `glass-card` / `cascade`. All sit on dark glass, away from the face box: bare text and checklists vanish on white pages.

## Full face (approved 2026-11-02: «تمام ظبطهم»)

From iart-ai/motion-skills (docs/research_notes/motion-skills/NOTES.md §1). Every line is speaker (full face), overlay (a card over the face or screen) or cover (the screen or a scene). Opinions, stories, promises and calls to act go to the full face (look `face`: the camera fills the frame); how-to lines keep the screen. Open and close on the face, no full-face stretch over ~8 s (a scene inside one splits it), about one stretch a minute, and the screen comes back between them. Edges near a scene switch behind the scene. They are picked from the transcript at the plan step and written as `face_spans` in pip.src.json (runbook, long-form step 4). Reference: `projects/long-05-ab/` (cut 293–353).
