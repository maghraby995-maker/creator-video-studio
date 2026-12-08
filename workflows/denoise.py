"""Neural denoise for a fan or a room hum under the speech -> <media>.denoised.wav next to it (48 kHz, stereo, 24-bit).

RNNoise (pyrnnoise), frame by frame at 48 kHz. On long-02 a fan sat only ~7 dB under the voice of a phone's AGC'd
track: afftdn took ~1 dB off it, spectral gating (noisereduce) 12-28 dB but ate 8-11 dB of the voice with it, RNNoise
took ~32 dB off the fan and ~2 dB off the voice. The model delays its output by 2 frames (20 ms); that is removed
here, so the file lines up with the picture. When <media>.denoised.wav exists, voice-gain.py measures it and
audio-polish.py bakes from it (and drops afftdn from the chain); intro.py uses it with "denoise": "rnnoise".

A faint copy of the original, high-passed at 200 Hz, is mixed back under the result (DRY, about -32 dB under the
speech): fully gated, the room dropped to digital silence between words and came back with every syllable, and the
voice sounded processed (short-08, "الصوت وحش"). The high-pass keeps a rumble out of the blend.

--dereverb [rt60]: late-reverb suppression after RNNoise, for a phone far from the speaker in a bare room (short-08,
"في صدى"). The late reverb at each STFT frame is the power spectrum DEREV_TD earlier, decayed by the room's RT60
(Lebart et al. 2001); a Wiener gain floored at DEREV_FLOOR takes it out. On short-08 (RT60 0.6) the tail 60-160 ms
after a word fell from -14.5 to -20 dB under the word, for -1.6 dB of speech. Single-channel WPE (nara_wpe) took
nothing off the same tails.

--gentle [prop]: the original sound with only a little noise off -> <media>.gentle.wav. A 4th-order high-pass at
GENTLE_HP Hz takes the rumble, then stationary spectral gating (noisereduce) at prop_decrease GENTLE_PROP, with the
noise profile from the quietest 2 s of the file: about -6 dB of noise and -1 to -3 dB in the voice bands. After two
rounds of RNNoise (+ dereverb) the creator: "ممكن تاخد الصوت الاصلي و تقلل النويز بس شويا صغيرين" (short-08).
Point the job's voice.json -> "source" at it.

Usage: python workflows/denoise.py <media> [out.wav] [--dereverb [rt60] | --gentle [prop]]
"""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR, FRAME, DELAY = 48000, 480, 960   # pyrnnoise.rnnoise.SAMPLE_RATE / FRAME_SIZE; the delay measured on long-02
DRY, DRY_HP = 0.03, 200              # the original mixed back under the denoised voice (short-08), and its high-pass in Hz
DEREV_RT60, DEREV_TD, DEREV_FLOOR = 0.6, 0.05, 0.2   # --dereverb: room decay (s), where late reverb starts (s), gain floor
GENTLE_HP, GENTLE_PROP = 100, 0.5   # --gentle: high-pass (Hz, 4th order) and how much of the noise to take off


def denoised_path(media):
    media = Path(media)
    return media.with_name(media.stem + ".denoised.wav")


def dereverb(y, rt60=DEREV_RT60, td=DEREV_TD, floor=DEREV_FLOOR, n=1024, hop=256):
    from scipy.ndimage import uniform_filter
    from scipy.signal import istft, stft
    _, _, X = stft(y, SR, nperseg=n, noverlap=n - hop)
    P = uniform_filter(np.abs(X) ** 2, size=(3, 3))   # smoothed a little, against musical noise
    k = int(round(td * SR / hop))
    late = np.zeros_like(P)
    late[:, k:] = np.exp(-2 * (3 * np.log(10) / rt60) * td) * P[:, :-k]
    G = uniform_filter(np.maximum(1 - late / (P + 1e-12), floor), size=(3, 5))
    _, z = istft(X * G, SR, nperseg=n, noverlap=n - hop)
    return z[:len(y)].astype(np.float32)


