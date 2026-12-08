# Animations

| Phase | Duration | Ease |
|-------|----------|------|
| in | 0.35 s | ease-out cubic, 40 px slide + fade |
| hold | per the plan | — |
| out | 0.25 s | ease-in cubic, fade |

Text reveal timing lives in `text-animation/`. Title cards live in `titles/`.

## Kinetic

These are for the kinetic moves (`kinetic-style.md`). Every element animates on its own, and `kinetic.py` mirrors these numbers.

| Motion | Duration | Ease | Detail |
|--------|----------|------|--------|
| word pop | 0.34 s | overshoot `cubic-bezier(.34,1.56,.64,1)` | from 60% scale and 18 px low; fully visible at 40% |
| word timing | — | — | each word pops on its spoken word (`words_at`, 0.10 s early). Without anchors, 0.07 s apart |
| draw (icons, rules, ticks, underlines) | 0.45 s (underline 0.40 s) | in-out `cubic-bezier(.65,0,.35,1)` | the accent stroke starts 0.18 s after the rest |
| checklist item | 0.34 s | overshoot | slides in 44 px from the right; the previous item's badge becomes a tick |
| sticker | 0.45 s | overshoot | from 50% scale, 10° past its tilt; the pin pops 0.16 s later |
| chapter diamond | 0.42 s | overshoot | spins in 90° from 30% scale; the rule draws at 0.18 s, the title at 0.30 s |
| exit (all) | 0.22 s | ease-in | fade, 10 px up, to 94% scale |

## Motion layer

For `glass-card`, `cascade`, `scene` and the camera layer (`kinetic-style.md` → Motion layer). `kinetic.py` and `camera.py` mirror these numbers.

| Motion | Duration | Ease | Detail |
|--------|----------|------|--------|
| glass card in | 0.50 s | expo out `cubic-bezier(.16,1,.3,1)` | from 70 px low and 86% scale; the icon draws 0.12 s in, words pop on `words_at` |
| drift (cards, cascades) | the whole hold | linear | 14 px up and +2.5% scale |
| cascade pill | 0.44 s | expo out | slides 70 px in from its column's side at 82% scale; the previous pill dims as the next lands |
| scene whip | 8 frames (0.27 s) | in-out cubic `cubic-bezier(.65,0,.35,1)` | in from the right, out to the left, 16-sample motion blur over a 180° shutter; the footage pans with it |
| scene push | the whole scene | linear | the stage scales 100% → 105% |
| counter | to the spoken number | cubic out | the bar shrinks with it; the chip pops at 0.25 s |
| punch-in | instant | — | 115% about the face, toggled at each jump cut and at `camera.src.json` → `punch_at` words |
| push-in drift | each shot | linear | +0.6% scale per second |

## Motion timing (approved 2026-11-02)

From iart-ai/motion-skills (docs/research_notes/motion-skills/NOTES.md §2-4). `kinetic.py` and `screen-build.py` mirror these numbers.

| Motion | Duration | Ease | Detail |
|--------|----------|------|--------|
| structure lead | 6 frames (0.20 s) before its word | — | list items, flow nodes, chat bubbles, versus rows, pills; an item whose text holds a number lands on its word; title words stay on theirs |
| line-mask title | 0.62 s | expo out | divider (scene `chapter`) title and label rise from 110% through a mask, no word pops: the calm register |
| follow-through | icon 0.62 s from +0.06 s, sub-line 0.55 s from +0.14 s | expo out | a glass card's orb rises 30 px from 86% scale and its sub-line 20 px with a fade, settling after the card |

## Motion craft (read 2026-12-05, not built yet)

From LottieFiles/motion-design-skill (MIT): the rules we didn't have yet. Plan and review against them now; `kinetic.py` adopts a row only after it's proven on a real job and the creator approves it. Our register is **Energetic** (overshoot 15–30%, quick 0.10 / standard 0.18 / slow 0.30 s), which the overshoot moves above already match: keep every new move in it.

| Rule | Number | Applies to |
|------|--------|------------|
| one origin | every part of one graphic enters from the same side (RTL: the right) | checklists, cascades, flows |
| stagger budget | an unanchored stagger totals ≤ 0.5 s; shorten the gap instead of letting it run long | the 0.07 s word fallback, list builds |
| density | with 3+ elements, at most a third are moving in the same frame; one settles as the third starts | scenes, glass cards with orb and sub-line |
| stillness | 0.10–0.20 s with nothing moving after a graphic settles, before the next one starts | back-to-back graphics |
| exit ratio | exit = 65–75% of its entrance (glass card: 0.50 s in → 0.33–0.38 s out, not 0.22 s) | heavy elements |
| distance | 100 px = 1.0×, 200 px = 1.3×, 400 px = 1.6×; no unbroken move over a third of the frame | slides, whips |
| anticipation | 0.10–0.20 s back-move of 10–20% of the main one, the other way | stickers, chapter diamond, CTA |
| arc | 10–20 px sideways at the path's midpoint instead of a straight slide | stickers, orbs |
| counter-motion | the footage or background moves the other way at 20–30% of the hero's speed | scene whip, type-slam |
| no fade-only | a graphic that carries a point enters with position or scale, never opacity alone | every entrance (exits may fade) |

## Showreel (reference numbers, not built yet)

Measured from the 2026-10-19 references (`kinetic-style.md` → Showreel layer). `kinetic.py` copies these when the moves are built.

| Motion | Duration | Ease | Detail |
|--------|----------|------|--------|
| beat length | 0.8–1.5 s | — | the first 3 s of a short; the body keeps 3–4.5 s |
| type-slam in | 6–8 frames | expo out `cubic-bezier(.16,1,.3,1)` | from 130% scale and a 40 px horizontal smear; the word overflows the frame by 5–10% |
| colour flip | 1 frame | — | on the beat; never two flips in under 0.8 s |
| count-up | to the spoken number | cubic out | the label lands 0.15 s after the number starts |
| progressive fill | 0.30 s | in-out cubic | the grey half goes to `text` from right to left |
| lockup | 0.5 s in, 2–3 s hold | overshoot on the dot | the wordmark first, the dot pops 0.12 s later, the tagline 0.25 s later |
