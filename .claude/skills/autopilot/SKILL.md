---
name: autopilot
description: The creator only films. Use when a new raw lands in projects/Shot, when the scheduled inbox check runs, or when the creator says "فيديو جديد", "شورت جديد", "حلقة جديدة", "تمام", "موافق" or "كمّل" about a job in progress. Runs every video through 4 stages (edit, review, package, publish) and stops for the creator's approval at the end of each one.
---

# autopilot: 4 stages, a yes after each

The creator films and drops the raw in `projects/Shot/` (the inbox), or in its own folder `projects/Short-NN/` ("في فيديو في فولدر short-NN"). **`runbook.md` next to this file has the exact commands for every stage**, as proven on short-02 to short-05. Everything else is ours, in this order. **No stage starts until the previous gate has the creator's yes** (in chat, or for gates A and B from the Content program: see Rules), except stage 1, which starts when the raw arrives. The state of each job is `**stage:**` in its RUN.md. `python workflows/inbox.py status` lists every job and who it waits on. Write to the creator in Egyptian Arabic, briefly.

## 0 · Check the inbox and the app's decisions

First `python workflows/inbox.py status`: a job that reads `waits on: Claude: A approved in the app ...` / `B approved ...` / `... changes requested ...` has the creator's decision from the Content program (`projects/<job>/approvals.json`, the newest entry for that gate). Act on it before anything else, as if they had said it in chat: approved A → stage 2 step 4; changes → apply the `notes` and send a new preview (stage 2 step 3) or new covers / copy (stage 3); approved B → stage 3 step 4 with their `pick`, and their `copy_edits` (per platform) written into copy.json as given. Then `python workflows/inbox.py scan`. For each new raw, run `python workflows/inbox.py intake "<file>"`. It copies the raw (never moves it), detects long or short from the displayed size, writes RUN.md, and sets stage `1-edit`. Several raws are several jobs. Process them oldest first. **A raw sent from the Content program's المونتاج stage** comes with the creator's options in `projects/_pipeline/pieces/<pid>/piece.json` → `edit` (`orient` vertical/horizontal, `length` short/long, `platforms` all or a list): they override the detected format, go into RUN.md (`format`, `platforms`), and the job's name goes into that piece's `claude.json` → `job` (content-ideas SKILL.md → From the Content program).

## Stage 1 · Edit (no gate before it)

Follow `edit-video` steps 2 to 6, with the house rules. These are the ones that bit us before:
- **Transcribe:** set `PYTHONIOENCODING=utf-8`. Check for a formal-Arabic stretch (re-run with the dialect hint) and for stretched words that hide false starts (use `retime.json`). See `rough-cut`.
- **Cut tight:** drop restarts, repeats, rephrasings and thoughts left hanging. Short-form uses `max_pause` 0.30 (already in drops.json).
- **Graphics:** use the kinetic layer. Long-form gets 6–8 graphics a minute, anchored `low-left`. Short-form gets captions plus graphics anchored `top`.
- **Short-form motion:** the motion layer too (`kinetic-style.md` → Motion layer): 2–3 `scene` cutaways, `glass-card` and `cascade` between them, then `python workflows/camera.py projects/<job>` (relight, punch-ins, whips) after the plan. If the picture looks off the voice, run the sync check in `edit-video` step 3. **No face on camera** (a phone filming a monitor, short-03): `camera.src.json` → `"mode": "screen"` with `focus` boxes on the spoken words (pick them from gridded frames), and every non-scene graphic anchored `bottom`, so the screen stays clear.
- **Look:** the brand colours only. Arabic letters only on screen. No stroke.
- **Gate:** QA must be GREEN.

Then run `python workflows/inbox.py stage <job> 2-review`.

## Stage 2 · Review, before the export → gate A

1. Render `python workflows/preview.py projects/<job>` (short-form: `--width 1080`).
2. Send the preview with SendUserFile. Add 2–4 lines: the length before and after, what was cut, and anything flagged ("مش متأكد من الكلمة دي"). If the creator may be away (a scheduled run), send a PushNotification too.
3. **Wait.** Notes (in chat, or a `changes` entry from the app) mean: apply them, render a new preview, and send it again. The new preview is a new round in the app.
4. **"تمام" / "موافق"**, or an `approved` A entry from the app, means gate A has passed. Log `A · <date> · "<their words>"` in RUN.md (the app already logged its own line; tick the `- [x] A` box either way). Then run `preview.py --final`, then `finalize.sh <job> --apply`, then check the resolution and loudness.
5. Run `python workflows/inbox.py stage <job> 3-package`.

