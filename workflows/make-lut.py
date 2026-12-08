"""Generate the house grade as a .cube LUT (Rec.709 in -> Rec.709 out).

The look numbers live in presets/youtube/default/README.md#grade; this file only
turns them into a 33^3 cube. Usage: python workflows/make-lut.py [out.cube]
"""
import sys
from pathlib import Path

import numpy as np

N = 33
# presets/youtube/default/README.md#grade
CONTRAST = 0.10        # S-curve strength around mid grey
BLACK_LIFT = 0.012     # soft, filmic floor
SHADOW_TINT = (0.010, -0.004, 0.022)   # violet shadows (r, g, b), fades out by mid-tones
HIGHLIGHT_TINT = (0.012, 0.004, -0.010)  # warm highlights (skin, lamps)
SATURATION = 1.06
SKIN_PROTECT = 0.6     # 0..1: how much of the sat boost skin hues are spared


def grade(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # contrast: smooth S around 0.5 that keeps 0 and 1 pinned
    out = rgb + CONTRAST * (rgb - 0.5) * 4 * rgb * (1 - rgb)
    # split tone weighted by luma
    sh = np.clip(1 - luma / 0.45, 0, 1)[..., None] ** 1.5
    hi = np.clip((luma - 0.55) / 0.45, 0, 1)[..., None] ** 1.5
    out = out + sh * np.array(SHADOW_TINT) + hi * np.array(HIGHLIGHT_TINT)
    # saturation, sparing skin (hue roughly 10-50 degrees, r > g > b)
    l2 = (0.2126 * out[..., 0] + 0.7152 * out[..., 1] + 0.0722 * out[..., 2])[..., None]
    skin = ((r > g) & (g > b) & (r - b > 0.06)).astype(float)[..., None]
    sat = SATURATION - (SATURATION - 1) * SKIN_PROTECT * skin
    out = l2 + (out - l2) * sat
    out = BLACK_LIFT + out * (1 - BLACK_LIFT)
    return np.clip(out, 0, 1)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "assets/luts/House-Moody.cube")
    out.parent.mkdir(parents=True, exist_ok=True)
    axis = np.linspace(0, 1, N)
    b, g, r = np.meshgrid(axis, axis, axis, indexing="ij")   # .cube order: red changes fastest
    rgb = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    graded = grade(rgb)
    lines = [f'TITLE "{out.stem}"', f"LUT_3D_SIZE {N}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
    lines += [f"{x:.6f} {y:.6f} {z:.6f}" for x, y, z in graded]
    out.write_text("\n".join(lines) + "\n", encoding="ascii")
    print(f"{out} ({N}^3)")


if __name__ == "__main__":
    main()
