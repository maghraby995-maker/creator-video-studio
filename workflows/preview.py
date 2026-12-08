"""ffmpeg render of the job: cut (polished audio if baked) + grade (long-form, preset LUT)
+ every built graphic + SFX cues + the music bed (audio/*.bed.wav, workflows/music-bed.py). Full 1080p by default.

The footage is camera/base.mp4 when workflows/camera.py has built it (relight, punch-ins, whips, already on the
cut timeline); otherwise the raw is trimmed per cuts.json. Audio always comes from cuts.json.

An intro (intro/intro.mp4, built by workflows/intro.py) is prepended when it exists; its sound tail rings on under
the first words. --no-intro leaves it off.

  default   -> outputs/<job>.preview.mp4  (review copy)
  --final   -> outputs/<job>.render.mp4   (upload master; finalize.sh promotes it to .final.mp4)
Usage: python workflows/preview.py projects/<job> [--final] [--width 1920] [--fast] [--cpu] [--no-grade] [--no-camera] [--no-intro]
"""
import json
import re
import subprocess
import sys
from pathlib import Path


JOIN_FADE = 0.01  # seconds of fade at each audio joint (short-03: clicks and clipped-sounding splices)
# screen mode: an ink gradient over the bottom of the footage, under the captions and the bottom moves
# (short-07: the monitor filled the frame to y 1500 and white captions and cards vanished on the white page)
SHADE_FROM, SHADE_FULL, SHADE_MAX = 0.46, 0.66, 0.86   # of the height: starts, reaches max, max ink alpha


def screen_shade(job):
    """A static RGBA gradient PNG for screen-mode jobs (presets/tiktok/raw README), else None."""
    src = job / "camera.src.json"
    if not src.exists() or json.loads(src.read_text(encoding="utf-8-sig")).get("mode") != "screen":
        return None
    import numpy as np
    from PIL import Image
    h, w = 1920, 1080
    y = np.linspace(0, 1, h)
    a = np.clip((y - SHADE_FROM) / (SHADE_FULL - SHADE_FROM), 0, 1) ** 1.6 * SHADE_MAX
    img = np.zeros((h, w, 4), np.uint8)
    img[..., :3] = (11, 10, 16)
    img[..., 3] = (a[:, None] * 255).astype(np.uint8)
    out = job / "camera" / "screen-shade.png"
    out.parent.mkdir(exist_ok=True)
    Image.fromarray(img, "RGBA").save(out)
    return out


def preset_lut(job):
    """The preset's grade LUT for a long-form job (RUN.md -> preset README -> Grade)."""
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    if re.search(r"\*\*format:\*\*\s*short-form", run):
        return None
    m = re.search(r"\*\*preset:\*\*\s*(presets/[^\s|]+)", run)
    repo = Path(__file__).resolve().parents[1]
    readme = repo / (m.group(1) if m else "presets/youtube/default/") / "README.md"
    hit = re.search(r"LUT: `([^`]+\.cube)`", readme.read_text(encoding="utf-8")) if readme.exists() else None
    lut = repo / hit.group(1) if hit else None
    return lut if lut and lut.exists() else None


