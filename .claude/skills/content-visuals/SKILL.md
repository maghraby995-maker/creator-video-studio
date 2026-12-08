---
name: content-visuals
description: Station 2. Make the thumbnail options, the 9:16 covers, and the carousel and post designs in Canva, in the house look, and export the chosen ones to projects/<job>/visuals/.
---

# content-visuals (station 2)

The look lives in `presets/brand/default/thumbnail.md` and `social-design.md`. The Canva mechanics live in `lanes/canva/`.

**Start from the creator's pick:** `plan.md` → Thumbnails holds the concept the creator chose, their note, and any reference links or images they sent in chat. Make the options from those. With nothing there, make the concepts in the script. Show the finished options together in chat, so the creator compares them at phone size.

**From the Content program:** the thumbnail brief (concept, text, prompt drafts) goes into the piece's `claude.json` → `prep.thumb`, built on the creator's `thumb_refs` (links, notes, images in `thumb-refs/`). The image generator is a setting, `projects/_pipeline/config.json` → `thumbnail_provider`: `current` means the flow in this file; another value names the provider chosen later, and its mechanics will live in `lanes/<provider>/`. Format: content-ideas SKILL.md → From the Content program.

**Until the Canva masters exist**, render locally with `python workflows/thumbnail.py <job>` from `visuals/thumbs.json`. Its docstring has the spec. It writes one PNG per option, plus `thumbs-sheet.png` and `thumbs-phone.png` for judging at phone size. Pick the face frame from a close-up contact sheet (the raw is wide, so crop to the face). Save the creator's pick as `visuals/thumb.png` (long) or `visuals/cover.png` (short), run `python workflows/inbox.py handoff <job>` (it lands in `upload/`), and log `⛔ station 2 on canva` in RUN.md.

## Per piece

| Piece | Make |
|-------|------|
| Long video | 3 thumbnail options (A, B, C from `thumbnail.md`), plus 1 carousel and 1 post |
| Short (clip or original) | 1 cover (9:16) |

1. Take the text from `brief.md` (the draft thumbnail text) and from the script's framework section (the carousel points). If `copy.json` already exists, make sure the thumbnail doesn't repeat the title.
2. Build each design from its master (`lanes/canva/`), with the face from the pose library unless the creator asks for a frame from this video.
3. Before showing anything, export a draft PNG, scale it to 160x90 with ffmpeg, and look at it. If the text can't be read at that size, fix it first.
4. Show all the previews in one message. Commit and export only what the creator picks. Rejected sets follow `thumbnail.md` (one regeneration, then by hand).
5. Save the PNGs as `visuals/thumb.png`, `visuals/cover.png`, `visuals/carousel-01.png` … `-07.png` and `visuals/post.png`. Record the design IDs in `visuals/canva.json`.
6. Tick station 2 in RUN.md.

## Design helpers (installed 2026-10-30)

- **Thumbnails and covers since 2026-10-31: the real-face style, built for each video** with `workflows/thumbface.py` from `visuals/face.json` (rules in `thumbnail.md` → The real face). The older specs below are kept for reference.
- Thumbnails and covers render from specs with `workflows/thumbkit.py` (8 archetypes + a 9:16 `cover`; `face:` takes a pose from `assets/character-flat/`). Carousels render from a spec with `workflows/carousel.py` (one structure per slide from `social-design.md`; every type in `workflows/carousel-example.json`), or are built in Canva when the creator wants to edit them there.
- Two skills from the `example-skills` plugin (Anthropic's official bundle) help the craft: **`canvas-design`** for composition and visual hierarchy on a still, and **`frontend-design`** for polishing the HTML that thumbkit and the carousel renderer draw. Load them when a design feels generic; the brand rules in `presets/brand/default/` still win.
