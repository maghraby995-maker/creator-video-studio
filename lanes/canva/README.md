# Canva lane (station 2: visuals)

Everything here is ⚠️ until it runs on a real job. The look comes from `presets/brand/default/`. This file only says how to drive Canva.

## Facts checked 2026-09-29

- The Canva connector works. The account has **no Brand Kit**, so `create-design` can't produce on-brand designs, and per-piece AI generation drifts from the house look.
- `upload-asset-from-url` only takes a **public HTTPS URL**. Local frames and PNGs can't be sent directly.
- `edit-design` changes stay in a draft until committed, and the tool requires the creator's approval before a commit.

## Masters, then copies

The house look is built **once** as master designs, and every piece is a copy of a master:

| Master | Size | Editable parts (named elements) |
|--------|------|--------------------------------|
| `thumb-long` | 1280x720 | headline, highlight word, face image, series badge |
| `cover-9x16` | 1080x1920 | headline, face image |
| `carousel` | 1080x1350 x 7 | headline per slide, slide number |
| `post` | 1080x1350 | headline, sub-line |

The master design IDs live in the global `~/.claude/CLAUDE.md` (account-specific). The creator builds the masters, or approves generated drafts that are then fixed by hand. They teach Canva, so their hand version wins.

## Per piece

1. `copy-design` from the master, then `read-design` on the copy to get the element locator IDs.
2. `edit-design` with `keep_open`: use `find_and_replace_text` for the headline and badge, and `update_fill` for the face image.
3. Show the returned preview to the creator. Commit only after their yes, and `cancel` otherwise.
4. `export-design` as PNG and save the file into `projects/<job>/visuals/`. The export URL is temporary, so re-export at publish time instead of storing it.
5. Record every design ID in `projects/<job>/visuals/canva.json`.

## Getting a face image in

- **Pose library (default):** the creator uploads 6–10 cut-out reaction poses to Canva once, and each piece picks one by name.
- **A frame from this video (⚠️):** extract it with ffmpeg, upload it to Drive (`create_file` with base64, then `share_file` so anyone with the link can view), and pass its direct-download URL to `upload-asset-from-url`. This is unproven, because Canva may reject Drive's redirect.
