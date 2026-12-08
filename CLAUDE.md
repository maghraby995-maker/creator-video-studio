# Creator Studio (video studio)

One loop, six stations: an idea becomes a script, the script becomes a filmed raw, the raw becomes an edited final with its thumbnail and copy, and the final is published and measured. What the numbers show feeds the next week's ideas. This file is a map: it names the owner of each rule and points at it. It never restates a rule.

**Read order for a fresh session:** `projects/_weeks/<week>/plan.md` (the week) → `projects/<job>/RUN.md` (the job) → this file (order and gates) → `LANES.md` (station or step × app) → the preset (WHAT) → the skill and lane recipe (HOW).

## The week (the process)

The week lives in `projects/_weeks/<YYYY>-W<ww>/plan.md` (from `projects/_template/WEEK.md`): the week's table, the ideas and their decisions, the thumbnail picks and the shoot list. The creator decides in chat, and Claude writes each decision there the same turn. The days are the creator's, in `strategy.md` §7.

| When | What | Gate |
|---|---|---|
| ideas day | research (strategy.md §10), next week's ideas in `plan.md`; the creator approves all or some in chat; scripts for the approved ones, each in 3 parts (hook, body, CTA) with its shots | **gate 1**: ideas, then scripts |
| shoot day(s) | the creator films, camera parts first; raws go to `projects/Shot/`; «فيديو جديد» | — |
| each raw | `autopilot`: 1 edit → 2 review (**gate A**, then export) → 3 package: cover and copy (**gate B**) → hand-off in `projects/<job>/upload/` | A, B |
| daily | the creator posts by hand from `upload/`; «نشرته» → `publish.json`, then `inbox.py archive` | — |
| end of week | first the numbers (`workflows/scoreboard.py`), then station 6 on the week that ends → the next ideas day | — |

The six stations and their owners:

