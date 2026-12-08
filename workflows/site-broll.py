"""Site B-roll (short-012): record a smooth phone-size scroll of a web page as a 9:16 clip for a `scene` kind `site`.

  python workflows/site-broll.py projects/<job> <url> <name> <scroll_px> <seconds>   -> projects/<job>/broll/<name>.mp4

One screenshot per frame at a 432x768 phone viewport (x2.5 = 1080x1920), so scroll-reveal animations fire as on a
real phone (a full-page screenshot came out black or repeated on the store theme). Holds 0.5 s at each end, eases
in-out between. Record at the scene's length (plan-from-words.py prints it): kinetic.py plays it frame for frame.
"""
import math
import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

FPS, HOLD_S = 30, 0.5


def main():
    job, url, name, dist, secs = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
    out = job / "broll"
    frames = out / f"_{name}"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    n, hold = round(secs * FPS), round(HOLD_S * FPS)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_context(viewport={"width": 432, "height": 768}, device_scale_factor=2.5, is_mobile=True,
                                   has_touch=True).new_page()
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(2500)
        for i in range(n):
            u = min(1, max(0, (i - hold) / max(1, n - 2 * hold)))
            page.evaluate(f"window.scrollTo(0, {int((0.5 - 0.5 * math.cos(math.pi * u)) * dist)})")
            page.wait_for_timeout(15)
            page.screenshot(path=str(frames / f"f_{i:04d}.png"))
        browser.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames / "f_%04d.png"), "-c:v", "libx264",
                    "-crf", "14", "-pix_fmt", "yuv420p", str(out / f"{name}.mp4")], check=True)
    shutil.rmtree(frames)
    print(out / f"{name}.mp4")


if __name__ == "__main__":
    main()
