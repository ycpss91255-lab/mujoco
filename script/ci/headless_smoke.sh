#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work="$(mktemp -d)"
name="mujoco-headless-${work##*.}"
image="${HEADLESS_IMAGE:-mujoco-headless:${name,,}}"
cleanup() {
  cat "$work/run.log" 2>/dev/null || true
  docker rm -f "$name" >/dev/null 2>&1 || true
  if [[ -z "${HEADLESS_IMAGE:-}" ]]; then docker image rm "$image" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT
if [[ -z "${HEADLESS_IMAGE:-}" ]]; then
  docker build --label owner=mujoco-codex --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target headless --tag "$image" .
fi
docker run -d --init --name "$name" --label owner=mujoco-codex "$image"
bash script/ci/wait_idle.sh "$name"
docker exec "$name" bash -ec 'echo "$$" >/tmp/scene.pid; exec mj-up scene /opt/mujoco/example/models/pendulum/pendulum.xml' >"$work/run.log" 2>&1 &
workload=$!
for ((attempt=0; attempt<80; attempt++)); do
  if python3 script/ci/headless_progress.py "$work/run.log"; then break; fi
  kill -0 "$workload"
  sleep .25
done
python3 script/ci/headless_progress.py "$work/run.log"
docker exec "$name" bash -ec 'kill -INT "$(cat /tmp/scene.pid)"'
wait "$workload"
echo "Headless time advanced and SIGINT exited with status 0"