| # | Station | Owner | In → Out |
|---|---------|-------|----------|
| 1 | Ideas | `content-ideas` (wraps `egyptian-content-agent`) | last week's `next.md` + research → ideas in `plan.md`, approved in chat, then `scripts.md` |
| 2 | Visuals | `content-visuals` | the creator's thumbnail pick and references (`plan.md` → Thumbnails) + final → `visuals/` (thumbnail, cover, carousel, post) |
| 3 | Copy | `content-copy` | script + final transcript (+ the creator's caption edits from chat) → `copy.json` |
| 4 | Edit | `edit-video` via `autopilot` | raw → `outputs/<job>.final.mp4`, the 8 steps below |
| 5 | Publish | the creator, by hand (`content-publish` only if they ask for Metricool again) | `upload/` → posted, `publish.json` |
| 6 | Analysis | `content-analysis` | published posts → `stats.json`, `report.md`, `next.md` |

Nothing is scheduled or published without the creator's yes for that post. Platforms: YouTube (long and Shorts), TikTok, Instagram and Facebook. Strategy (what to make, the 3-part script, the CTA bank, sources): `presets/brand/default/strategy.md`.

## Station 4: the edit pipeline

| # | Step | Owner | In → Out |
|---|------|-------|----------|
| 01 | Intake | `edit-video` | raw anywhere → `projects/<job>/raw/`, format, fresh `RUN.md` |
| 02 | Rough cut | `rough-cut` | raw → `transcript/cuts.json` (EDL) + `transcript/words.json`. App finish: `RENDER=0`, EDL only |
| 03 | Audio polish | `LANES.md` step 3 + lane | replayed timeline → speech at −17 LUFS into a −6 dBFS limiter |
| 04 | Grade | `workflows/preview.py` (preset LUT) | long-form only; short-form bypasses |
| 05 | Graphics | `graphics-plan` → `graphics-build` → `edit-review` | gate `workflows/graphics-qa.py` green, then review rounds, cap 3 |
| 06 | SFX | `workflows/sfx-plan.py` → lane placer | from graphics **as placed** |
| pass | Music bed | `background-music` | opt-in only, after SFX, before review |
| 07 | Review | the creator | taste only → picture lock |
| 08 | Export | lane render → `./finalize.sh <job> --apply` | `outputs/<job>.final.mp4`, hard-linked into `upload/` |

Second entry point: `clipper` turns a finished long-form into 9:16 jobs that re-enter at 01.

## Before every step on the finish surface (3 to 8)

Every step makes two reads before it acts. Read 1 is the preset (WHAT: the look, the numbers). Read 2 is `LANES.md` (HOW: the cell for this step on this app). A ⛔ cell means you do the step by hand from the preset's numbers and log it in RUN.md.

## Lane choice

A bare "edit this" means the **studio finish**: FFmpeg through `workflows/`, no editing app. A client who wants to finish in their own app (Premiere, CapCut) says so. Record the lane in RUN.md at intake. (The DaVinci Resolve lane was archived on 2026-10-18: `_archive/resolve-lane/`.)

## Formats

| Format | Aspect | Preset | Grade | Captions |
|--------|--------|--------|-------|----------|
| long-form | 16:9 | `presets/youtube/default/` | yes | no |
| short-form | 9:16 | `presets/tiktok/raw/` or `presets/instagram/explainer/` | bypass | yes, as a graphic in step 5 |

Intake detects the format from the raw file's aspect ratio.

## Skills index

Loop: `studio` (the week, the gates) · `content-ideas` · `content-visuals` · `content-copy` · `content-publish` · `content-analysis`. Edit: `edit-video` (intake, orchestration) · `rough-cut` · `graphics-plan` · `graphics-build` · `edit-review` · `premiere-pro` · `capcut` · `clipper` · `broll-gen` · `background-music`. Store: `cro` · `pricing` · `offers` · `launch` · `lead-magnets` · `emails` · `ads` (vendored from coreyhaines31/marketingskills, MIT, context in `.claude/product-marketing.md`, not shipped in the kit). Each one lives at `.claude/skills/<name>/SKILL.md`. Content strategy (pillars, script structure, the weekly calendar) is owned by the global `egyptian-content-agent` skill.

## Folder map

`LANES.md` index · `.claude/skills/` how, per station and step · `presets/` what, per look (`brand/default/` for everything around the video) · `lanes/<app>/` mechanics, per app (`canva/`, `vidiq/`, `metricool/` for the loop) · `workflows/` universal tools · `projects/<job>/` active work (gitignored; `upload/` inside is what gets posted), `projects/_archive/<kind>/` finished jobs with an index (`README.md`), `projects/_weeks/` the weekly plans, `projects/_pipeline/` the Content program's daily journey (sources, ideas, pieces; formats in content-ideas), `projects/_brand/` look development, `projects/Shot/` the raw inbox · `assets/` libraries · `docs/` archive and link checker · `kit/` the shareable install kit for other creators (`python kit/build.py` → `dist/creator-video-studio.zip`, personal data stripped; rebuild after changing the studio) · root scripts: `finalize.sh`, `prune.sh`, `check-setup.sh`.

## Usage (Pro plan limits)

Every message re-reads the whole conversation, so a long session is the main cost: one session reached 350k tokens a turn on 2026-10-29. Keep it lean:
- **One session per job:** a reel, a carousel, or the weekly analysis. RUN.md and the week's plan.md carry the state across.
- **Connectors:** turn on only the ones the job needs. Each connected one is read on every message.
- **Images:** check renders as one small contact sheet, not full-size one by one.
- **Cached data:** read it before calling the tool again, for example `lanes/metricool/best-times.md`.
- **Exports stay on G:** finals, covers and copy go to `projects/<job>/upload/` (hard links, no extra space), never to Downloads (keeps the system drive clean).
- **Plugins and skills:** every enabled plugin's and skill's description is read on every message. Keep descriptions to one line, and keep unused plugins off.

## Locks

One dated line each, with a pointer to its owner and its story in `docs/lab-notes-archive.md`.

- 2026-09-29 · Copy the raw, never move it, never touch the original. Owner: edit-video. Story: archive#raw-copy
- 2026-09-29 · The EDL is replayed as separate trimmable clips, never as a flat render. Owner: rough-cut, workflows/preview.py. Story: archive#edl-replay
- 2026-09-29 · A timeline rebuild discards audio polish, so re-apply it after every re-replay. Owner: LANES.md step 3. Story: archive#polish-rebuild
- 2026-09-29 · The grade sits under the graphics, so locked graphic colours never shift. Owner: workflows/preview.py. Story: archive#grade-under
- 2026-09-29 · Never re-replay over a hand-edited timeline. Hand edits become rules. Owner: edit-review. Story: archive#hand-edits
- 2026-09-29 · A graphic moved after SFX orphans its sound, so re-run sfx-plan. Owner: workflows/sfx-plan.py. Story: archive#sfx-orphan
- 2026-09-29 · Silence is not dead air: watch every non-speech stretch before cutting, and keep visual hooks. Owner: rough-cut. Story: archive#hook-cut
- 2026-09-29 · Only finalize.sh writes `outputs/<job>.final.mp4`. clipper is the one exception. Owner: finalize.sh. Story: archive#one-final
- 2026-09-29 · Nothing is scheduled or published without the creator's yes in chat for that post (gate 2). Owner: content-publish. Story: archive#publish-gate
- 2026-09-29 · A script the creator edited by hand is theirs: never rewrite it, turn the edits into voice rules. Owner: content-ideas. Story: archive#script-hand-edits

## The one-home rule

A look or a number goes in the preset. How a step is done goes in its SKILL.md. An app's mechanics go in `lanes/<app>/`. Cross-lane law goes in `LANES.md`. Order and gates go here and in RUN.md. The story of how a rule was learned goes in `docs/lab-notes-archive.md`. Anything that is only true on this machine or for one person goes in the global `~/.claude/CLAUDE.md`, never in this repo. Everywhere else, point to the rule instead of copying it.
