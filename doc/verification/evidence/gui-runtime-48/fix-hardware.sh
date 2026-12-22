#!/usr/bin/env bash
set -euo pipefail
install -d -m 1777 /tmp/.X11-unix
XDG_RUNTIME_DIR=$(mktemp -d)
export XDG_RUNTIME_DIR
log="$XDG_RUNTIME_DIR/weston.log"
weston --backend=headless-backend.so --use-gl --width=1440 --height=810 \
  --socket=wayland-48 --xwayland --idle-time=0 --no-config --log="$log" &
weston_pid=$!
trap 'kill "$weston_pid" 2>/dev/null || true; cat "$log"' EXIT
for ((i=0; i<100; i++)); do
  kill -0 "$weston_pid"
  if [[ -s "$log" ]]; then
    DISPLAY=$(awk '/xserver listening on display/ {print $NF; exit}' "$log")
    if [[ -n "$DISPLAY" ]]; then break; fi
  fi
  sleep 0.1
done
export DISPLAY
glxinfo -B | grep -F 'Accelerated: yes'
bash "${PROBE:-/scripts/fix-raw60.sh}" "$1"
grep -E 'GL renderer:|xserver listening|Output .* enabled' "$log" > "$1/display.txt"
