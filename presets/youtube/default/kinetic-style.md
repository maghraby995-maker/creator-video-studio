# Kinetic style (the look)

A motion style learned from a reference and redrawn in the house look. Colour tokens and the font come from `default-overlay-style.md` and are never redefined here. Timing lives in `animations.md` → Kinetic.

## Where it came from

- Reference: "Claude Opus 5.5 منتج الفيديو ده بالكامل من برومت واحد" by مدرسة الذكاء الاصطناعي (youtube.com/watch?v=CJT-5n5qffQ), studied 2026-09-30 from frames at 0:00–0:41 and a vidIQ scene log. The body of that video is screen recordings, so the style lives in its 38-second talking-head intro.
- What defines it:
  1. text with **no box**, sitting on the footage, built word by word as it's spoken
  2. **one hot word** per line in the accent colour
  3. **pops with overshoot**, and exits that are quick and small
  4. flat **line-art icons that draw themselves** next to the text
  5. hand-drawn **underlines** under the hot word
  6. **numbered badges** and checklists that tick as he moves on
  7. tilted **sticker** cards pinned with a round "+" badge
  8. small labels with a thin rule ("AUTO EDIT ——"); ours are Arabic, with no letter-spacing, which would break the joins
  9. a dense rhythm, about 12–16 visual events a minute in the hook
- Their palette (cream, charcoal, orange, teal) is **not** used.

## Mapped to the house look

| Reference | House |
|-----------|-------|
| orange hot word | `highlight` accent (money → `money`) |
| white text on the footage | `text`, with a soft `ink` shadow and a faint ink glow behind the block (the "scrim") |
| orange underline | `accent` bar, drawn from right to left |
| teal check badge | white circle with a `accent` tick |
| orange number badge | `accent` diamond, white number |
| teal rule under labels | `accent` rule |
| white sticker card | prism-filled card tinted accent, tilted ±4°, `accent` pin |
| font | the house font (Palestine for Arabic and digits, Segoe UI Bold for Latin) |

## Layout @1080p

| Anchor | Box | Use |
|--------|-----|-----|
| `low-left` | x 96, centred at y 760 | the default for no-box moves. In the creator's centre-right framing this falls on the dark desk, not the bright wall |
| `left` | x 96, centred at y 380 | prism cards (`sticker`): the card fill carries the contrast |
| `low-right`, `right` | mirrored | when the speaker sits left |
| `low` | centred, y 800 | when the speaker sits centre |

Lines stack from the reading start (right) inside the block, so a lead line sits above the first word. Sizes: kinetic-title lead 52 px and main 124 px (Palestine draws small for its size) · side-note text 76 px, icon 124 px · checklist items 56 px, label 28 px letter-spaced · sticker 62 px · chapter title 78 px, diamond 62 px. The kinetic-title main line never wraps (keep it to about 5 words, up to 1200 px). Everything else wraps at 900 px.

## Using it well

- One kinetic element on screen at a time, and nothing over the face.
- `kinetic-title` for the hook and the 2–3 lines that carry the video. Anchor every word with `words_at`, so the text is never ahead of the voice.
- `side-note` icons: camera, list, reels, money, clock, chart, check, spark, laptop, phone, target, users, calendar.
- `checklist` replaces `list` when the steps are said one after another.
- `chapter` only at a real section start, and at most one per section.

## Motion layer (second reference, 2026-10-03)

Status: ✅ used on short-02; the creator passed its preview at gate A on 2026-10-03 (after a sync fix). Use it by default on short-form.

- Reference: "The NEW Personal Brand Strategy Dominating Social Media in 2026" by Kallaway (youtube.com/watch?v=1ilMGCxJBQY), studied from frames at 0:03–1:35 and a vidIQ scene log. The creator asked for "more motion" between the shots and the things shown.
- What defines it:
  1. **punch-ins** on the talking head: hard cuts between a base frame and ~115%, plus a slow push-in inside each shot
  2. **full-frame cutaways** on a dark accent stage (glow, faint grid, light leak) that **whip** in and out with directional motion blur, 6–10 frames
  3. **floating glass cards** (rounded, accent rim and glow, dark translucent fill) that slide up from 90% scale with an expo ease-out and keep drifting while on screen
  4. **cascades**: several cards staggered in, 8–12 frames apart
  5. a hook that changes every 1.2–2 s, a body every 3–4.5 s
