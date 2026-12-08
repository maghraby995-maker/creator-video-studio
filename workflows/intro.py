"""A no-speech intro (b-roll the creator films before the talk) -> projects/<job>/intro/intro.mp4.

preview.py prepends intro/intro.mp4 to the preview and the final when it exists, so the talk's cut,
graphics and SFX keep their own timeline. Spec: projects/<job>/intro/intro.json

  {"source": "intro/Intro.raw.mp4",
   "pieces": [{"in": 1.1, "out": 1.8, "speed": 1}, {"in": 2.4, "out": 10.0, "speed": 4}, ...],
   "grade": "eq=contrast=1.06:saturation=1.08",           # optional, ffmpeg filter on the footage
   "flashes": [{"src_t": 1.80, "peak": 0.22, "decay": 0.25}],          # exposure bloom, source time
   "tints": [{"src_t": 18.87, "color": "8B5CF6", "peak": 0.35, "decay": 0.6}],
   "out_flash": 0.12,                                       # exposure ramp over the last N s, into the cut
   "raw_audio_db": null,                                    # null mutes the camera sound
   "sfx": [{"file": "switch.wav", "src_t": 1.80, "level_db": -2},       # src_t = source time, or
           {"file": "riser.wav", "end_t": "end", "level_db": -6},       # t / end_t = output time ("end")
           {"file": "hit-soft.wav", "t": "end", "level_db": -8}],       # on the cut, rings into the tail
   "overlays": [{"png": "intro/title.png", "from": 4.6, "to": "end", "fade": 0.25},
                {"kinetic": {"move": "kinetic-title", "anchor": "top", "text": "اليوم [y]الخامس[/y]", "words": [0.1, 0.4]},
                 "from": 6.7, "to": "end", "zoom": 1.45, "y": 111}],   # any kinetic.py move, times relative to "from";
                                                            # zoom scales the canvas about its centre, y moves it
   "tail": 1.2,                                             # seconds of sound that ring on under the talk
   "audio": "polish",                                       # a talking intro (long-02): keep the camera sound, run the
                                                            # house chain and gain the kept speech to -17 LUFS
   "denoise": "rnnoise",                                    # with "polish": workflows/denoise.py first (a fan, long-02);
                                                            # "gentle": denoise.py --gentle (long-03: RNNoise crackled)
   a piece may carry "zoom": 1.12 and "center": [x, y]      # a punch-in, so a jump cut between takes reads as a cut
   "push": {"from": "end-1.3", "zoom": 3.2, "center": [0.66, 0.45]}}   # zoom into a point of the frame (a monitor)
                                                            # over the last stretch, accelerating, motion-blurred

The canvas follows the job's format (RUN.md): 1080x1920 for short-form, 1920x1080 for long-form.

Fast pieces are frame-blended (tmix over `speed` frames) so the ramp reads as motion blur, not stutter.
The audio runs `tail` seconds past the picture (a hit on the cut rings into the first words); preview.py mixes
that tail under the talk. The mix is limited to the same -6 dBTP ceiling as the talk.
Prints the output length and each piece's start.
Usage: python workflows/intro.py projects/<job>
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SFX = REPO / "assets" / "sfx"
FPS = 30
JOIN_FADE = 0.01  # seconds of fade at each audio joint, as in preview.py


def canvas(job):
    import re
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    return (1920, 1080) if re.search(r"\*\*format:\*\*\s*long-form", run) else (1080, 1920)


def polished(job, src, pieces, denoise=False):
    """The source's sound through the house chain (workflows/voice-gain.py), gained so the kept pieces sit at the
    target, and re-aligned against the raw (afftdn delays it, archive#av-sync). Cached next to the source."""
    vg = load_module(REPO / "workflows" / "voice-gain.py")
    lag_of = load_module(REPO / "workflows" / "audio-polish.py").audio_lag
    out = src.with_name(src.stem + ".polished.wav")
    if out.exists() and out.stat().st_mtime > (job / "intro" / "intro.json").stat().st_mtime:
        return out
    a_src, cleanup = src, vg.CLEANUP
    if denoise == "gentle":  # the original sound, a little noise off (long-03: RNNoise put a crackle in)
        g = src.with_name(src.stem + ".gentle.wav")
        a_src, cleanup = (g if g.exists() else load_module(REPO / "workflows" / "denoise.py").gentle(src)), "highpass=f=80"
    elif denoise:  # workflows/denoise.py removes the fan; then only the rumble cut is left of the chain
        a_src, cleanup = load_module(REPO / "workflows" / "denoise.py").denoise(src), vg.CLEANUP_DENOISED
    stats = vg.measure(a_src, [{"in": p["in"], "out": p["out"]} for p in pieces], cleanup)
    gain = vg.TARGET_LUFS - float(stats["input_i"])
    chain = f"{cleanup},volume={gain:.2f}dB"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a_src), "-vn", "-af", chain, "-ar", "48000", "-c:a", "pcm_s24le",
                    str(out)], check=True)
    lag = lag_of(src, out, at=pieces[0]["in"] + 0.5, n_s=min(8.0, pieces[0]["out"] - pieces[0]["in"] - 1.0))
    if abs(lag) > 0.002:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a_src), "-vn", "-af",
                        f"{chain},atrim=start={lag:.5f},asetpts=PTS-STARTPTS", "-ar", "48000", "-c:a", "pcm_s24le", str(out)],
                       check=True)
    print(f"intro sound: {gain:+.1f} dB to {vg.TARGET_LUFS} LUFS, re-aligned {lag * 1000:+.1f} ms")
    return out


