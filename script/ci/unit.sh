#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
python="${1:-/opt/mujoco-venv/bin/python}"
collected="$("$python" -m pytest --collect-only -q test)"
count="$(awk '/::/ { count++ } END { print count+0 }' <<< "$collected")"
read -r baseline < test/pytest-baseline.txt
if (( count < baseline )); then
  printf 'Collected %s tests, below baseline %s\n' "$count" "$baseline" >&2
  exit 1
fi
exec "$python" -m pytest -q test
