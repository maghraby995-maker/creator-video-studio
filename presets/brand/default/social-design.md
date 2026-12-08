# Social designs (carousels, posts, stories)

The look changed on 2026-10-29 (the creator's carousel refs, re-coloured): light grid slides with one dark slide for rhythm, a accent cover, one accent 3D object per slide, a creator badge on top.

**Page structures (v4, approved 2026-10-29):** each slide gets its own structure, adapted from the guizang-social-card recipes, so the swipe never repeats. The markers stay fixed. Content fills at least 75% of the height. The renderer is `workflows/carousel.py` (each structure below is one slide type there). Pick by the slide's idea: interface mock (a tool) · file card on the dark slide (a file or memory) · stacked before/after (old vs new way) · two modules, one ink-filled (A vs B) · label → consequence rows (a limit or a warning) · numbered takeaway ledger on the last slide (a reason to save). Slide order and copy: `strategy.md` §5.

## Sizes

| Design | Size |
|--------|------|
| Instagram / Facebook carousel | 1080x1350, 7 slides |
| Instagram / Facebook post | 1080x1350 |
| Story | 1080x1920, text between 14% and 80% of the height |

## Grid (from *Layout Essentials*, Beth Tondreau, 2026-10-29)

A grid is derived from the material: a carousel slide holds one headline, one short line and one object, so it is a **hierarchical grid** (horizontal zones), laid on a **6-column** structure for horizontal alignment.

- **Margins:** 64 px on every side (the buffer zone). Nothing that matters sits outside them.
- **Columns:** 6 columns, 24 px gutters, inside the 952 px live area (each column 138.67 px). Text spans columns 1–6; chips and small labels snap to columns 1–2 or 5–6.
- **Zones (flowlines), 1080x1350:**

  | Zone | y (px) | Holds |
  |------|--------|-------|
  | Marker band | 48–140 | badge (right), page number (left): same place on every slide |
  | Head zone | 190–470 | eyebrow + headline (2 lines max) |
  | Line zone | 490–620 | the one supporting sentence, with one marked phrase |
  | Image zone | 640–1240 | the object and the rings, centred on the column axis; chips on columns 1–2 / 5–6 |
  | Foot band | 1260–1300 | «اسحب ←» or the CTA |

- **Baseline:** 8 px. Type sizes and line heights are multiples of it.
- **Two faces:** Palestine for the headline and the eyebrow; Readex Pro (500-600) for the line, chips, page number, badge and foot (font home: `default-overlay-style.md`).
- **Type scale, three sizes only** (hierarchy by size and space, not by many styles): headline 96 (cover 160–190), line 40, small 30–34. Eyebrow uses the line size in accent.
- **One dominant element per slide** (principle "Make Your Point"); the rest supports it. Empty space is part of the design ("Communicate Using Space"): never fill the image zone edge to edge.
- **Markers stay put** (page number, badge, foot) so the eye learns the system; the content moves.
- **Pacing:** vary the object size and position slightly across slides and switch one middle slide to dark, so the swipe has rhythm ("Pacing Sets the Tone"). Break the grid once, on the cover only (the object may bleed off the edge).
- **Colour as information:** accent = the key idea, light accent marker = the phrase to remember, green = a result or money. Nothing else is coloured.

## Look

- Light slides: `paper` (#D1DAE8) with a light accent 54 px square grid and light grain. Dark slide: ink with a accent glow. Cover: accent gradient.
- Badge: the name and the handle @{{HANDLE}} only, top right. No disc, no letter mark, no photo (the creator, 2026-10-29: «ملهاش لازمه»).
- One 3D object per slide from `assets/3dicons/accent/`, on two thin light accent rings, with a soft accent shadow. Pick the object that says the slide's idea without words.
- Up to two white chips (one or two words each) beside the object.
- Headline at most 8 words, one part in accent. Arabic letters only; a tool name may stay Latin inside a light accent marker.
- Last slide: one ask (save, send, or watch the full video), with the bookmark object for «احفظ».
