#!/usr/bin/env bash
# Renders docs/<name>-trailer.mp4 from the real client: needs Chrome, ffmpeg, numpy and Pillow.
# usage: run.sh relu|flap [work dir]
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
name=${1:?relu or flap}
work=${2:-/tmp/universus-trailer-$name}
case $name in # the last frame the cut needs, and the stage (0.75 dusk, 0.25 hall)
  relu) last=3600 stage=0.75 music="music.py $work/music.wav 3.0 25.5" ;;
  flap) last=4560 stage=0.25 music="phonk.py $work/music.wav" ;;
  *) echo "no trailer for $name" >&2; exit 1 ;;
esac
mkdir -p "$work"
cd "$root"

go run ./tools/trailer/gen "$name" "$work/$name"
(cd client && pnpm wasm >/dev/null && exec node_modules/.bin/vite --port 5199 --strictPort >/dev/null) &
vite=$!
trap 'kill $vite; pkill -f "$work/profil[e]" || true' EXIT
until curl -s localhost:5199 >/dev/null; do sleep 0.5; done

node tools/trailer/capture.mjs "$work/$name.inputs" "$work/frames" $last $stage
python3 tools/trailer/$music
rm -rf "$work/out" # a longer trailer's frames would end up in this one
python3 tools/trailer/build.py "$work" "$name"
ffmpeg -loglevel error -y -framerate 60 -i "$work/out/%05d.png" -i "$work/music.wav" -i "$work/sfx.wav" \
  -filter_complex "[1:a]volume=0.55[m];[2:a]volume=0.9[s];[m][s]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]" \
  -map 0:v -map "[a]" -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k \
  -movflags +faststart "docs/$name-trailer.mp4"
