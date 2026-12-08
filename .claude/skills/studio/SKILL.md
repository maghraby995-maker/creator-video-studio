---
name: studio
description: Entry point for the weekly content loop. Use for "plan my week", "weekly run", "what's next", "الأفكار", "الأسبوع الجاي" or "how did last week do". Runs research, ideas, scripts, the week's plan and the analysis; the edit itself is autopilot.
---

# studio: the week

The order and the gates live in `CLAUDE.md` → The week. This skill is how a run goes. Tell the creator what you're doing in one line per step, in Egyptian Arabic.

## Where things live

- **Week folder:** `projects/_weeks/<YYYY>-W<ww>/`: `plan.md` (from `projects/_template/WEEK.md`: the week's table, the ideas and their decisions, the thumbnail picks, the shoot list; the creator decides in chat and you write each decision here the same turn), `scripts.md` (the scripts live here until intake, because intake writes a fresh RUN.md), then `report.md` and `next.md` from station 6.
- **Job folder:** created by `inbox.py intake` when the raw arrives, named after the plan's job (`short-<slug>`, `long-NN`). Finished jobs move to `projects/_archive/<kind>/` (`inbox.py archive`).
- **Strategy:** `presets/brand/default/strategy.md` (mix, series, the 3-part script, the CTA bank, keywords, sources).

- **The daily journey** (from 2026-11-29): the suite's Content program runs sources → ideas → scripts → shoot and prep → edit as stages in `projects/_pipeline/`, and asks Claude through its own chat. Files and formats: content-ideas SKILL.md → From the Content program.

## The weekly run (the ideas day, strategy.md §7)

1. **Station 6** on the week that ends (skill `content-analysis`), if the end-of-week run didn't already.
2. **Research,** about 15 minutes (strategy.md §10): platform news, vidIQ rising keywords in the niche, the week's comments. Write them into `plan.md`.
3. **Ideas** (skill `content-ideas`): 1-2 long, 7 shorts, 2 carousels, 1-2 posts, on the mix in strategy.md §3, each with why, hook, CTA type, keyword and day. Put them in `plan.md` → Ideas and send the list in chat, one line each.
4. **Wait for the decisions** (the creator says «وافقت» or «كمّل»). Write each into `plan.md` → Ideas: approved ones get scripts (with their note), rejected ones are dropped, pending ones wait.
5. **Scripts** in 3 parts with their shots (hook, body, CTA; strategy.md §5), plus needs, the caption, the time and platforms, and 2 thumbnail or cover concepts each, into `scripts.md`; the days, the thumbnail concepts, the shoot list and the prep go into `plan.md`. **Gate 1** is the creator's yes on the scripts.
6. **During the week:** each raw goes through `autopilot`. Move each job's Status in `plan.md` as it advances. Thumbnails follow the creator's pick and references (`plan.md` → Thumbnails).

## Mid-week requests

"What's next" means: read `plan.md` (today's row, the Status column, the ideas and the thumbnail picks) and answer with the next 3 actions and who owns each one. A raw dropped in chat means `autopilot` for the job whose script matches; ask only if two could match.
