"""Step 03, every lane: bake the house voice chain into a copy of the raw -> raw/<name>.polished.<ext>.

The gain and limiter come from workflows/voice-gain.py (measured over kept speech only, against the LANES.md target).
The picture is copied untouched; only the sound is re-encoded. preview.py, finalize.sh and the app lanes all read the
polished copy. No editing app is needed: this is FFmpeg only.

Usage: python workflows/audio-polish.py <job> [--bake-only]
(--bake-only is accepted for old runbook lines; baking is all this script does.)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def job_raw(job_dir):
    cuts = json.loads((job_dir / "transcript" / "cuts.json").read_text(encoding="utf-8"))
    return job_dir / cuts["source"]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job_dir = REPO / "projects" / sys.argv[1]
    if not job_dir.is_dir():
        sys.exit(f"No job folder: {job_dir}")
    out = subprocess.run(
        [sys.executable, str(REPO / "workflows" / "voice-gain.py"), str(job_dir), "--json"],
        check=True, capture_output=True, text=True,
    )
    m = json.loads(out.stdout)
    raw = job_raw(job_dir)
    baked = raw.with_name(raw.stem + ".polished" + raw.suffix)
    # video + audio only: phone files carry extra data streams that MP4 can't remux (archive#phone-raw)
    acodec = ["-c:a", "pcm_s24le" if raw.suffix.lower() == ".mov" else "aac", "-b:a", "320k", "-ar", "48000"]
    # the sound comes from workflows/denoise.py's <raw>.denoised.wav when it exists (voice-gain.py measured that)
    a_in = ["-i", m["source"]] if Path(m["source"]) != raw else []
    a_map = "1:a:0" if a_in else "0:a:0"
    ffmpeg("-i", str(raw), *a_in, "-map", "0:v:0", "-map", a_map, "-c:v", "copy", *acodec, "-af", m["filter"], str(baked))
    # the chain must not move the speech against the picture: afftdn delays it ~25 ms and has no compensation,
    # so measure the bake against the raw and advance it by what the chain added (archive#av-sync)
    lag = audio_lag(raw, baked)
    if abs(lag) > 0.002:
        ffmpeg("-i", str(raw), *a_in, "-map", "0:v:0", "-map", a_map, "-c:v", "copy", *acodec,
               "-af", f"{m['filter']},atrim=start={lag:.5f},asetpts=PTS-STARTPTS", str(baked))
        print(f"Bake re-aligned: the chain had delayed the speech {lag * 1000:+.1f} ms; now {audio_lag(raw, baked) * 1000:+.1f} ms")
    print(f"Baked: {baked.name}: gain {m['gain_db']:+.1f} dB, measured {m['measured_lufs']:.1f} LUFS -> {m['target_lufs']} LUFS")


def audio_lag(ref, test, at=None, n_s=8.0):
    """Seconds by which test's audio is late against ref's, from a cross-correlation of 8 s of speech."""
    def pcm(path):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                           capture_output=True, check=True)
        return np.frombuffer(r.stdout, np.float32)
    a, b = pcm(ref), pcm(test)
    s0 = int(48000 * (at if at is not None else min(20.0, len(a) / 48000 / 3)))
    n, search = int(48000 * n_s), 4800
    x = a[s0:s0 + n]
    best = max(range(-search, search + 1, 4),
               key=lambda s: float(np.dot(x, b[s0 + s:s0 + s + n])) if len(b[s0 + s:s0 + s + n]) == n else -1e18)
    best = max(range(best - 4, best + 5),
               key=lambda s: float(np.dot(x, b[s0 + s:s0 + s + n])) if len(b[s0 + s:s0 + s + n]) == n else -1e18)
    return best / 48000


if __name__ == "__main__":
    main()
