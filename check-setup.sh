#!/usr/bin/env bash
# Check the tools the pipeline needs. Usage: ./check-setup.sh
cd "$(dirname "$0")"
ok=1
chk() { if command -v "$1" >/dev/null 2>&1; then echo "ok   $1"; else echo "MISS $1  ($2)"; ok=0; fi; }
chk ffmpeg  "every step: cut, polish, grade, graphics, SFX, render"
chk ffprobe "intake, qa"
chk python  "every script"
if python -m whisperx --help >/dev/null 2>&1; then echo "ok   whisperx (python -m whisperx)"; else echo "MISS whisperx  (step 2: python -m pip install whisperx)"; ok=0; fi
if python -c "import playwright" >/dev/null 2>&1; then echo "ok   playwright (kinetic graphics, drives installed Edge)"; else echo "MISS playwright  (step 5 kinetic moves: python -m pip install playwright)"; ok=0; fi
for d in assets/luts assets/sfx assets/fonts; do [[ -d "$d" ]] && echo "ok   $d" || { echo "MISS $d"; ok=0; }; done
python docs/check-links.py || ok=0
(( ok )) && echo "setup green" || { echo "setup has gaps"; exit 1; }