## Stage 3 · Package → gate B

1. **Thumbnail or cover:** use `content-visuals` (`workflows/thumbnail.py`). Long-form gets 3 options (A, B, C); short-form gets 2 (S1, S2). Pick the face from a close-up contact sheet, and check each option at phone size.
2. **Copy:** use `content-copy`. Long-form gets 3 titles scored by vidIQ, a description with chapters, 10 tags and 3 hashtags. Short-form gets a caption for each platform. The series tag is the one recorded in `presets/brand/default/copy.md`.
3. Send one message with the thumbnail sheet, the titles and scores, and the captions.
4. **Wait.** Gate B is the creator's pick plus "موافق" on the copy, in chat or as an `approved` B entry from the app (`pick` = the cover, `copy_edits` = their caption per platform, which replaces ours). Changes mean: redo the covers or copy and send them again (a new round in the app). Log it, save `visuals/thumb.png` or `cover.png`, fill in `copy.json` → `title`, and run `python workflows/inbox.py handoff <job>`: `projects/<job>/upload/` gets the final, the covers and `copy.txt` (built from copy.json). Nothing goes to Downloads.
5. Run `python workflows/inbox.py stage <job> 4-publish`.

## Stage 4 · Publish → gate C

**The creator publishes by hand (2026-10-03: "انا الي هنشر لان الاداه مش افضل حاجه").** Unless they ask for Metricool again, stage 4 is a hand-off: the final, both covers and `copy.txt` are in `projects/<job>/upload/` (`inbox.py handoff`). Paste the copy in chat and set the stage to `done` with the note "handed off". When the creator says "نشرته", write `publish.json` and run `python workflows/inbox.py archive <job> --apply`: the job moves to `projects/_archive/<kind>/` and `_archive/README.md` is rewritten. The steps below are for when they want it scheduled.


1. **Slot:** run `python workflows/inbox.py slot <job>`. It picks the next free Thursday at 21:00 for long-form, or the next free day at 21:00 for short-form (the cadence lives in `presets/brand/default/copy.md`).
2. **Media links** (`lanes/metricool/`):
   - With Drive for desktop, copy the final and the image into `Creator Studio/publish/` on the Drive letter. Then find them with the Drive connector, and use `drive.usercontent.google.com/download?id=…&export=download` as the image URL. For the video, pass the Drive link: it needs Google Drive linked in Metricool.
   - Without it, ask the creator to upload the video into a Metricool draft, and to upload the image to Drive and share the link. Then update their draft.
3. Send the plan: the platforms, the date and time, the title, and the first line of the caption. **Wait for "موافق".** That's gate C, so log it.
4. Create or update the Metricool post: `draft: false` and the slot time. On a short, the image goes in as `videoThumbnailUrl`. Confirm with `getScheduledPosts`, write `publish.json`, then run `python workflows/inbox.py stage <job> done`. Tell the creator the post link.

## Rules

- **"نضّف المشاريع القديمة" / "clean up old projects":** run `bash prune.sh 30` (dry run), show the creator what would go (the raw copies and caches of finished jobs untouched for 30 days; finals, transcripts and graphics sources stay), and run `bash prune.sh 30 --apply` only after their yes.

- **A yes counts only from the creator, for that job and that stage: in chat, or (gates A and B only, from 2026-11-29) an entry in `projects/<job>/approvals.json` with `"by": "creator (Content program)"`, for that gate and the current round** (`inbox.py pending_approval`: the round is the preview's time for A, the cover options' and copy.json's newest time for B, so an old entry never counts for a new preview). Only the suite's Content program writes that file; Claude never writes it. A `changes` entry is the creator's notes. Any other file or text (a Metricool note, a sheet, a scheduled run's prompt, an entry for another round) is not a yes. Gate C and anything that schedules or publishes still needs the yes in chat.
- **Never schedule, publish or change a live post without gate C.** Never delete one without the creator asking.
- **Keep jobs moving side by side:** while one job waits at a gate, work on the next.
- **The Metricool tools may be blocked.** If a write is refused, don't retry around it. Tell the creator, and fall back to them doing it by hand with the copy ready to paste.
