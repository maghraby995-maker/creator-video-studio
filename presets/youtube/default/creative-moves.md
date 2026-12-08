# Creative moves vocabulary

`graphics-plan.json` → `move` must be one of these.

| move | Use | Anchor |
|------|-----|--------|
| `blue-card` | key point, 2 to 8 words | lower-left |
| `title` | section title | center |
| `list` | 2 to 4 bullets revealed on the spoken word | right |
| `number` | a single stat, count-up | center |
| `callout` | an arrow or box on something in frame | follows target |
| `broll` | cutaway (via broll-gen, opt-in) | full |
| `captions` | short-form only, the top layer | lower-third |
| `kinetic-title` | the hook line or a key statement, built word by word as it's said | low-left |
| `side-note` | a supporting point on the empty side, with an icon that draws itself | low-left |
| `checklist` | 2 to 5 steps or options; items tick as the next one is said | low-left |
| `sticker` | an aside, a twist, or "but…": a tilted prism card with a pin | left |
| `chapter` | a numbered section start (at most one per section) | low-left |
| `glass-card` | a supporting point as a floating glass badge: accent orb icon, text, sub | top (short) / low-left |
| `cascade` | 2 to 6 options as glass pills cascading in on the spoken words (`items_at`) | top (short) / low-left |
| `scene` | a full-frame accent cutaway that whips in and out (`kind`: counter, chat, week, title, chapter, comments), 2 to 5 s. `chapter` is the topic divider (`فاصل`). `comments` is a comments hook: viewers' comments landing on a glass comment sheet, names blurred, up to ~7 s, and `"whip_in": false` opens the video on it (short-08) | full |
| `subscribe` | the subscribe call: the 3D character beside a channel card, a cursor clicks «اشترك» and the bell (`presets/youtube/screen-pip/`) | bottom left / right |
| `flow` | a diagram that draws itself: 2 to 4 steps (icon + words) joined by drawn arrows, each step on its spoken word (`items_at`) | low-left / low-right |
| `versus` | two options side by side, their pros and cons revealed on the words with a drawn tick or cross | low-left / low-right |
| `callout` | a hand-drawn marker loop around something on the screen (`box` in frame pixels: `pip.py --where`), optional tag | the thing |
| `stat` | a glass card whose number counts up to the spoken figure | low-left / low-right |

`kinetic-title` to `chapter` are the kinetic layer; `glass-card`, `cascade` and `scene` are the motion layer (2026-10-03, see `kinetic-style.md` → Motion layer). All are drawn by `graphics-build/kinetic.py`. Their look is in `kinetic-style.md`, and their timing in `animations.md` → Kinetic. Status: ✅ approved by the creator on 2026-09-30 and used on episode-01. **They are the default for new videos.** Use `blue-card`, `list`, `number` and `title` only when a kinetic move doesn't fit.

Bigger looks (`vox-collage`, `liquid-glass`) are used only when named. Each has its own preset folder.
