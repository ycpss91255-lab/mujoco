#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work="$(mktemp -d)"
name="mujoco-visual-${work##*.}"
sim_image="${STREAM_IMAGE:-mujoco-visual:${name,,}}"
viewer_image="${VIEWER_IMAGE:-ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1}"
built_viewer=""
cleanup() {
  docker rm -f "$name-sim" "$name-viewer" >/dev/null 2>&1 || true
  if [[ -n "$built_viewer" ]]; then docker image rm "$built_viewer" >/dev/null 2>&1 || true; fi
  if [[ -z "${STREAM_IMAGE:-}" ]]; then docker image rm "$sim_image" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT
if [[ -z "${STREAM_IMAGE:-}" ]]; then
  docker build --label owner=mujoco-codex --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target stream --tag "$sim_image" .
fi
if [[ -z "${VIEWER_IMAGE:-}" ]] && ! docker pull "$viewer_image"; then
  git init --quiet "$work/viewer"
  git -C "$work/viewer" fetch --quiet --depth=1 https://github.com/ycpss91255-lab/mujoco_web_viewer.git c862e83210639580648d11003602292537b6f876
  git -C "$work/viewer" checkout --quiet --detach FETCH_HEAD
  built_viewer="mujoco-visual-viewer:${name,,}"
  docker build --label owner=mujoco-codex --target runtime --tag "$built_viewer" "$work/viewer"
  viewer_image="$built_viewer"
fi
read -r sim_port viewer_port < <(python3 - <<'PY'
import socket

with socket.socket() as sim, socket.socket() as viewer:
    sim.bind(("127.0.0.1", 0))
    viewer.bind(("127.0.0.1", 0))
    print(sim.getsockname()[1], viewer.getsockname()[1])
PY
)
driver="$PWD/test/fixtures/frozen_driver.py"
docker run -d --init --network host --name "$name-sim" --label owner=mujoco-codex \
  -v "$driver:/tmp/frozen_driver.py:ro" -e "MJ_WS_PORT=$sim_port" "$sim_image"
docker run -d --network host --name "$name-viewer" --label owner=mujoco-codex \
  -e MJ_WS_HOST=127.0.0.1 -e "MJ_WS_PORT=$sim_port" \
  -e "SERVE_PORT=tcp://127.0.0.1:$viewer_port" "$viewer_image"
base="http://127.0.0.1:$sim_port"
viewer="http://127.0.0.1:$viewer_port/"
scene=/opt/mujoco/example/models/pendulum/pendulum.xml
wait_for_viewer() {
  for ((attempt=0; attempt<80; attempt++)); do
    if curl -fsS "$base/healthz" >/dev/null 2>&1 && curl -fsS "$viewer" >/dev/null 2>&1; then
      return 0
    fi
    sleep .25
  done
  curl -fsS "$base/healthz" >/dev/null && curl -fsS "$viewer" >/dev/null
}

docker exec -d "$name-sim" mj-up scene "$scene"
wait_for_viewer
docker exec -i "$name-sim" /opt/mujoco-venv/bin/python - "$base" < script/ci/stream_probe.py
"${MJ_PYTHON:-python3}" script/ci/record_viewer.py "$viewer" --check-only

if [[ "${1:-}" == --check-frozen ]]; then
  docker restart "$name-sim" >/dev/null
  bash script/ci/wait_idle.sh "$name-sim"
  docker exec -d "$name-sim" mj-up scene "$scene" --driver /tmp/frozen_driver.py
  wait_for_viewer
  if "${MJ_PYTHON:-python3}" script/ci/record_viewer.py "$viewer" --check-only >"$work/frozen.log" 2>&1; then
    printf 'Visual gate unexpectedly accepted frozen physics\n' >&2
    exit 1
  fi
  cat "$work/frozen.log"
  grep -Fx 'ValueError: viewer canvas did not show visible motion' "$work/frozen.log"
fi