- Its palette is already accent on black, so it maps onto the house colours one to one: the stage is `ink` with a `accent` glow, card rims `accent`, numbers `money`.
- Moves: `glass-card`, `cascade`, `scene` (`creative-moves.md`). The camera side (relight, punches, whips on the footage) is `workflows/camera.py`, with its numbers in `presets/tiktok/raw/camera.json`.
- Layout on 9:16: cards anchor `top` above the head; scene content sits in y 300–1000 so the captions band stays free. List scenes first in the plan, so the captions ride on top of them.

## Showreel layer (third reference, 2026-10-19)

Status: 📝 learned, not built yet. The moves below are proposals until `kinetic.py` draws them and the creator passes one at gate A. Until then, use the parts the current moves already cover (see "Use now").

- Reference: 9 Claude Opus 5.5 motion pieces on promptsmotion.com that the creator sent (ajith-io, grace-sunnyy, himanshutwtxs, utopyaszx, 0xfemyn: 15 s showreels and promos; wozu-co, deifosv: product launches; other-reality: a 2.5 min papery music video). Studied from 16-frame contact sheets of each.
- What defines it:
  1. **A cold open on one tiny thing**: a dot, a line, a cursor typing, in near silence for 0.5–1.5 s. It grows into the first big beat.
  2. **Full-bleed type**: one or two words, huge and heavy, cropped by the frame edge, entering with a motion smear or a glitch. One word per beat ("EVERY / FRAME / ON PURPOSE", "SNAP", "ORDER").
  3. **A beat every 0.8–1.5 s**, and each beat is a different technique: shape, particles, a dot grid that ripples, a chart, a 3D wireframe, a big number.
  4. **The background colour is the rhythm**: hard cuts between ink, the one accent, cream and a second flat colour.
  5. **One accent colour per piece**, on black and cream. Nothing else is saturated.
  6. **HUD texture**: tiny mono labels in the corners, a timecode or frame counter, crop marks, a faint grid, thin rules. It reads as "made by a designer".
  7. **Big live numbers** that count up with a small label under them (5,699 games played · 236 hours on court · 3,424).
  8. **A progressive headline**: the line is shown with its second half greyed, and the grey fills in on the beat ("Every site you run. / Up to date. **In one place.**").
  9. **Product beats**: one short sentence above a real UI card ("Say what should change." → "See it before it goes live." → "Then publish. You decide when."), 1.5–2 s each, with a slow dolly into the UI.
  10. **Hand-drawn annotations**: a handwritten note in the accent colour with an arrow pointing at the thing ("squash!", "follow-through", "anticipation"), over an ease graph or a screen.
  11. **The end lockup**: wordmark + accent dot ("Claude.") + a small tagline + a URL or one CTA button, held 2–3 s. The last frame is a clean poster.
  12. The long piece (music video) keeps one recurring mascot, a paper texture, and each lyric line in a dark rounded pill at the bottom with the sung word highlighted.

| Reference | House |
|-----------|-------|
| the one accent (orange, red) | `accent`; money and counts that mean money → `money` |
| black stage | `ink` with the faint grid |
| cream stage | a light cream flat, for one beat in a short, never under captions |
| giant grotesk | Palestine for Arabic and digits (no letter-spacing), Segoe UI Black for Latin |
| mono HUD labels | Segoe UI 22 px, `text` at 55%; Arabic labels with no letter-spacing |
| "Claude." lockup | «اسم القناة» + accent dot, tagline, the store URL |

**Use now** (moves that exist): open the hook on a `scene` (`title` kind) with `whip_in: false` for the full-bleed first word; big numbers with `stat` and `scene` `counter`; product beats with `flow` or `glass-card` over the screen recording; annotations with `callout`. Keep the 0.8–1.5 s beat in the first 3 s of a short, then return to the body rhythm.

**To build** (proposed moves, in this order): `type-slam` (full-bleed words, smear in, cropped), `lockup` (the end card), `hud` (the corner labels, timecode and crop marks on any scene), `progressive` (the greyed second half that fills in), `ui-demo` (sentence + UI card + dolly), `color-flip` (a hard background change on a beat). Their timing goes in `animations.md` → Showreel when they are built.
