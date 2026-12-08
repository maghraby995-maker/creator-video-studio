"""Music-bed pass (opt-in, background-music skill): the song as a flat bed under the cut -> audio/<song>.bed.wav.

Trimmed to the song's onset (first moment above -40 dBFS), at the preset level (sfx.md -> Music bed, -18 dB),
as long as the cut, fading out over its last TAIL_S. preview.py mixes the newest *.bed.wav in audio/ under the
speech and the SFX, before the master limiter. Delete the .bed.wav to take the music out again.

Usage: python workflows/music-bed.py projects/<job> [--level -18] [--track song.mp3]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

TAIL_S = 2.0
SONGS = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg"}


def onset(path):
    """First moment above -40 dBFS, via silencedetect."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "silencedetect=n=-40dB:d=0.05", "-f", "null", "-"],
                       capture_output=True, text=True)
    end = re.search(r"silence_end: ([\d.]+)", r.stderr)
    start = re.search(r"silence_start: ([\d.]+)", r.stderr)
    return float(end.group(1)) if start and float(start.group(1)) < 0.01 and end else 0.0


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    level = float(sys.argv[sys.argv.index("--level") + 1]) if "--level" in sys.argv else -18.0
    audio = job / "audio"
    if "--track" in sys.argv:
        song = audio / sys.argv[sys.argv.index("--track") + 1]
    else:
        songs = sorted(p for p in audio.glob("*") if p.suffix.lower() in SONGS and not p.stem.endswith(".bed"))
        song = songs[0] if songs else None
    if song is None or not song.exists():
        sys.exit(f"No song in {audio} (put an .mp3/.wav there, or pass --track)")
    cuts = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))
    length = sum(s["out"] - s["in"] for s in cuts["segments"])
    start = onset(song)
    bed = audio / f"{song.stem}.bed.wav"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-i", str(song),
                    "-t", f"{length:.3f}", "-ac", "2", "-ar", "48000",
                    "-af", f"volume={level}dB,afade=t=out:st={max(0.0, length - TAIL_S):.3f}:d={TAIL_S}", str(bed)], check=True)
    print(f"Music bed: {song.name} from {start:.2f}s, {level:+.0f} dB, {length:.1f}s -> {bed.name}. preview.py mixes it in.")


if __name__ == "__main__":
    main()
