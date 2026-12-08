#!/usr/bin/env bash
# Wait for the image entrypoint to finish sourcing ROS before testing idle state.
set -euo pipefail
container="${1:?container required}"
for ((attempt=0; attempt<40; attempt++)); do
  processes="$(docker top "$container" -eo pid,args)"
  if awk '$2 == "sleep" && $3 == "infinity" { found = 1 } END { exit !found }' <<< "$processes"; then
    exit 0
  fi
  sleep .25
done
printf 'Idle workload did not start in %s\n%s\n' "$container" "$processes" >&2
exit 1
