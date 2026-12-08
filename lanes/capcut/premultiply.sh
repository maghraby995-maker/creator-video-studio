#!/usr/bin/env bash
# Premultiply alpha graphics for CapCut. Usage: lanes/capcut/premultiply.sh projects/<job>/hf-graphics
set -euo pipefail
dir="${1:?graphics dir}"
mkdir -p "$dir/premult"
for f in "$dir"/*.mov; do
  ffmpeg -hide_banner -loglevel error -y -i "$f" -vf premultiply=inplace=1 \
    -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le "$dir/premult/$(basename "$f")"
done
echo "premultiplied -> $dir/premult"
