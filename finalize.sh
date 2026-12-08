#!/usr/bin/env bash
# Step 08: promote the lane's render to the one canonical final, hard-link it into projects/<job>/upload/
# (inbox.py handoff: the folder the creator posts from; nothing goes to Downloads, so the system drive stays clean),
# and clean intermediates while keeping the base cut, the transcript and the graphics source.
# Usage: ./finalize.sh <job> [--apply]    (dry run without --apply). DOWNLOADS=<dir> also copies the final there.
set -euo pipefail
cd "$(dirname "$0")"

job="${1:?usage: ./finalize.sh <job> [--apply]}"
apply=0; [[ "${2:-}" == "--apply" ]] && apply=1
dir="projects/$job"
render="$dir/outputs/$job.render.mp4"
final="$dir/outputs/$job.final.mp4"

[[ -f "$render" ]] || { echo "no render at $render (run the lane's export first)"; exit 1; }
ffprobe -v error "$render" >/dev/null || { echo "render is unreadable: $render"; exit 1; }

run() { if (( apply )); then "$@"; else echo "would: $*"; fi; }

run mv -f "$render" "$final"
run python workflows/inbox.py handoff "$job"
[[ -n "${DOWNLOADS:-}" ]] && run cp -f "$final" "$DOWNLOADS/$job.final.mp4"

# Keep: raw/ (incl. *.polished.*), transcript/, hf-graphics/*.mov, audio/sfx/, graphics-plan*.json, sfx-plan.json,
# RUN.md, resolve/*.fcpxml, outputs/*.final.mp4. The fcpxml points at the polished raw and baked SFX, so only
# regenerable sprite caches go here; prune.sh clears the rest of a cold job.
for junk in "$dir"/hf-graphics/*/cache "$dir"/hf-graphics/.edge-profile; do
  [[ -e "$junk" ]] && run rm -rf "$junk"
done

if (( apply )); then
  printf -- "- %s finalize.sh: %s -> upload/\n" "$(date +%F)" "$final" >> "$dir/RUN.md"
  echo "final: $final"
else
  echo "dry run. re-run with --apply"
fi