def preset_grade_filter(job):
    """A preset may grade with an ffmpeg filter instead of a LUT: README -> "Grade filter: `<filter>`"
    (presets/youtube/podcast, podcast-*: the house LUT's violet tint read as bad light on a white set)."""
    run = (job / "RUN.md").read_text(encoding="utf-8-sig") if (job / "RUN.md").exists() else ""
    m = re.search(r"\*\*preset:\*\*\s*(presets/[^\s|]+)", run)
    readme = Path(__file__).resolve().parents[1] / (m.group(1) if m else "presets/youtube/default/") / "README.md"
    hit = re.search(r"Grade filter: `([^`]+)`", readme.read_text(encoding="utf-8")) if readme.exists() else None
    return hit.group(1) if hit else None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1])
    width = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 1920
    fast = "--fast" in sys.argv
    final = "--final" in sys.argv
    lut = None if "--no-grade" in sys.argv else preset_lut(job)
    gfilter = None if "--no-grade" in sys.argv or lut else preset_grade_filter(job)
    cuts = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))
    plan_path = job / "graphics-plan.json"
    graphics = json.loads(plan_path.read_text(encoding="utf-8-sig"))["graphics"] if plan_path.exists() else []
    graphics = [g for g in graphics if (job / "hf-graphics" / f"{g['id']}.mov").exists()]

    raw = job / cuts["source"]
    polished = raw.with_name(raw.stem + ".polished" + raw.suffix)
    sfx_path = job / "sfx-plan.json"
    cues = json.loads(sfx_path.read_text(encoding="utf-8-sig"))["cues"] if sfx_path.exists() else []
    sfx_dir = Path(__file__).resolve().parents[1] / "assets" / "sfx"
    cues = [c for c in cues if (sfx_dir / c["file"]).exists()]
    beds = sorted((job / "audio").glob("*.bed.wav"), key=lambda p: p.stat().st_mtime) if (job / "audio").is_dir() else []
    if beds:  # the music bed (workflows/music-bed.py): already levelled and cut-long, so it rides in as a cue at 0 s
        cues.append({"path": str(beds[-1]), "t": 0.0, "level_db": 0.0})

    camera = job / "camera" / "base.mp4"
    use_cam = camera.exists() and "--no-camera" not in sys.argv
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(polished if polished.exists() else raw)]
    if use_cam:
        args += ["-i", str(camera)]
    off = 2 if use_cam else 1  # input index of the first graphic
    for g in graphics:
        args += ["-i", str(job / "hf-graphics" / f"{g['id']}.mov")]
    for c in cues:
        args += ["-i", c.get("path") or str(sfx_dir / c["file"])]
    shade = screen_shade(job)
    if shade:
        args += ["-loop", "1", "-i", str(shade)]
    intro = job / "intro" / "intro.mp4"
    use_intro = intro.exists() and "--no-intro" not in sys.argv
    if use_intro:
        args += ["-i", str(intro)]
    a_main = "amain" if use_intro else "aout"

    f, parts = [], []
    speech = "speech" if cues else a_main
    for i, s in enumerate(cuts["segments"]):
        if not use_cam:
            f.append(f"[0:v]trim={s['in']}:{s['out']},setpts=PTS-STARTPTS[v{i}]")
        d = s["out"] - s["in"]  # 10 ms fades at every joint: a hard butt splice clicks
        f.append(f"[0:a]atrim={s['in']}:{s['out']},asetpts=PTS-STARTPTS,"
                 f"afade=t=in:d={JOIN_FADE}:curve=qsin,afade=t=out:st={max(0.0, d - JOIN_FADE):.3f}:d={JOIN_FADE}:curve=qsin[a{i}]")
        parts.append(f"[a{i}]" if use_cam else f"[v{i}][a{i}]")
    if use_cam:
        f.append(f"{''.join(parts)}concat=n={len(cuts['segments'])}:v=0:a=1[{speech}]")
        f.append("[1:v]setpts=PTS-STARTPTS[base]")
    else:
        f.append(f"{''.join(parts)}concat=n={len(cuts['segments'])}:v=1:a=1[base][{speech}]")
    last = "base"
    if shade:  # under the graphics, over the footage (scenes are graphics, so they stay untouched)
        k_sh = off + len(graphics) + len(cues)
        f.append(f"[{k_sh}:v]format=rgba[shd0]")
        f.append(f"[shd0][{last}]scale2ref[shd][bref]")  # the raw is 2160 wide when there is no camera layer
        f.append("[bref][shd]overlay=0:0:shortest=1[shaded]")
        last = "shaded"
    if lut:  # grade the footage only, under the graphics
        esc = str(lut).replace("\\", "/").replace(":", "\\:")
        f.append(f"[{last}]lut3d=file='{esc}':interp=tetrahedral[graded]")
        last = "graded"
    elif gfilter:
        f.append(f"[{last}]{gfilter}[graded]")
        last = "graded"
    frame_cfg = job / "frame.json"   # {"png": <repo path, RGBA, window transparent>, "box": [x, y, w, h] in 1920x1080}
    fr = json.loads(frame_cfg.read_text(encoding="utf-8-sig")) if frame_cfg.exists() else None
    cv = fr.get("canvas", [1920, 1080]) if fr else [1920, 1080]   # the frame's own canvas (4:5: podcast-*-4x5)
    sc = width / cv[0]
    inner = (round(fr["box"][2] * sc) // 2 * 2) if fr else width          # the video's own width in the output
    bw = 1920                                                             # the footage's width (camera/base.mp4 may be bigger)
    if use_cam:
        bw = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width",
                                 "-of", "csv=p=0", str(camera)], capture_output=True, text=True).stdout.split()[0])
    gp = json.loads(plan_path.read_text(encoding="utf-8-sig")) if plan_path.exists() else {}
    gw = (gp.get("canvas") or [1080 if gp.get("format") == "short-form" else 1920])[0]
    gscale = f"scale={bw}:-2:flags=lanczos," if bw != gw else ""         # the graphics are drawn at their canvas width
    for k, g in enumerate(graphics, start=off):
        f.append(f"[{k}:v]{gscale}format=yuva444p,setpts=PTS-STARTPTS+{g['start']}/TB[g{k}]")
        f.append(f"[{last}][g{k}]overlay=eof_action=pass:enable='between(t,{g['start']},{g['end']})'[o{k}]")
        last = f"o{k}"
    f.append(f"[{last}]scale={inner}:-2:flags=lanczos,setsar=1,format=yuv420p[{'vmain' if use_intro else 'vout'}]")
    if cues:
        first = off + len(graphics)
        f.append("[speech]aresample=48000[sp]")
        mix = ["[sp]"]
        for i, c in enumerate(cues):
            ms = int(round(c["t"] * 1000))
            f.append(f"[{first + i}:a]aresample=48000,volume={c['level_db']}dB,adelay={ms}|{ms}[s{i}]")
            mix.append(f"[s{i}]")
        # SFX ride on top of limited speech: the same true-peak ceiling on the master
        f.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,"
                 "aresample=192000,alimiter=limit=0.5012:level=disabled:latency=1,aresample=48000"
                 f"[{a_main}]")
    if use_intro:  # picture: intro then talk; sound: the talk starts on the cut, under the intro's tail
        k = off + len(graphics) + len(cues) + (1 if shade else 0)
        d_in = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                     "stream=duration", "-of", "csv=p=0", str(intro)],
                                    capture_output=True, text=True, check=True).stdout.split()[0])  # newer ffprobe repeats it under a stream group (long-05)
        ms = int(round(d_in * 1000))
        f.append(f"[{k}:v]scale={inner}:-2:flags=lanczos,setsar=1,fps=30,format=yuv420p[iv]")
        f.append("[iv][vmain]concat=n=2:v=1:a=0[vout]")
        f.append(f"[{k}:a]aresample=48000[ia]")
        f.append(f"[{a_main}]adelay={ms}|{ms}[ad]")
        f.append("[ia][ad]amix=inputs=2:duration=longest:normalize=0,"
                 "aresample=192000,alimiter=limit=0.5012:level=disabled:latency=1,aresample=48000[aout]")

    out = job / "outputs" / f"{job.name}.{'render' if final else 'preview'}.mp4"
    quality = ["-preset", "slow", "-crf", "16", "-profile:v", "high", "-movflags", "+faststart"] if final else               ["-preset", "veryfast" if fast else "medium", "-crf", "26" if fast else "18"]
    out.parent.mkdir(exist_ok=True)
    # the graph goes in a file (ffmpeg's "-/option file" form): 58 graphics + 122 SFX ran past Windows' 32k command line (long-02)
    if fr:                           # the whole video (intro included) sits in a branded frame (podcast-*, 2026-12-05)
        fx, fy, fw, fh = [round(v * sc) // 2 * 2 for v in fr["box"]]
        ow, oh = width, round(cv[1] * sc) // 2 * 2
        k_fr = args.count("-i")
        args += ["-loop", "1", "-i", str(Path(__file__).resolve().parents[1] / fr["png"])]
        f = [ln.replace("[vout]", "[vpre]") for ln in f]
        f.append(f"[vpre]scale={fw}:{fh}:flags=lanczos,setsar=1[vin]")
        f.append(f"[vin]pad={ow}:{oh}:{fx}:{fy}:color=0xF2EEE4[vpad]")
        f.append(f"[{k_fr}:v]scale={ow}:{oh}:flags=lanczos,format=rgba[fpng]")
        f.append(f"[vpad][fpng]overlay=0:0:shortest=1,setsar=1,format=yuv420p[vout]")
        # frame.json "promo": the channel ident, full screen (outside the frame), after the hook and again at the end:
        # hook -> promo -> episode -> promo (podcast-*, the creator 2026-12-06)
        if fr.get("promo") and use_intro and "--no-promo" not in sys.argv:
            k_p = args.count("-i")
            args += ["-i", str(Path(__file__).resolve().parents[1] / fr["promo"])]
            f = [ln.replace("[vout]", "[vfull]").replace("[aout]", "[afull]") for ln in f]
            f += ["[vfull]split[vf1][vf2]",
                  f"[vf1]trim=0:{d_in:.3f},setpts=PTS-STARTPTS[vh]",
                  f"[vf2]trim=start={d_in:.3f},setpts=PTS-STARTPTS[vm]",
                  "[afull]aformat=sample_rates=48000:channel_layouts=stereo,asplit[af1][af2]",
                  f"[af1]atrim=0:{d_in:.3f},asetpts=PTS-STARTPTS[ah]",
                  f"[af2]atrim=start={d_in:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02[am]",
                  f"[{k_p}:v]scale={ow}:{oh}:flags=lanczos,fps=30,setsar=1,format=yuv420p,split[p1][p2]",
                  f"[{k_p}:a]aresample=48000,aformat=channel_layouts=stereo,asplit[pa1][pa2]",
                  "[vh][ah][p1][pa1][vm][am][p2][pa2]concat=n=4:v=1:a=1[vout][aout]"]
    graph = out.with_name(out.stem + ".filtergraph.txt")
    graph.write_text(";\n".join(f), encoding="utf-8")
    # previews encode on the GPU (NVENC, 2026-12-08): the upload master (--final) stays on x264 for quality
    nvenc = ["-c:v", "h264_nvenc", "-preset", "p3" if fast else "p5", "-rc", "vbr", "-cq", "28" if fast else "19",
             "-b:v", "0", "-pix_fmt", "yuv420p"]
    x264 = ["-c:v", "libx264", *quality]
    tail = ["-r", "30", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", str(out)]
    head = args + ["-/filter_complex", str(graph), "-map", "[vout]", "-map", "[aout]"]
    if final or "--cpu" in sys.argv or subprocess.run(head + nvenc + tail).returncode != 0:
        if not final and "--cpu" not in sys.argv:
            print("NVENC failed, rendering the preview on the CPU (x264)")
        subprocess.run(head + x264 + tail, check=True)
    print(f"{'render' if final else 'preview'}: {out}" + (f" (graded: {lut.name})" if lut else " (graded: preset filter)" if gfilter else " (no grade)")
          + (" (camera layer)" if use_cam else "") + (" (intro prepended)" if use_intro else ""))


if __name__ == "__main__":
    main()
