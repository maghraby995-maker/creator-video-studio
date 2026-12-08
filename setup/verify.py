"""Check every piece the studio needs and say how to fix each gap.

Usage: python setup/verify.py [--json]       (run from the studio root)
Each line is OK, WARN (works without it, or a later step fills it) or MISS (a step will fail).
Exit code 0 when nothing is MISS.
"""
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIN = os.name == "nt"
rows = []


def add(status, name, detail="", fix=""):
    rows.append({"status": status, "name": name, "detail": detail, "fix": fix})


def run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout + p.stderr).strip()
    except Exception as e:                                        # noqa: BLE001 - report, never crash
        return 1, str(e)


def which(name):
    hit = shutil.which(name)
    if not hit and WIN:                                          # winget installs land here, often not on PATH yet
        links = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Links" / f"{name}.exe"
        hit = str(links) if links.exists() else None
    return hit


def main():
    v = sys.version_info
    add("OK" if (3, 10) <= v[:2] <= (3, 13) else "MISS", "python", f"{platform.python_version()} at {sys.executable}",
        "" if (3, 10) <= v[:2] <= (3, 13) else "install Python 3.13 (python.org, tick 'Add to PATH'); 3.14 is too new for whisperx")

    for tool in ("ffmpeg", "ffprobe"):
        p = which(tool)
        add("OK" if p else "MISS", tool, p or "", "" if p else
            ("winget install Gyan.FFmpeg, then open a new terminal" if WIN else "brew install ffmpeg / apt install ffmpeg"))

    if WIN:
        bash = Path(r"C:\Program Files\Git\bin\bash.exe")
        add("OK" if bash.exists() else "MISS", "git bash", str(bash) if bash.exists() else "",
            "" if bash.exists() else "winget install Git.Git (finalize.sh and the runbook run in Git Bash)")

    for mod, pkg in (("numpy", "numpy"), ("PIL", "pillow"), ("cv2", "opencv-python"), ("pyrnnoise", "pyrnnoise"),
                     ("fontTools", "fonttools"), ("playwright", "playwright"), ("whisperx", "whisperx")):
        ok = importlib.util.find_spec(mod) is not None
        add("OK" if ok else "MISS", f"pip {pkg}", "", "" if ok else f"python -m pip install {pkg}  (or -r setup/requirements.txt)")

    if importlib.util.find_spec("torch"):
        code, out = run([sys.executable, "-c", "import torch;print(torch.__version__, torch.cuda.is_available())"])
        gpu = out.endswith("True")
        has_nv = bool(shutil.which("nvidia-smi"))
        if gpu:
            add("OK", "torch + GPU", out)
        elif has_nv:
            add("WARN", "torch + GPU", out, "NVIDIA card found but torch is the CPU build: see ONBOARDING.md 'CUDA torch'")
        else:
            add("WARN", "torch (CPU only)", out, "no NVIDIA GPU: transcription works but is slow; use --model medium --compute_type int8")
    else:
        add("MISS", "torch", "", "comes with whisperx: python -m pip install whisperx")

    if importlib.util.find_spec("whisperx"):
        code, out = run([sys.executable, "-m", "whisperx", "--help"], 180)
        add("OK" if code == 0 else "MISS", "whisperx cli", "" if code == 0 else out[-200:],
            "" if code == 0 else "reinstall: python -m pip install --force-reinstall whisperx==3.8.6")

    if importlib.util.find_spec("playwright"):
        probe = ("from playwright.sync_api import sync_playwright\n"
                 "with sync_playwright() as p:\n b=p.chromium.launch(channel='msedge',headless=True); b.close(); print('edge ok')")
        code, out = run([sys.executable, "-c", probe], 90)
        add("OK" if "edge ok" in out else "MISS", "edge for graphics", "" if "edge ok" in out else out[-200:],
            "" if "edge ok" in out else "install Microsoft Edge (preinstalled on Windows; Mac: microsoft.com/edge)")

    keyf = Path.home() / ".claude/secrets/elevenlabs.env"
    has_key = keyf.exists() and "ELEVENLABS_API_KEY=sk_" in keyf.read_text(encoding="utf-8", errors="ignore")
    add("OK" if has_key else "WARN", "scribe key", "" if has_key else "WhisperX only",
        "" if has_key else "optional: an ElevenLabs key in ~/.claude/secrets/elevenlabs.env gives better dialect transcripts (ONBOARDING step 9)")

    fonts = [f for f in (ROOT / "assets/fonts").glob("HouseFont.*")]
    add("OK" if fonts else "WARN", "house font", fonts[0].name if fonts else "",
        "" if fonts else "filled in onboarding question 2: copy the chosen .otf/.ttf to assets/fonts/HouseFont.otf")
    sfx = list((ROOT / "assets/sfx").glob("*.wav"))
    add("OK" if len(sfx) >= 10 else "MISS", "sfx pack", f"{len(sfx)} files", "" if len(sfx) >= 10 else "python workflows/synth-sfx.py")
    lut = ROOT / "assets/luts/House-Moody.cube"
    add("OK" if lut.exists() else "MISS", "house LUT", "", "" if lut.exists() else "python workflows/make-lut.py")
    models = [ROOT / "assets/models/face_detection_yunet_2023mar.onnx"]
    add("OK" if all(m.exists() for m in models) else "MISS", "face model", "", "" if all(m.exists() for m in models) else "re-extract the kit")

    left = [str(f.relative_to(ROOT)) for d in ("CLAUDE.md", ".claude", "workflows", "presets", "lanes")
            for f in ([ROOT / d] if (ROOT / d).is_file() else (ROOT / d).rglob("*"))
            if f.is_file() and f.suffix in {".md", ".py", ".json"} and "{{STUDIO_ROOT" in f.read_text(encoding="utf-8", errors="ignore")]
    add("OK" if not left else "MISS", "paths personalized", "" if not left else f"{len(left)} files",
        "" if not left else "python setup/personalize.py --handle <handle>")

    skills = Path.home() / ".claude/skills"
    router = [p for p in skills.glob("*-video-edit") if (p / "SKILL.md").exists()] if skills.exists() else []
    add("OK" if router else "WARN", "router skill", router[0].name if router else "",
        "" if router else "copy setup/router-skill/ to ~/.claude/skills/<handle>-video-edit/ and fill it (ONBOARDING step 4)")

    code, out = run([sys.executable, str(ROOT / "docs/check-links.py")], 60)
    add("OK" if code == 0 else "WARN", "doc links", "" if code == 0 else out[-200:])

    usage = shutil.disk_usage(ROOT)
    free = usage.free / 1e9
    add("OK" if free >= 30 else "WARN", "free disk", f"{free:.0f} GB", "" if free >= 30 else "keep 30 GB+ free: a 4K raw plus renders is 5-15 GB per job")

    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            line = f"{r['status']:<5}{r['name']:<22}{r['detail']}"
            print(line + (f"\n     -> {r['fix']}" if r["fix"] else ""))
        miss = sum(r["status"] == "MISS" for r in rows)
        print("setup green" if not miss else f"setup has {miss} gap(s)")
    sys.exit(1 if any(r["status"] == "MISS" for r in rows) else 0)


if __name__ == "__main__":
    main()
