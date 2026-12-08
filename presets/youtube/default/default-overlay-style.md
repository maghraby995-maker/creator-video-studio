# Default overlay style (basic tier)

These values are the house look, taken from @{{HANDLE}} on TikTok (checked 2026-09-29): dark and moody, with purple rim light, white headlines with accent highlights, and green for money. This file is the one home for these numbers. Tune them here.

**The house colours are the brand colours, and nothing else** (the creator, 2026-09-30). `ink` is the dark base and `light accent` a light accent tint; no yellow, orange, teal or rainbow. The prism clip is tinted accent wherever it shows.

## Colours

| Token | Value | Use |
|-------|-------|-----|
| ink | `#0B0F19` | card base under the background video |
| accent | `#3B82F6` | primary accent: card border glow, labels, list bullets |
| light accent | `#BFDBFE` | secondary text, sub-lines, name-tag script |
| highlight | `#60A5FA` | highlight word (`[y]` markup) on dark footage; on a bright background use `accent` |
| money | `#22C55E` | any money figure (جنيه, $, profit) |
| text | `#FFFFFF` | headline text |

## Card

- **Fill:** the `assets/backgrounds/prism-leak.mp4` loop, darkened to 55% under an `ink` wash at 70%, so text stays readable over the light leak.
- **Border:** 2 px accent at 60%, plus a accent outer glow (0 0 40px, 35%).
- **Corners and padding:** 24 px radius @1080p, padding 32 / 40 px.
- **Size:** max width 860 px, so cards stay clear of the speaker's face in a centre-right framing.

## Type

| Token | Value |
|-------|-------|
| font (Arabic + digits) | `assets/fonts/HouseFont.otf`, restricted with `unicode-range` to Arabic and 0-9 |
| font (small text) | `assets/fonts/readex/ReadexPro.ttf` (Readex Pro, OFL, weight 500-700) for text 40 px and under on stills: carousel chips, body line, page number, badge, «اسحب», thumbnail pills and labels. Palestine stays for every headline, verdict and number (the creator approved it on 2026-10-29 after a side-by-side) |
| font (Latin, punctuation) | Segoe UI Bold. Palestine's Latin glyphs are empty and its comma renders blank (tested 2026-09-29) |
| script | **Arabic letters only on screen**: English terms are written the way they're said (دروب شوبينج, كانفا, 100 دولار), so RTL and LTR never mix. The spellings live in `transcript-corrections.json` (the creator, 2026-09-30) |
| outline | **none**. No text stroke; readability comes from a soft `ink` shadow (the creator, 2026-09-30) |
| headline | 64 px @1080p |
| sub-line | 40 px @1080p, light accent |
| label | 36 px @1080p, highlight |
| number | 120 px @1080p, money or highlight |

## Timing

- Minimum on screen: 1.5 s, plus 0.25 s per word over 6.
- Minimum gap between cards: 0.3 s.
- Anchor for this framing: `left` (x 96 px, vertically centred in the upper two thirds).

## Full-frame moments (`title` move)

The background video fills the whole frame at 100% under a 40% ink wash, with the title centred. Use this only for section breaks, 1.5 to 2.5 s long.
