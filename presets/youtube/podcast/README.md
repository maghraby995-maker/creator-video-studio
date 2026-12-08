# Preset: youtube/podcast (long-form 16:9, a seated talk on one locked 4K camera)

First used on the a client's episodes (podcast-*, 2026-12-05). Everything not named here follows `presets/youtube/default/`.

| Step | Where |
|------|-------|
| camera | `workflows/podcast.py`: crops of the 4K two-shot (wide, close, medium, tight), slow pushes, harder pushes on `push_at` |
| 04 grade | below |
| 05 graphics | text only on the key lines (a name card, then 1 card every ~20-30 s), `glass-card` anchored `low-left`; a client look goes in `graphics-plan.src.json` → `theme` |
| frame | optional `frame.json` in the job: the whole video inside a branded frame (`preview.py`) |

## Grade

- Grade filter: `eq=gamma=1.12:contrast=1.07:saturation=1.04,colorbalance=rs=-0.01:bs=0.03:gm=-0.012:bm=0.035:gh=-0.008:bh=0.03`
- No LUT: the house LUT's accent shadows read as dim, tinted light on a white set (the creator, podcast-ep1: «ظبط الاضاءه شويا»). The filter lifts the mids, neutralises the warm walls to white. No sharpening: it lifted the phone's noise (podcast-ep1 round 3); the denoise is in workflows/podcast.py.
