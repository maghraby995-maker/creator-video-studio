"""Measure kept speech and compute the step-3 gain. Universal, true on every lane.

Target (LANES.md): -17 LUFS integrated into a -6 dBFS limiter. Measures (after the
house cleanup) only the segments kept in cuts.json, so cut-out noise and dead air don't skew the number.

Usage: python workflows/voice-gain.py projects/<job> [--json]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

TARGET_LUFS = -17.0
CEILING_DBFS = -6.0
# House cleanup ahead of the level stage (LANES.md step 3): rumble cut + gentle FFT denoise.
CLEANUP = "highpass=f=80,afftdn=nr=12:nf=-40:tn=1"
# After workflows/denoise.py (a fan or hum under the voice, long-02) the noise is already gone: rumble cut, plus the
# low-mid body RNNoise takes off a voice it had to dig out of a loud rumble (short-08: -9 dB at 120-250 Hz), less of
# the boxy 450 Hz a bare room adds to a far phone, and a touch of presence so the voice sits closer (short-08, "صدى").
CLEANUP_DENOISED = "highpass=f=80,equalizer=f=180:t=q:w=1:g=2.5,equalizer=f=450:t=q:w=1.2:g=-2,equalizer=f=3000:t=q:w=1:g=1.5"
# Speech whose peaks sit far over its loudness (peak - LUFS > MAX_PLR) would be crushed by the -6 dBFS limiter
# (short-08: 8 dB of brickwall on every loud syllable, "الصوت وحش"). A gentle compressor takes the peaks down
# first, at a pre-gain that puts the speech near -20 LUFS, so the limiter only catches the last 2-3 dB.
MAX_PLR, PRE_LUFS = 15.0, -20.0
COMP = "acompressor=threshold=0.1:ratio=3:attack=8:release=150:knee=4"


def job_voice(job):
    """<job>/voice.json, the job's own audio choices: "source" (job-relative audio to bake from, e.g. denoise.py's
    raw/Raw.gentle.wav), "cleanup" (the chain ahead of the level stage, default "highpass=f=80" with a source),
    "gain_s" (see trims)."""
    f = Path(job) / "voice.json"
    return json.loads(f.read_text(encoding="utf-8-sig")) if f.exists() else {}


def source(raw, job=None):
    """The audio to measure and bake, and its cleanup: voice.json's "source" when the job names one, else
    <raw>.denoised.wav when denoise.py made one, else the raw."""
    v = job_voice(job) if job else {}
    if v.get("source"):
        return Path(job) / v["source"], v.get("cleanup", "highpass=f=80")
    raw = Path(raw)
    den = raw.with_name(raw.stem + ".denoised.wav")
    return (den, CLEANUP_DENOISED) if den.exists() else (raw, CLEANUP)


def true_peak_limiter(ceiling_dbfs=CEILING_DBFS):
    """alimiter only sees samples; 4x oversampling around it catches inter-sample (true) peaks."""
    return f"aresample=192000,alimiter=limit={10 ** (ceiling_dbfs / 20):.4f}:level=disabled:latency=1,aresample=48000"


def trims(job):
    """<job>/voice.json -> {"gain_s": [{"from_s", "to_s", "db", "why"}]} (raw seconds): lifts a phrase the speaker
    trails off on (short-08's hook, 'حالياً بأداة كلود أو كلود نفسه' 7 dB under the rest). Ramps over 80 ms, so no step.
    Returns a volume filter on the raw clock, or ""."""
    terms = [f"{10 ** (g['db'] / 20) - 1:.4f}*clip((t-{g['from_s']:.3f})/0.08\\,0\\,1)*clip(({g['to_s']:.3f}-t)/0.08\\,0\\,1)"
             for g in job_voice(job).get("gain_s", [])]
    return f"volume='1+{'+'.join(terms)}':eval=frame," if terms else ""


def measure(raw, segments, cleanup=CLEANUP, trim=""):
    sel = "+".join(f"between(t,{s['in']:.3f},{s['out']:.3f})" for s in segments)
    af = f"{trim}aselect='{sel}',asetpts=N/SR/TB,{cleanup},loudnorm=I={TARGET_LUFS}:TP={CEILING_DBFS}:print_format=json"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-vn", "-af", af, "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        sys.exit("loudnorm produced no measurement:\n" + r.stderr[-2000:])
    return json.loads(m.group(0))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    cuts = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8"))
    src, cleanup = source(job / cuts["source"], job)
    trim = trims(job)
    stats = measure(src, cuts["segments"], cleanup, trim)
    measured = float(stats["input_i"])
    if float(stats["input_tp"]) - measured > MAX_PLR:
        pre = PRE_LUFS - measured
        cleanup = f"{cleanup},volume={pre:.2f}dB,{COMP}"
        stats = measure(src, cuts["segments"], cleanup, trim)
        measured = float(stats["input_i"])
    gain = TARGET_LUFS - measured
    result = {
        "measured_lufs": measured,
        "measured_tp": float(stats["input_tp"]),
        "target_lufs": TARGET_LUFS,
        "ceiling_dbfs": CEILING_DBFS,
        "gain_db": round(gain, 2),
        "filter": f"{trim}{cleanup},volume={gain:.2f}dB,{true_peak_limiter()}",
        "source": str(src),
    }
    if "--json" in sys.argv:
        print(json.dumps(result))
    else:
        print(f"kept speech {measured:.1f} LUFS (TP {result['measured_tp']:.1f}) -> gain {gain:+.2f} dB, limiter {CEILING_DBFS} dBFS")
        print(f"filter: {result['filter']}")


if __name__ == "__main__":
    main()
