"""rough-cut helper: WhisperX json + drops.json -> words.json + cuts.json, boundaries snapped to the waveform.

  python .claude/skills/rough-cut/build-cuts.py <job> words   # WhisperX -> canonical words.json (+ corrections), prints indexed text
  python .claude/skills/rough-cut/build-cuts.py <job> cuts    # words.json + drops.json -> cuts.json

drops.json (written by the editor after reading the indexed text AND watching the non-speech parts):
  {"drops": [{"from": 12, "to": 30, "why": "false start"}],   # inclusive word indices
   "keep":  [{"from_s": 0.0, "to_s": 4.74, "why": "hook: counting money"}],   # source seconds, visual moments with no speech
   "cut_s": [{"from_s": 33.18, "to_s": 34.10, "why": "false start hidden in a stretched word"}],   # source seconds, cut as given
   "max_pause": 0.30}                                          # optional: the preset's pause limit (default MAX_PAUSE)
Dead air is removed automatically, from the SOUND, not the word times: every quiet stretch (within
SILENCE_OVER_FLOOR_DB of the room tone) longer than max_pause inside the kept speech is cut, with a short tail and
onset kept. Every cut edge snaps to the nearest quiet gap within SNAP_REACH of the transcript's word edge, or failing
that to the quietest 10 ms beside it. WhisperX word times can be 0.3 s off on a noisy take (short-03), and cuts that
trusted them clipped words. A piece left between two cuts with no word starting in it, shorter than FILLER_S, is a
filler sound and is dropped too.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
MAX_PAUSE = 0.55      # longer pauses between kept words become a cut
MERGE_GAP = 0.15      # segments closer than this are joined
FILLER_S = 0.6        # a wordless piece between inner silences, shorter than this, is a filler sound
SILENCE_OVER_FLOOR_DB = 6.0   # quiet = within 6 dB of the room tone (short-03: +8 dB called the soft ends of words quiet)
QUIET_MIN = 0.04              # a quiet gap must last this long to take a cut
SNAP_REACH = 0.60             # how far from the transcript's word edge a cut may move to find a quiet gap
VALLEY_REACH = 0.10           # no gap in reach: the cut lands on the quietest 10 ms within this of the edge
TAIL, ONSET = 0.06, 0.05      # quiet kept after the last sound and before the first one, at every cut
DENOISED_QUIET_DB = -48.0     # on workflows/denoise.py's output: the gaps between words in running speech dip to ~-30
STRETCH_S = 1.0               # a word this long is flagged by `words`: it may hide speech the transcript skipped


def apply_corrections(words, fixes):
    """Multi-word keys merge into one word spanning the matched words' times."""
    norm = lambda s: re.sub(r"[^\w]", "", s.lower())  # noqa: E731
    for bad, good in fixes.items():
        key = [norm(k) for k in bad.split()]
        i = 0
        while i + len(key) <= len(words):
            if [norm(w["word"]) for w in words[i:i + len(key)]] == key:
                words[i:i + len(key)] = [{"word": good, "start": words[i]["start"], "end": words[i + len(key) - 1]["end"]}]
            i += 1
    return words


def load_words(job):
    cuts = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))
    raw = json.loads((job / "transcript" / (Path(cuts["source"]).stem + ".json")).read_text(encoding="utf-8-sig"))
    fixes = json.loads((REPO / "transcript-corrections.json").read_text(encoding="utf-8-sig"))["corrections"]
    words = []
    for seg in raw["segments"]:
        for w in seg.get("words", []):
            words.append({"word": w["word"].strip(), "start": w.get("start"), "end": w.get("end")})
    # words without timestamps (digits etc.) borrow their neighbours' edges
    for i, w in enumerate(words):
        if w["start"] is None:
            prev = next((x["end"] for x in reversed(words[:i]) if x["end"] is not None), 0.0)
            w["start"] = prev
        if w["end"] is None:
            nxt = next((x["start"] for x in words[i + 1:] if x["start"] is not None), w["start"] + 0.3)
            w["end"] = max(w["start"], nxt)
    words = apply_corrections(words, fixes)
    # per-job timing fixes: WhisperX can stretch one word over a false start it didn't transcribe
    retime = job / "transcript" / "retime.json"
    if retime.exists():
        for r in json.loads(retime.read_text(encoding="utf-8-sig"))["retime"]:
            words[r["word"]].update(start=r["start"], end=r["end"])
    # WhisperX can report the language of its first loaded aligner ("en") instead of the detected one
    arabic = sum(1 for w in words if re.search(r"[؀-ۿ]", w["word"]))
    lang = "ar" if arabic > len(words) / 2 else raw.get("language")
    return {"language": lang, "words": words}


