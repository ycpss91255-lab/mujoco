#!/usr/bin/env bash
set -euo pipefail

repo_root="${FILE_PATH:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
generated="$repo_root/.env.generated"
if [[ ! -f "$generated" ]]; then
  "$repo_root/script/setup.sh" apply
fi

ws_path=""
while IFS='=' read -r key value; do
  if [[ "$key" == WS_PATH ]]; then ws_path="$value"; fi
done < "$generated"
if [[ -z "$ws_path" ]]; then
  printf '[init_mujoco_dirs] WS_PATH is missing. Run ./script/setup.sh apply\n' >&2
  exit 1
fi

log_dir="$ws_path/ros/log"
mkdir -p -- "$log_dir"
if [[ ! -O "$log_dir" ]]; then
  printf '[init_mujoco_dirs] %s must be owned by UID %s\n' "$log_dir" "$(id -u)" >&2
  exit 1
fi
if [[ "${1:-}" != --quiet ]]; then printf 'ROS logs: %s\n' "$log_dir"; fi
