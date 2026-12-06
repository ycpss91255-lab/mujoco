#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .demo-artifacts
work="$(mktemp -d .demo-artifacts/.record.XXXXXXXX)"
trap 'rm -rf -- "$work"' EXIT
python="${MJ_PYTHON:-python3}"
ffmpeg="${FFMPEG:-ffmpeg}"
if [[ -n "${VIEWER_SRC:-}${VIEWER_IMAGE:-}" ]]; then
  bash script/ci/record_viewer.sh "$work/demo.mp4"
  mode=browser
else
  "$python" script/ci/record_native.py "$work/demo.mp4" --ffmpeg "$ffmpeg"
  mode=native
fi
"$ffmpeg" -hide_banner -loglevel error -y -i "$work/demo.mp4" \
  -vf 'fps=10,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse' \
  "$work/demo.gif"
test "$(wc -c < "$work/demo.mp4")" -lt 9500000
test "$(wc -c < "$work/demo.gif")" -lt 5000000
printf '%s\n' "$mode" > "$work/mode"
mv "$work"/{demo.mp4,demo.gif,mode} .demo-artifacts/
