#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .demo-artifacts
work="$(mktemp -d .demo-artifacts/.record.XXXXXXXX)"
trap 'rm -rf -- "$work"' EXIT
python="${MJ_PYTHON:-python3}"
ffmpeg="${FFMPEG:-ffmpeg}"
mode=native
if [[ -n "${RUNNING_VIEWER_URL:-}${VIEWER_SRC:-}${VIEWER_IMAGE:-}" ]]; then
  bash script/ci/record_viewer.sh "$work/demo.mp4"
  mode=browser
elif [[ ! -v VIEWER_SRC && -f ../mujoco_web_viewer/Dockerfile ]]; then
  if VIEWER_SRC=../mujoco_web_viewer bash script/ci/record_viewer.sh "$work/demo.mp4"; then
    mode=browser
  else
    printf '%s\n' 'The sibling viewer could not be recorded. Using native EGL.' >&2
  fi
fi
if [[ "$mode" == native ]]; then
  "$python" script/ci/record_native.py "$work/demo.mp4" --ffmpeg "$ffmpeg"
fi
"$ffmpeg" -hide_banner -loglevel error -y -i "$work/demo.mp4" \
  -vf 'fps=10,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse' \
  "$work/demo.gif"
test "$(wc -c < "$work/demo.mp4")" -lt 9500000
test "$(wc -c < "$work/demo.gif")" -lt 5000000
printf '%s\n' "$mode" > "$work/mode"
mv "$work"/{demo.mp4,demo.gif,mode} .demo-artifacts/
