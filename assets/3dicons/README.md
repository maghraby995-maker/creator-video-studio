# 3dicons (CC0)

119 open-source 3D icons by realvjy, from https://3dicons.co (repo: github.com/realvjy/3dicons). License **CC0-1.0**: free for commercial use, no attribution needed. Downloaded 2026-10-29, "dynamic" camera angle. The slug list is `slugs.txt` (`crown` has no render on the CDN).

| folder | what |
|--------|------|
| `clay/` | white clay renders, the source for any recolour |
| `gradient/` | the original violet-to-orange gradient (orange is off-brand: use only when a warm accent is wanted) |
| `violet/` | `clay/` mapped onto the house violet ramp by `tint.py` (ink-violet shadows → violet → lavender highlights). Default for thumbnails and carousels |

Re-tint: `python assets/3dicons/tint.py`. Refetch a style or angle: `https://pub-821312cfd07a4061bf7b99c1f23ed29b.r2.dev/v1/<dynamic|front|iso>/<clay|gradient|color|premium>/<slug>-<angle>-<style>.png`.
