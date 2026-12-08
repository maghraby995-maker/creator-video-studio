---
name: edit-review
description: Step 5c. Converge the graphics. Review the placed draft for objective defects, loop defects back to graphics-build, and stop after 3 rounds. Also owns the rule about hand edits.
---

# edit-review

## Rounds (cap 3)

1. Render review stills at each graphic's start, middle, and end (`ffmpeg -ss <t> -frames:v 1`).
2. Check for objective defects only: clipped text, overlap with the face (look for it on the review stills), unsafe margins, wrong colour against the preset, a card on screen too short to read (under 1.5 s for 6 words), or bad timing against the spoken word.
3. Write the defects to RUN.md under the round number, rebuild through `graphics-build`, and re-run the qa gate.
4. After round 3, stop and hand the remaining items to the creator as notes.

## Hand edits

If the creator edits the timeline by hand, never re-replay the EDL over it. Turn each edit into a rule in its one home (preset, skill, or lane), and log it in RUN.md.