def noise_floor(raw_path):
    """10th percentile of 50 ms RMS windows: the room tone this recording sits on."""
    v = sorted(rms_windows(raw_path, 0.05))
    return v[len(v) // 10] if v else -60.0


def rms_windows(raw_path, win):
    """RMS level (dB) of consecutive win-second windows. The resample sits inside the filter graph: as output
    options, -ac/-ar run after it, so the windows were 3x shorter than their label (fixed 2026-10-03)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw_path), "-vn", "-af",
                        f"pan=mono|c0=c0,aresample=16000,asetnsamples=n={round(16000 * win)}:p=0,astats=metadata=1:reset=1,"
                        "ametadata=mode=print:key=lavfi.astats.Overall.RMS_level", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [-99.0 if x == "-inf" else float(x) for x in re.findall(r"RMS_level=(-inf|-?[\d.]+)", r.stderr)]


def quiet_runs(lv, thr, win=0.01, min_len=QUIET_MIN):
    """(start, end) of the stretches whose RMS stays under thr for min_len or longer.
    Relative to the room: a fixed -35 dB found no silence at all in a noisy phone recording (short-01).
    RMS, not silencedetect's per-sample peaks: by an open window the noise peaks cross the threshold inside
    pauses, and silencedetect found 4 of the 9 pauses in short-02."""
    out, start = [], None
    for i, db in enumerate(list(lv) + [0.0]):
        if db < thr and start is None:
            start = i
        elif db >= thr and start is not None:
            if (i - start) * win >= min_len:
                out.append((round(start * win, 3), round(i * win, 3)))
            start = None
    return out


def valley(lv, a, b, win=0.01):
    """Time of the quietest window (3-tap smoothed RMS) in [a, b]."""
    i0 = max(0, int(a / win))
    i1 = min(len(lv), max(i0 + 1, int(b / win)))
    seg = np.array(lv[i0:i1])
    if len(seg) > 3:
        seg = np.convolve(seg, np.ones(3) / 3, mode="same")
    return (i0 + int(np.argmin(seg))) * win + win / 2


def cut_in(t, lv, quiet):
    """A run that starts at transcript time t begins just before the sound does: at the end of the nearest quiet gap
    (within SNAP_REACH before t, or a little after it), minus ONSET."""
    near = [(a, b) for a, b in quiet if t - SNAP_REACH <= b <= t + 0.15]
    if near:
        a, b = min(near, key=lambda g: abs(g[1] - t))
        return max(b - ONSET, a + 0.01)  # the onset stays inside the gap: a short gap can sit right after a breath
    return valley(lv, t - VALLEY_REACH, t + 0.03)


def cut_out(t, lv, quiet):
    near = [(a, b) for a, b in quiet if t - 0.15 <= a <= t + SNAP_REACH]
    if near:
        a, b = min(near, key=lambda g: abs(g[0] - t))
        return min(a + TAIL, b - 0.01)  # the tail stays inside the gap (short-04: a 60 ms gap, then a breath)
    return valley(lv, t - 0.03, t + VALLEY_REACH)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    job = REPO / "projects" / sys.argv[1]
    mode = sys.argv[2]
    wpath = job / "transcript" / "words.json"

    if mode == "words":
        data = load_words(job)
        wpath.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        line = []
        for i, w in enumerate(data["words"]):
            line.append(f"[{i}]{w['word']}")
            if w["word"].endswith((".", "?", "!", "؟")) or len(line) >= 14:
                print(f"{data['words'][i - len(line) + 1]['start']:7.2f}  " + " ".join(line))
                line = []
        if line:
            print("         " + " ".join(line))
        print(f"\n{len(data['words'])} words, language={data['language']} -> {wpath}")
        # a word stretched over a second can hide sound the transcript skipped: a false start (short-05),
        # a whole repeated phrase (short-06 'اللي' 1.3 s over 'يعني أنا اللي بنيت سيستم' said twice)
        long = [(i, w) for i, w in enumerate(data["words"]) if w["end"] - w["start"] >= STRETCH_S]
        if long:
            print(f"stretched words (transcribe each span alone, retime.json / cut_s if it hides speech): "
                  + ", ".join(f"[{i}]{w['word']} {w['start']:.2f}-{w['end']:.2f}" for i, w in long))
        return

    data = json.loads(wpath.read_text(encoding="utf-8-sig"))
    words = data["words"]
    dpath = job / "transcript" / "drops.json"
    dcfg = json.loads(dpath.read_text(encoding="utf-8-sig")) if dpath.exists() else {}
    drops, max_pause = dcfg.get("drops", []), dcfg.get("max_pause", MAX_PAUSE)
    dropped = set()
    for d in drops:
        dropped.update(range(d["from"], d["to"] + 1))
    kept = [i for i in range(len(words)) if i not in dropped]

    runs, cur = [], [kept[0]]  # runs break at the editor's drops only; pauses come from the sound below
    for a, b in zip(kept, kept[1:]):
        if b == a + 1:
            cur.append(b)
        else:
            runs.append(cur)
            cur = [b]
    runs.append(cur)

    cuts = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))
    raw_path = job / cuts["source"]
    den = raw_path.with_name(raw_path.stem + ".denoised.wav")  # workflows/denoise.py: pauses read true under a fan (long-02)
    lv_path = den if den.exists() else raw_path
    lv = rms_windows(lv_path, 0.01)
    thr = noise_floor(lv_path) + SILENCE_OVER_FLOOR_DB
    if den.exists():  # the denoised room is digital silence: a pause is anything under -48 dBFS, not under the floor + 6
        thr = max(thr, DENOISED_QUIET_DB)
    quiet = quiet_runs(lv, thr)
    segs, inner, fillers = [], 0, []
    for r in runs:
        s = max(0.0, cut_in(words[r[0]]["start"], lv, quiet))
        e = cut_out(words[r[-1]]["end"], lv, quiet)
        # quiet stretches inside the kept speech: pauses and hesitations, wherever the transcript put its words
        pieces, at = [], s
        for a, b in quiet:
            if at < a and b < e and b - a > max_pause:
                pieces.append((at, a + TAIL))
                at = b - ONSET
        pieces.append((at, e))
        inner += len(pieces) - 1
        for p_in, p_out in pieces:
            ws = [i for i in r if p_in - 0.05 <= words[i]["start"] < p_out]
            if not ws and len(pieces) > 1 and p_out - p_in < FILLER_S:
                fillers.append(f"{p_in:.2f}-{p_out:.2f}")
                continue
            text = " ".join(words[i]["word"] for i in ws)
            if segs and p_in - segs[-1]["out"] < MERGE_GAP:
                segs[-1]["out"] = max(segs[-1]["out"], p_out)
                segs[-1]["text"] += " " + text
            else:
                segs.append({"in": round(p_in, 3), "out": round(p_out, 3), "text": text})
    for a, b in zip(segs, segs[1:]):  # never overlap
        if a["out"] > b["in"]:
            mid = round((a["out"] + b["in"]) / 2, 3)
            a["out"], b["in"] = mid, mid
    for s in segs:
        s["out"] = round(s["out"], 3)

    for c in dcfg.get("cut_s", []):  # sound the transcript can't see (a false start inside a stretched word): cut as given
        out = []
        for sg in segs:
            if c["to_s"] <= sg["in"] or c["from_s"] >= sg["out"]:
                out.append(sg)
                continue
            if c["from_s"] - sg["in"] > 0.05:
                out.append({**sg, "out": round(c["from_s"], 3)})
            if sg["out"] - c["to_s"] > 0.05:
                out.append({**sg, "in": round(c["to_s"], 3), "text": sg["text"] + " [after cut_s]"})
        segs = out

    for k in (json.loads(dpath.read_text(encoding="utf-8-sig")).get("keep", []) if dpath.exists() else []):
        segs.append({"in": round(k["from_s"], 3), "out": round(k["to_s"], 3), "text": f"[keep: {k['why']}]"})
    segs.sort(key=lambda x: x["in"])
    merged = []
    for sg in segs:  # a keep range joins the speech it touches
        if merged and sg["in"] - merged[-1]["out"] < MERGE_GAP:
            merged[-1]["out"] = max(merged[-1]["out"], sg["out"])
            merged[-1]["text"] += " " + sg["text"]
        else:
            merged.append(dict(sg))
    segs = merged

    cuts["segments"] = segs
    (job / "transcript" / "cuts.json").write_text(json.dumps(cuts, ensure_ascii=False, indent=1), encoding="utf-8")
    src_len = words[-1]["end"]
    kept_len = sum(s["out"] - s["in"] for s in segs)
    print(f"{len(segs)} segments, {kept_len:.1f}s kept of ~{src_len:.1f}s ({len(dropped)} words dropped by edit, "
          f"{len(runs) - 1} drop edges, {inner} pauses > {max_pause}s cut from the sound) -> cuts.json")
    if fillers:
        print(f"wordless filler pieces dropped (check by ear): {', '.join(fillers)}")


if __name__ == "__main__":
    main()
