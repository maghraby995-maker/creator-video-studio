# RUN: <job>

Read this file first. It is the state file for this job.

- **week:** <YYYY>-W<ww>
- **platforms:** youtube | shorts | tiktok | instagram | facebook
- **raw:** raw/<file> (copied from <original path>)
- **format:** long-form | short-form (aspect <w>x<h>)
- **preset:** presets/<platform>/<name>/
- **lane:** studio (FFmpeg, no app) | premiere | capcut
- **stage:** 1-edit | 2-review | 3-package | 4-publish | done
- **created:** YYYY-MM-DD

## Autopilot gates (the creator's yes, in chat)

- [ ] A · review preview approved -> export
- [ ] B · thumbnail/cover + copy approved
- [ ] C · publish slot approved -> scheduled

## Stations

- [ ] 1 ideas: brief.md, script.md · gate 1: <yes date>
- [ ] 4 edit: the steps below
- [ ] 2 visuals: visuals/ + canva.json
- [ ] 3 copy: copy.json (+ chapters.txt for long-form)
- [ ] gate 2: <yes date, per post>
- [ ] 5 publish: publish.json
- [ ] 6 analysis: stats.json (pulled <date>)

## Steps (station 4)

- [ ] 01 intake
- [ ] 02 rough cut: cuts.json, words.json
- [ ] 03 audio polish (re-apply after any re-replay)
- [ ] 04 grade (long-form only)
- [ ] 05 graphics: plan, build, qa green, review round 1/2/3
- [ ] 06 sfx (re-run if a graphic moves)
- [ ] pass music bed (opt-in only)
- [ ] 07 review / picture lock
- [ ] 08 export + finalize.sh --apply

## Hand edits on the timeline

Record them here and never re-replay over them.

## ⛔ log

## Notes
