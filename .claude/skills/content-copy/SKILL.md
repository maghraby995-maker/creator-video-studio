---
name: content-copy
description: Station 3. Write the titles, captions, descriptions with chapters, tags and hashtags for every platform a piece goes to, score the YouTube titles with vidIQ, and save everything to projects/<job>/copy.json.
---

# content-copy (station 3)

The rules and lengths live in `presets/brand/default/copy.md`, and the voice in `voice.md`. vidIQ mechanics live in `lanes/vidiq/`.

**From the Content program:** while the creator films, draft the captions from the approved script into the piece's `claude.json` → `prep.caption` (format in content-ideas SKILL.md → From the Content program). At stage 3 of `autopilot`, check them against the final transcript (step 1 and 5 below) before they go into `copy.json`.

## Steps

1. Read `brief.md`, `script.md`, and the **final** transcript (`transcript/words.json` plus `cuts.json`). The copy describes what the video actually says, not what was planned.
2. Write every field for each platform in the piece's calendar rows.
3. **Long video titles:** write 3 options, score each with `vidiq_score_title` (type `long`), and store the scores. Shorts get one title each.
4. **Chapters (long only):** write `chapters.src.json`, with each title anchored to the [i] number of the first word of its section. Then run `python workflows/chapters.py <job>`. It must exit 0. Paste `transcript/chapters.txt` into the description.
5. **Check the claims:** every number in a title or caption must appear in `words.json`. Fix the copy, never the facts.
6. Write `copy.json`, then tick station 3 in RUN.md.

## copy.json

```json
{
  "youtube":   {"title_options": [{"text": "", "score": 0}], "title": "", "description": "", "tags": [], "hashtags": []},
  "shorts":    {"title": "", "description": "", "hashtags": []},
  "tiktok":    {"caption": "", "hashtags": []},
  "instagram": {"caption": "", "hashtags": []},
  "facebook":  {"caption": "", "hashtags": []}
}
```

Only include the platforms the piece goes to. `title` stays empty until the creator picks one at gate 2.
