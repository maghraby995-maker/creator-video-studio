# Preset: tiktok/screen-pip (9:16 reels cut from a screen-work long video)

First used on long-02's reels (2026-10-09). Everything not listed here comes from `presets/tiktok/raw/` (captions,
kinetic moves) and `presets/youtube/default/` (colours, type, SFX).

- **Footage:** `workflows/pip.py` on a 1080x1920 canvas (`pip.json`). The face is decoded from the 4K raw and cropped
  around the tracked face, so the full-height face stays sharp. Grade: the face only (the moody LUT); the screen is never graded.
- **Two looks:** `face` (the face fills the frame: the hook, the asides, the close) and `split` (the face on top, the screen
  recording below it, both in rounded boxes on the accent stage) whenever the creator talks about what is on the screen.
  They `morph` into each other over 0.7 s. The screen gets focus zooms on what is named, like the long video.
- **Captions:** 3 words a page as in `tiktok/raw`, but placed per look with `y_spans`: at 50% of the height in `split`
  (the band between the face and the screen), at 62% in `face`.
- **Graphics:** a few `glass-card` / `flow` / `stat` moves anchored `top` in `face` stretches only (in `split` the top is the face,
  the bottom the screen); hand-drawn `callout` loops on the screen with `pip.py --where`.
- **Length:** 30-60 s, a hook in the first 2 s, one complete idea. Render with `preview.py --width 1080`.
