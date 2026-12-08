---
name: content-analysis
description: Station 6. Pull last week's numbers from Metricool and vidIQ, find what worked and why, and write a 3-line recap plus concrete instructions that station 1 follows next week. Runs weekly.
---

# content-analysis (station 6)

Mechanics live in `lanes/metricool/` and `lanes/vidiq/`.

## Steps

1. **Collect.** For every post in last week's `publish.json` files, and every row the creator posted by hand, pull the platform's metrics: views, reach, average watch time or retention, likes, comments, shares, saves and follows. For YouTube, also get CTR and impressions from vidIQ. Save them to `projects/<job>/stats.json` with the pull date, and put views in the calendar sheet.
2. **Compare with the creator, not with other creators.** Measure each post against the median of their last 4 weeks on the same platform and type. Until there are 4 weeks, report raw numbers and say that the baseline is still forming.
3. **Diagnose with the lever that moves the number:**

   | Signal | Lever |
   |--------|-------|
   | low CTR, normal retention | thumbnail or title (station 2 or 3) |
   | early drop in the first 3–5 s | the hook (station 1), or a cut hook (station 4) |
   | a mid-video drop at one timestamp | the edit at that moment (station 4): find it in cuts.json |
   | high views, few follows | the CTA or the series framing (station 1) |
   | high saves or shares | the format works: repeat it (station 1) |

4. **Mine the comments.** Use `vidiq_comment_insights` on the top videos. Real questions go into `next.md` as idea candidates.
5. **Write** `projects/_weeks/<week>/report.md`, starting with the 3-line recap: the top post, the bottom post, and the one lesson. Then write `next.md` as instructions, not observations. For example: "2 of 4 shorts open with the money shot", "drop the carousel on Wednesday, move it to Sunday", "test title pattern X on the long video".
6. **Proposed preset changes** (a thumbnail rule, a caption length, a posting time) go in `next.md` under "Needs your yes". Apply one only after the creator agrees, with a dated note in the preset.

## Schedule

Run it every week, before station 1. Once Metricool has networks connected, set it up as a scheduled task that runs stations 6 and 1 and leaves gate 1 waiting for the creator.
