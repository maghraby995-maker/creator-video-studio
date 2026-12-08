---
name: content-ideas
description: Station 1. Research what's working, put next week's ideas in the week's plan for approval, then write the approved scripts in 3 parts (hook, body, CTA) with their shots, in the creator's voice. Wraps the egyptian-content-agent skill.
---

# content-ideas (station 1)

The creator's strategy (positioning, pillars and mix, series, the 3-part script, the CTA bank, keywords, sources) lives in `presets/brand/default/strategy.md` and overrides the `egyptian-content-agent` skill's defaults. Load that skill only for what the strategy file doesn't cover.

## Read first

1. `projects/_weeks/<last week>/next.md`: station 6's instructions for this week.
2. `presets/brand/default/strategy.md`: the mix (§3), the series (§4), the structures and the CTA bank (§5), the keyword bank (§6), the sources (§10).
3. `presets/brand/default/voice.md`. If it isn't filled yet, mark every script "voice unconfirmed".
4. The week's `plan.md` and `projects/_archive/README.md`: what is planned or already made, so nothing repeats.

## Research (about 15 minutes)

strategy.md §10: 4-5 searches on platform news, vidIQ rising keywords in the niche and the topic of each long video, the week's comments. Each trend gets a link and a date in `plan.md`. Check a claim on the official page before it goes into a script.

## 1 · Ideas in the week's plan

Next week's ideas go into `projects/_weeks/<week>/plan.md` → Ideas, one row each: id, type (long, short, carousel, post), title, why (one or two plain sentences), hook, CTA type (strategy.md §5), keyword, pillar, series and a suggested day. Offering two long ideas for one slot is fine: the creator approves one.

Send the list in chat, one line each (id, title, hook). The creator answers in chat («وافقت على 1 و3», or a note on one); write each decision into its row the same turn (approved, rejected or pending, with the note):
- **approved:** write its script now, applying the note. Approving part of the list is normal.
- **rejected:** drop it.
- **pending:** leave it, and mention it once.

## 2 · Scripts, in 3 parts

Write the CTA first, then the hook, then the body (strategy.md §5). Into `projects/_weeks/<week>/scripts.md`, one block per piece:

- **The 3 parts** (الهوك، الموضوع، النهاية والـ CTA), each with its own lines (a visual with no words marked `[action]`) and its own shots (camera, screen, B-roll). The hook is filmed 3 ways and the CTA twice, with the gesture written out.
- The CTA type, a second hook (a spare), what must be ready before filming, the caption, the time and platforms, the hand-off folder (`projects/<job>/upload/`) and the design (kind, size, text).
- **Thumbnails:** 2 concepts per cover and 3 per long thumbnail (name, text, visual; from the archetypes in `thumbnail.md`), in `plan.md` → Thumbnails. The creator picks in chat, with references or notes; write the pick there, and station 2 follows it.
- **The shoot list** in `plan.md`: what is filmed on each shoot day (strategy.md §7), camera parts first.

A caption the creator rewrites in chat wins over the script's caption when station 3 writes `copy.json`; note it in `plan.md`.

## Gate 1

Send a short list: each piece's hook and CTA in one line, and tell the creator the full scripts are in `scripts.md`. A script they edit by hand is theirs, so never rewrite it afterwards. Turn their edits into voice notes in `voice.md`.

## From the Content program (the daily journey, from 2026-11-29)

The suite's Content program (port 8765) runs the work as stages: الصبح (sources and ideas) → السكريبتات → التصوير والتجهيز → المونتاج. Its buttons ask you through its chat (headless, in this repo, prepare-and-edit only). Everything lives in `projects/_pipeline/`, one writer per file:

| File | Writer | What |
|---|---|---|
| `mornings/<date>/morning.json` | the program | `sources` [{id, kind: link·note·file, url, text, file}] (files in `files/`), `decisions` {ideaId: {s, note, piece}} |
| `mornings/<date>/ideas.json` | you | `{"ideas": [{id, type: long·short·carousel·post, title, why, hook, cta, keyword, pillar, series, day, sources: [url or source id]}]}` |
| `pieces/<pid>/piece.json` | the program | `idea` (copied on approval), `note`, `script_review` {s: approved·changes, note, for}, `script_edit` (the creator's hand edit), `comments`, `thumb_refs` (files in `thumb-refs/`), `edit` {raw, orient, length, platforms} |
| `pieces/<pid>/claude.json` | you | `script`, `prep`, `job` (below) |

Never write the program's files. Read them fresh before every write of yours.

- **Ideas:** read the morning's sources first (open the links, read the files), then research as above. Keep the ids stable when you add ideas to the same morning (append; a decided idea is never changed).
- **Script** (`claude.json` → `script`): `{at: "<YYYY-MM-DD HH:MM>", round, hooks: [{id: h1.., text, why}] (3), recommend, beats: [{h, note}], cta: {type, line, shot}, shots: [..], needs: [..]}`, the 3-part rules of §2 above. A new `at` is a new round: the creator reviews it again. On `script_review.s == "changes"`, apply its `note` and write a new round.
- **Hand edits:** a piece with `script_edit` is the creator's script (the lock above): never write a new script for it, and turn the differences from yours into voice notes in `voice.md`.
- **Prep** while they film (`claude.json` → `prep`): `caption` = `{tiktok|instagram|facebook|youtube|shorts: {title?, caption, hashtags}}` drafted from the approved script with `content-copy`'s rules (re-checked against the final transcript at stage 3 of `autopilot`); `thumb` = `{concept, text, prompts: [..], provider}` from `content-visuals`, built on the creator's `thumb_refs`. `provider` comes from `projects/_pipeline/config.json` → `thumbnail_provider` (`current` = the flow in `content-visuals`). Draft prompts only: never generate or upload images from the program's chat.
- **Job:** when `autopilot` intakes the raw of a piece, write the job's name to `claude.json` → `job`. From then on the job's own RUN.md and gates rule.
