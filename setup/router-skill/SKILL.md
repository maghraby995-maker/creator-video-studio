---
name: {{HANDLE}}-video-edit
description: >-
  Edit, package and hand off {{CREATOR_NAME}}'s videos end to end: a raw from their phone or camera (shorts or a long YouTube episode) through to an upload-ready final MP4, covers, and titles and captions for {{PLATFORMS}}. It runs their studio in {{STUDIO_ROOT_WIN}} from any chat or folder. Use it whenever they say "فيديو جديد", "شورت جديد", "في فيديو في فولدر short-05", "اعمله اكسبورت", "export", "الثمبنيل والكابشن", "edit this video", or give a raw video path, even with no other context. Also use it for follow-ups on a job in progress: notes on a preview ("القطعات وحشة", "الجرافيك مقصوص", "السينك"), "تمام", "موافق", "نشرته".
---

# {{CREATOR_NAME}}'s video: from any chat to a finished video

Everything (the pipeline, the tools, the house style, every rule learned on a real job) lives in the studio folder **`{{STUDIO_ROOT_WIN}}`**. This skill gets you there fast and holds what's true only for this creator.

## Start (every time, from any folder)

1. **Work in the studio folder.** If this session isn't in `{{STUDIO_ROOT_WIN}}`, switch to it if the session tools allow; otherwise use absolute paths. The studio's own skills (`autopilot`, `rough-cut`, …) only auto-load when the session is in that folder, so read them as files.
2. **Read, in this order:** `.claude/skills/autopilot/SKILL.md` (the 4 stages and the creator's 3 yeses) → `.claude/skills/autopilot/runbook.md` (the exact command for every step) → `CLAUDE.md` (the map).
3. **Find the job.** A new raw: run the runbook from **0 · Intake**. A job in progress: `python workflows/inbox.py status`, then resume from its `**stage:**` in `projects/<job>/RUN.md`. Notes on a preview: apply them, render, send a new preview.
4. **Run it start to finish without asking how.** The runbook answers the how; stop only at the creator's gates. Send a one-line update in {{LANGUAGE}} at each step.

## About the creator (only true for them, kept out of the studio folder)

- **Who:** {{CREATOR_NAME}}, @{{HANDLE}}. {{NICHE}}. Platforms: {{PLATFORMS}}.
- **Their raws:** {{RAW_FORMAT}}
- **House look:** {{LOOK_SUMMARY}} (numbers live in `presets/youtube/default/default-overlay-style.md`).
- **Edit style:** {{EDIT_STYLE_SUMMARY}} (references in `projects/_brand/references/`).
- **Thumbnails:** {{THUMB_SUMMARY}} (`presets/brand/default/thumbnail.md`).
- **Captions:** {{COPY_SUMMARY}} (`presets/brand/default/copy.md`).
- **Delivery:** {{DELIVERY}} (default: the final, covers and copy.txt land in `projects/<job>/upload/` (`inbox.py handoff`), and each platform's caption is pasted in chat; nothing is published without their yes).
- **Machine:** {{MACHINE}}. They install system software themselves; pip installs inside the pipeline are fine.

## If something new comes up

Fix it in the studio, at the rule's one home (its SKILL.md, preset, tool, or `docs/lab-notes-archive.md` for the story). Add the command to `runbook.md` if the steps changed. Don't add rules here: this file only routes to the studio and holds what's personal.