def denoise(media, out=None, rt60=None):
    from pyrnnoise.rnnoise import create, destroy, process_mono_frame
    out = Path(out) if out else denoised_path(media)
    # decode as float and scale under full scale before RNNoise's 16-bit input: a hot phone track decodes past 1.0
    # (podcast-ep2: 1.44) and an s16 decode flat-tops every loud syllable, heard as a crackle (the creator, 2026-12-06:
    # «في طقطقة في الصوت»). The whole file keeps one gain, so the chain's loudness step re-gains it.
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    xf = np.frombuffer(r.stdout, np.float32)
    g = min(1.0, 0.97 / max(float(np.abs(xf).max()), 1e-9))
    x = np.round(xf * g * 32767).astype(np.int16)
    x = np.concatenate([x, np.zeros(FRAME * 3, np.int16)])  # room for the delay at the end
    st = create()
    n = len(x) // FRAME
    y = np.empty(n * FRAME, np.float32)
    try:
        for k in range(n):
            fr, _ = process_mono_frame(st, x[k * FRAME:(k + 1) * FRAME])
            y[k * FRAME:(k + 1) * FRAME] = np.asarray(fr, np.float32).ravel()
    finally:
        destroy(st)
    y = y[DELAY:DELAY + len(x) - FRAME * 3] / 32768.0
    if rt60:
        y = dereverb(y, rt60)
    if DRY:
        d = subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(SR), "-af",
                            f"highpass=f={DRY_HP}:poles=2,highpass=f={DRY_HP}:poles=2", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
        d = np.frombuffer(d, np.float32)[:len(y)]
        y[:len(d)] += DRY * g * d
    peak = float(np.abs(y).max())
    if peak > 0.99:  # never clip the result either
        y = y * (0.99 / peak)
    pcm = (np.clip(y, -1, 1 - 1 / 8388608) * 8388607).astype(np.int32)
    stereo = np.repeat(pcm[:, None], 2, axis=1).ravel().astype("<i4")
    raw24 = stereo.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()  # little-endian 24-bit
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(raw24)
    return out


def gentle(media, out=None, prop=GENTLE_PROP):
    import noisereduce
    media = Path(media)
    out = Path(out) if out else media.with_name(media.stem + ".gentle.wav")
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(SR), "-af",
                                      f"highpass=f={GENTLE_HP}:poles=2,highpass=f={GENTLE_HP}:poles=2", "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout, np.float32)
    win = SR // 2
    rms = np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, len(x) - win, win)])
    noise = np.concatenate([x[i * win:(i + 1) * win] for i in np.argsort(rms)[:4]])   # the quietest 2 s
    y = noisereduce.reduce_noise(y=x, sr=SR, y_noise=noise, stationary=True, prop_decrease=prop, n_fft=2048)
    peak = float(np.abs(y).max())
    if peak > 0.97:  # a hot phone track decodes past full scale (long-03: 1.46); scale, never clip (the chain re-gains)
        y = y * (0.97 / peak)
    pcm =(np.clip(y, -1, 1 - 1 / 8388608) * 8388607).astype(np.int32)
    stereo = np.repeat(pcm[:, None], 2, axis=1).ravel().astype("<i4")
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(stereo.view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--gentle" in sys.argv:
        i = sys.argv.index("--gentle")
        nxt = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
        prop = float(nxt) if nxt.replace(".", "", 1).isdigit() else GENTLE_PROP
        args = [a for a in args if a != nxt]
        print(f"gentle: {gentle(args[0], args[1] if len(args) > 1 else None, prop)}")
        return
    rt60 = None
    if "--dereverb" in sys.argv:
        i = sys.argv.index("--dereverb")
        nxt = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
        rt60 = float(nxt) if nxt.replace(".", "", 1).isdigit() else DEREV_RT60
        args = [a for a in args if a != nxt]
    out = denoise(args[0], args[1] if len(args) > 1 else None, rt60)
    print(f"denoised: {out}")


if __name__ == "__main__":
    main()
