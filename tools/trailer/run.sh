#!/usr/bin/env bash
# Renders docs/relu-trailer.mp4 from the real client: needs Chrome, ffmpeg, numpy and Pillow.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
work=${1:-/tmp/universus-trailer}
mkdir -p "$work"
cd "$root"

go run ./tools/trailer/gen "$work/relu"
(cd client && pnpm wasm >/dev/null && exec node_modules/.bin/vite --port 5199 --strictPort >/dev/null) &
vite=$!
trap 'kill $vite; pkill -f "$work/profil[e]" || true' EXIT
until curl -s localhost:5199 >/dev/null; do sleep 0.5; done

node tools/trailer/capture.mjs "$work/relu.inputs" "$work/frames" 3600
python3 tools/trailer/music.py "$work/music.wav" 3.0 25.5
python3 tools/trailer/build.py "$work"
ffmpeg -loglevel error -y -framerate 60 -i "$work/out/%05d.png" -i "$work/music.wav" -i "$work/sfx.wav" \
  -filter_complex "[1:a]volume=0.55[m];[2:a]volume=0.9[s];[m][s]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]" \
  -map 0:v -map "[a]" -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k \
  -movflags +faststart docs/relu-trailer.mp4
