"""Map the white clay renders onto the house violet ramp -> violet/<slug>.png (alpha kept)."""
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# luminance stops -> colour (deep shadow, violet, highlight). Violet/lavender from default-overlay-style.md.
STOPS = [(0.0, (0x2E, 0x10, 0x65)), (0.45, (0x6D, 0x28, 0xD9)), (0.72, (0x8B, 0x5C, 0xF6)), (0.9, (0xC4, 0xB5, 0xFD)), (1.0, (0xF5, 0xF3, 0xFF))]


def ramp(lum):
    xs = [s[0] for s in STOPS]
    return np.stack([np.interp(lum, xs, [s[1][c] for s in STOPS]) for c in range(3)], -1)


def main():
    out = HERE / "violet"
    out.mkdir(exist_ok=True)
    for f in sorted((HERE / "clay").glob("*.png")):
        a = np.asarray(Image.open(f).convert("RGBA")).astype(float) / 255
        lum = a[..., :3] @ [0.299, 0.587, 0.114]
        lo, hi = np.percentile(lum[a[..., 3] > 0.5], [2, 99.5])   # stretch the clay's narrow grey range
        lum = np.clip((lum - lo) / max(hi - lo, 1e-3), 0, 1) ** 1.15
        rgb = ramp(lum)
        Image.fromarray(np.dstack([rgb, a[..., 3] * 255]).astype("uint8"), "RGBA").save(out / f.name)
    print("tinted", len(list(out.glob("*.png"))))


if __name__ == "__main__":
    main()
