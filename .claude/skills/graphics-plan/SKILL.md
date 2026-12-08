---
name: graphics-plan
description: Step 5a. Read the graded cut and the transcript and write projects/<job>/graphics-plan.json, which lists every graphic, when it appears, and which preset move it uses.
---

# graphics-plan

1. Read the preset's `default-overlay-style.md` and `creative-moves.md`. The basic tier is the default. Bigger looks are used only when the user names them.
2. Walk `transcript/words.json` on the **cut** timeline (source times mapped through `cuts.json`).
3. Write `graphics-plan.json`:

```json
{
  "job": "<job>",
  "format": "long-form",
  "graphics": [
    { "id": "g01", "start": 4.20, "end": 7.80, "move": "blue-card", "text": "...", "anchor": "lower-left", "sfx": "whoosh-in" }
  ]
}
```

Times are in seconds on the cut timeline. `move` must name an entry in `creative-moves.md`. On short-form, add one `{"id": "captions", "move": "captions"}` entry, and it is built as the top alpha layer.

4. Check that graphics do not overlap in the same anchor, and that there is a 0.3 s gap or more between cards.
5. A card's text pops on its `words_at`, so start the card on its first `words_at` word (at most ~0.5 s before it). A card that arrives seconds before its words sits empty on screen (short-014: up to 3 s of a bare icon).
6. Short-form hook (the first 3 s): open on a full-bleed word or the payoff itself, not on an empty stage, and change something every 0.8–1.5 s (`kinetic-style.md` → Showreel layer → Use now). Then drop to the body rhythm.
7. When a scene would start within ~2 s after a jump cut, start it at that cut, with nothing in between: a cut back to the face and a second cut into the scene reads as a stumble («خش بالانيميشن علي طول», short-014). Story: archive#punch-mid-phrase.

## Tool

Write `graphics-plan.src.json` anchored to word numbers from `words.json`. Then `python .claude/skills/graphics-plan/plan-from-words.py <job>` converts it to cut-timeline seconds in `graphics-plan.json`.
