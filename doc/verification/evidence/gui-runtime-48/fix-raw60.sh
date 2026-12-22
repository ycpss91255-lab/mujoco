#!/usr/bin/env bash
set -euo pipefail
store=$(mktemp -d)
trap 'rm -f "$store/source.nut" "$store/probe.sh"; rmdir "$store"' EXIT
export store
sed -f - /probe.sh > "$store/probe.sh" <<'SED'
s/180/600/g
s/-framerate 60/-framerate "${CAPTURE_RATE:-60}"/
/^ffmpeg .*x11grab/s| -i "$DISPLAY".*| -i "$DISPLAY" -frames:v 600 -c:v copy "$store/source.nut"\nffmpeg -nostdin -v error -i "$store/source.nut" \\|
SED
bash "$store/probe.sh" "$@"
