#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -v MJ_SCENE_TARGET ]]; then
  printf 'Warning: MJ_SCENE_TARGET is deprecated; use MJ_SCENE_STAGE\n' >&2
fi
stage="${MJ_SCENE_STAGE:-${MJ_SCENE_TARGET:-headless}}"
if [[ -t 0 && -t 1 ]]; then
  # Compose connects the real terminal to the container's PTY. Keep a
  # supervisor in that PTY so a hangup also terminates and reaps the driver.
  exec "$root/script/exec.sh" -i -t "$stage" bash -c '
    scene_pid=
    interrupted=0
    stop_scene() {
      interrupted=1
      if [[ -n "$scene_pid" ]]; then
        kill -TERM "$scene_pid" 2>/dev/null || true
      fi
    }
    trap stop_scene INT TERM HUP
    exec 3<&0
    mj-up scene "$@" <&3 3<&- &
    scene_pid=$!
    if (( interrupted )); then stop_scene; fi
    while :; do
      interrupted=0
      status=0
      wait "$scene_pid" || status=$?
      if (( ! interrupted )); then break; fi
    done
    exit "$status"
  ' run-scene "$@"
fi
exec "$root/script/exec.sh" -T -t "$stage" mj-up scene "$@"
