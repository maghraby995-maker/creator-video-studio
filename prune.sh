#!/usr/bin/env bash
# Prune cold jobs: for finalized jobs untouched for N days (default 30), drop raw/ and caches.
# Keeps RUN.md, transcript/, graphics source and the final. Usage: ./prune.sh [days] [--apply]
set -euo pipefail
cd "$(dirname "$0")"
days="${1:-30}"; apply=0; [[ "${2:-}" == "--apply" ]] && apply=1
for d in projects/*/; do
  job="$(basename "$d")"; [[ "$job" == _template ]] && continue
  [[ -f "$d/outputs/$job.final.mp4" ]] || continue
  [[ -n "$(find "$d" -newermt "-$days days" -print -quit)" ]] && continue
  for x in "$d/raw" "$d"/hf-graphics/*/cache "$d/audio/sfx"; do
    [[ -e "$x" ]] || continue
    if (( apply )); then rm -rf "$x"; else echo "would remove $x"; fi
  done
done
