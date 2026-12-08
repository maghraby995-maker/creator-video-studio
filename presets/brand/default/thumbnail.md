# Thumbnails and covers: the «الدليل» design language

Set 2026-10-29 after studying the top Claude / AI-editing thumbnails (57K-2M views) and Kallaway's packaging method. One idea runs through it: **every thumbnail carries real proof** (a frame from the finished video, the actual command, a real number), because a generic object says nothing in the 0.2 s a viewer gives it. The renderer is `workflows/thumbkit.py` (spec in, PNG out); the eight reference examples are `projects/_brand/thumb-language/` (`examples.json`, `examples-sheet.png`).

## Sizes and safe zone

| Use | Size | Safe zone |
|-----|------|-----------|
| YouTube long | 1280x720 | keep everything out of the bottom-right 200x80 (duration badge) and the bottom-left corner (chapter and progress markers) |
| Shorts, TikTok, Reels cover | 1080x1920 | text between 25% and 65% of the height, clear of the platform UI |

## Tokens

- **Grounds (three only):** `night` ink #0B0F19 with a accent glow and a faint 48 px grid (default: tools, AI, results); `paper` #D1DAE8 with a light accent grid (steps, lists, lessons); `accent` gradient (series launches, announcements).
- **Colour carries meaning:** light accent/accent = the idea or the verdict; green = good, money, after; grey = the old way, before. No red, no other colours.
- **Type:** the house font only, four sizes only: verdict 210, head 150, sub 92–118, label 40. Two tones per thumbnail (white + light accent on night; ink + accent on paper).
- **Text stroke:** every headline has a 10 px ink stroke under the fill (white stroke on paper), so it reads on any background.
- **Paper frame:** paper thumbnails get a 12 px accent inner frame, so they don't melt into YouTube's light theme.
- **Words:** 2–4 big words, plus at most one label. The text never repeats the title: the title is the promise, the thumbnail is the verdict or the feeling.
- **Layout:** 56 px margins. Text starts on the right (Arabic reading start); the proof sits on the left third. Before/after: before on the right, after on the left.

## Components

| Component | Use |
|-----------|-----|
| Proof window | a real frame from the finished video in an app window (accent border, 3-dot bar, glow), tilted toward the text |
| Timeline | a bold editing timeline (3 tracks, a cut, a playhead): the proof for editing videos when a real frame is too detailed to read at 120 px |
| Terminal | the literal command the viewer will type («فيديو جديد»), with a accent cursor |
| 3D object | one or two from `assets/3dicons/accent/`, as support, never as the only proof |
| Hand-drawn arrow | light accent, from the claim to the proof |
| Green underline | under the word that is the win |
| Accent strike | across the old way |
| Pill / ink bar | the one label |
| VS disc | accent circle between two options |

## The eight archetypes (pick by the video's idea)

| # | Archetype | When | Parts |
|---|-----------|------|-------|
| 1 | الحكم (verdict) | a tool replaces a job | question + one-word verdict + proof window («المونتير؟ خلاص.») |
| 2 | الأمر (command) | how the system works | headline + terminal with the command → proof window |
| 3 | قبل/بعد (split) | a visible transformation | grey before / vivid after, accent divider, one line |
| 4 | الرقم (number) | a result, price or count | one real number, huge + unit + label + proof |
| 5 | مقابل (versus) | a choice between two | two objects, the loser grey, VS disc, a question on top |
| 6 | الخطوات (steps) | a tutorial or list (paper) | headline + three numbered cards with objects |
| 7 | السؤال (question) | a search question, word for word | the question + label + two objects that answer it |
| 8 | الغلطة (mistake) | "you're doing it wrong" | the old way struck through + the right way in accent |

A channel page should show at least three archetypes in any row of six videos, so it looks like one system without looking repeated.

## The tool-color look (long-06, 2026-11-06: the creator's pick)

The creator's references (Pinterest, 2026-11-06) and pick: one dominant color, the tool's own (Claude orange `#D97757`
for Claude); the tool's logo as a big glossy 3D app icon beside the face; the creator's real face big and bright on one
side with a rim light in that color; the tool's interface blurred behind, tinted; a 2-line headline on the other side
(white line + the key words in a box of the dominant color), in the house font. At most 3 elements.
- **The face is never generated.** An AI image model redraws the face («ملامحها باظت»): crop the real frame first so the
  face sits where it belongs, then have the model edit only the background, the icon and the rim light
  (prompt: "THIS IS AN EDIT, NOT A NEW PERSON … keep my face 100% identical"). No text in the image; the Arabic headline is ours.
- The text adds to the title (title «كلود كود في المونتاج والتسويق», thumbnail «من غير / مونتير»).
- How it runs here (the creator's Gemini app in Chrome, the skill's API quota is 0): `~/.claude/CLAUDE.md` → Thumbnail skill.

## Faces

**The flat character** (`assets/character-flat/`, 14 transparent poses + face crops, approved 2026-10-29) is the face option: it carries emotion like a real face without a photo. Use it as the third element in any archetype, on the side opposite the text, face at least 35% of the height. Pose by meaning (README there).

**The real face (2026-10-31, long-05, replaces faceless):** the creator found the character/faceless thumbnails «بسيط و وحش مش زي الناس» and sent two references (a creator cut out big, platform icons chained into a glowing Claude logo; a face on a dark grid with a Claude glow). The approved style, fixed: the creator's own face cut out (rembg `birefnet-portrait`), a big glowing hero object behind the head, the tools as app-icon tiles around, tilted windows of real work behind, a dark grid, one 3-5 word line in a accent-bordered box with its key word coloured.

**Same style, built for each video (the creator, 2026-10-31: «كل مره بيتعمل بطريقه للفيديو نفسه بس خلينا بنفس الستايل»).** Nothing is reused from the last video except the style. Per video: the face frame whose expression fits the line (surprised, smiling, serious; a real frame, never an AI-edited face); the hero = the video's main tool or idea (Claude only when the video is about Claude; a 3D object or a real number otherwise); icons = only the tools named in this video; screens = frames of this video's own screen; the line = the creator's words from this video, not repeating the title; the layout (`center`, `left`, `right`) chosen for the idea, and the archetypes above still apply as the idea. Two or three options a video, each a different layout or line. Tool: `workflows/thumbface.py` (spec in its docstring, logos in `assets/logos/`). Film 3 silent expressions at every shoot (surprised, smiling, pointing): talking frames always catch the mouth open.

The creator chose faceless thumbnails on 2026-10-29. The research case for faces stands (8 of the 10 top thumbnails studied used one; faces commonly lift CTR in tutorial niches), so archetype 3 (split) keeps a version with the real before/after frames, and a face option is worth one A/B test on the long video.

## Testing

Make three archetypes per long video and run them in YouTube's Test & compare. Check every option at phone size: the sheet renders a 240x135 copy and a 120x68 copy next to each; at 120 px the subject and the big words must still read (the 120 px test, 2026-10-29). Check it on both YouTube's light and dark themes. Numbers on a thumbnail must be real (`voice.md`): never a guessed figure.

## Font fallback

The house font must be uploaded to Canva once (Brand Kit → Fonts, which needs Canva Pro). Without it, use **Lalezar** for Arabic headlines and note "font fallback" on the option. *Starting value.*