def load_module(path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def kinetic_mov(job, gid, spec, dur):
    """Render one kinetic.py move on the intro's clock and move it into intro/ (out of the talk's hf-graphics)."""
    path = REPO / ".claude" / "skills" / "graphics-build" / "kinetic.py"
    mod = importlib.util.spec_from_file_location("kinetic", path)
    kinetic = importlib.util.module_from_spec(mod)
    mod.loader.exec_module(kinetic)
    g = dict(spec, id=gid, start=0.0, end=round(dur, 3))
    mov = kinetic.render(g, job)
    dest = job / "intro" / mov.name
    shutil.move(str(mov), dest)
    shutil.rmtree(job / "hf-graphics" / gid, ignore_errors=True)
    return dest


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1]).resolve()
    spec = json.loads((job / "intro" / "intro.json").read_text(encoding="utf-8-sig"))
    src = job / spec["source"]
    pieces = spec["pieces"]
    cw, ch = canvas(job)

    starts, t = [], 0.0
    for p in pieces:
        starts.append(t)
        t += (p["out"] - p["in"]) / p.get("speed", 1)
    total = t

    def out_t(src_t):
        for p, s in zip(pieces, starts):
            if p["in"] <= src_t <= p["out"]:
                return s + (src_t - p["in"]) / p.get("speed", 1)
        sys.exit(f"src_t {src_t} is not inside any piece")

    def when(c):
        if "src_t" in c:
            return out_t(c["src_t"])
        if "end_t" in c:
            end = total if c["end_t"] == "end" else c["end_t"]
            return end - wav_len(SFX / c["file"])
        return total if c["t"] == "end" else c["t"]

    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)]
    f, vs, as_ = [], [], []
    raw_db = spec.get("raw_audio_db")
    a_in = "0:a"
    if spec.get("audio") == "polish":
        args += ["-i", str(polished(job, src, pieces, {"rnnoise": True, "gentle": "gentle"}.get(spec.get("denoise"), False)))]
        a_in, raw_db = "1:a", 0.0
    for i, p in enumerate(pieces):
        k = p.get("speed", 1)
        chain = f"[0:v]trim={p['in']}:{p['out']},setpts=PTS-STARTPTS"
        if k > 1:
            chain += f",tmix=frames={max(2, round(k))},setpts=PTS/{k}"
        if p.get("zoom", 1.0) != 1.0:  # punch-in about a point, kept inside the frame
            z, (px, py) = p["zoom"], p.get("center", [0.5, 0.5])
            chain += (f",crop=iw/{z}:ih/{z}:'min(max(0,iw*{px}-iw/{z}/2),iw-iw/{z})'"
                      f":'min(max(0,ih*{py}-ih/{z}/2),ih-ih/{z})'")
        f.append(chain + f",fps={FPS},scale={cw}:{ch}:flags=lanczos,setsar=1[v{i}]")
        vs.append(f"[v{i}]")
        if raw_db is not None:
            d = (p["out"] - p["in"]) / k
            f.append(f"[{a_in}]atrim={p['in']}:{p['out']},asetpts=PTS-STARTPTS,atempo={min(k, 2.0)}"
                     + (f",atempo={k / 2.0}" if k > 2 else "") + f",volume={raw_db}dB,"
                     f"afade=t=in:d={JOIN_FADE}:curve=qsin,afade=t=out:st={max(0.0, d - JOIN_FADE):.3f}:d={JOIN_FADE}:curve=qsin[a{i}]")
            as_.append(f"[a{i}]")
    f.append(f"{''.join(vs)}concat=n={len(pieces)}:v=1:a=0[cut]")
    last = "cut"
    n_in = 2 if a_in == "1:a" else 1
    if spec.get("push"):  # zoom into a point over the last stretch: accelerating, frame-blended like a fast ramp
        pu = spec["push"]
        t0 = total + float(str(pu["from"]).replace("end", "")) if str(pu["from"]).startswith("end") else float(pu["from"])
        n = max(2, round((total - t0) * FPS))
        z, (px, py) = pu.get("zoom", 3.0), pu.get("center", [0.5, 0.5])
        sub = 4  # the zoom is sampled 4x per frame and averaged: a smooth zoom blur, not 3 ghost copies (long-02)
        zz = f"1+{z - 1}*pow(on/{n * sub},3)"
        f.append(f"[{last}]split[pa][pb]")
        f.append(f"[pa]trim=0:{t0:.4f},setpts=PTS-STARTPTS[pa2]")
        f.append(f"[pb]trim={t0:.4f},setpts=PTS-STARTPTS,fps={FPS * sub},scale={cw * 2}:{ch * 2}:flags=lanczos,"
                 f"zoompan=z='{zz}':x='iw*{px}-iw/zoom*{px}':y='ih*{py}-ih/zoom*{py}':d=1:s={cw}x{ch}:fps={FPS * sub},"
                 f"tmix=frames={sub},fps={FPS},setsar=1[pb2]")
        f.append("[pa2][pb2]concat=n=2:v=1:a=0[pushed]")
        last = "pushed"
    if spec.get("grade"):
        f.append(f"[{last}]{spec['grade']}[gr]")
        last = "gr"
    bloom = [f"{fl.get('peak', 0.2)}*exp(-(t-{out_t(fl['src_t']):.3f})/{fl.get('decay', 0.25)})"
             f"*gte(t,{out_t(fl['src_t']):.3f})" for fl in spec.get("flashes", [])]
    if spec.get("out_flash"):
        d = spec["out_flash"]
        bloom.append(f"0.5*pow(max(0,(t-{total - d:.3f})/{d}),2)")
    if bloom:
        f.append(f"[{last}]eq=brightness='{'+'.join(bloom)}':eval=frame[bl]")
        last = "bl"

    for j, tint in enumerate(spec.get("tints", [])):
        at, dec = out_t(tint["src_t"]), tint.get("decay", 0.6)
        f.append(f"color=c=0x{tint['color']}:s={cw}x{ch}:r={FPS}:d={total:.3f},format=rgba,"
                 f"colorchannelmixer=aa={tint.get('peak', 0.35)},"
                 f"fade=t=in:st={max(0.0, at - 0.03):.3f}:d=0.03:alpha=1,fade=t=out:st={at:.3f}:d={dec}:alpha=1[tc{j}]")
        f.append(f"[{last}][tc{j}]overlay=shortest=1[ti{j}]")
        last = f"ti{j}"
    for j, o in enumerate(spec.get("overlays", [])):
        a, b, fd = o["from"], total if o["to"] == "end" else o["to"], o.get("fade", 0.25)
        if "kinetic" in o:  # the move animates itself in; it is cut, not faded, at the end of the intro
            mov = kinetic_mov(job, f"intro-{j + 1:02d}", o["kinetic"], b - a)
            args += ["-i", str(mov)]
            z = o.get("zoom", 1.0)
            f.append(f"[{n_in}:v]format=yuva444p," + (f"scale=iw*{z}:ih*{z}:flags=lanczos," if z != 1.0 else "")
                     + f"setpts=PTS-STARTPTS+{a}/TB[ov{j}]")
        else:
            args += ["-loop", "1", "-t", f"{total:.3f}", "-i", str(job / o["png"])]
            f.append(f"[{n_in}:v]format=rgba,fade=t=in:st={a}:d={fd}:alpha=1"
                     + (f",fade=t=out:st={b - fd:.3f}:d={fd}:alpha=1" if o["to"] != "end" else "") + f"[ov{j}]")
        f.append(f"[{last}][ov{j}]overlay=x=(W-w)/2:y={o.get('y', 0)}:eof_action=pass:enable='between(t,{a},{b})'[ol{j}]")
        last = f"ol{j}"
        n_in += 1
    f.append(f"[{last}]format=yuv420p[vout]")

    mix = []
    if as_:
        f.append(f"{''.join(as_)}concat=n={len(as_)}:v=0:a=1,aresample=48000,aformat=channel_layouts=stereo[raw]")
        mix.append("[raw]")
    for i, c in enumerate(spec.get("sfx", [])):
        args += ["-i", str(SFX / c["file"])]
        ms = max(0, int(round(when(c) * 1000)))
        f.append(f"[{n_in}:a]aresample=48000,volume={c.get('level_db', 0)}dB,adelay={ms}|{ms}[s{i}]")
        mix.append(f"[s{i}]")
        n_in += 1
    tail = spec.get("tail", 0.0)
    f.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{total + tail:.3f}[pad]")
    mix.insert(0, "[pad]")
    f.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,"
             "aresample=192000,alimiter=limit=0.5012:level=disabled:latency=1,aresample=48000"
             + (f",afade=t=out:st={total:.3f}:d={tail}" if tail else "") + "[aout]")

    out = job / "intro" / "intro.mp4"
    subprocess.run(args + ["-filter_complex", ";".join(f), "-map", "[vout]", "-map", "[aout]", "-dn", "-map_chapters", "-1",  # phone raws carry a data track (long-05)
                           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-r", str(FPS), "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", str(out)], check=True)
    print(f"intro: {out} ({total:.2f} s picture, +{tail} s sound tail)")
    for p, s in zip(pieces, starts):
        print(f"  {s:5.2f}s  src {p['in']:6.2f}-{p['out']:6.2f}  x{p.get('speed', 1)}")


def wav_len(path):
    import wave
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


if __name__ == "__main__":
    main()
