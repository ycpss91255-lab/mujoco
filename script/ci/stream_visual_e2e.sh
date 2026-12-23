#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source script/ci/docker_opts.sh
source script/viewer_image.sh
viewer_image="${VIEWER_IMAGE:-$pinned_image}"
if [[ "${1:-}" == --check-viewer-image ]]; then
  reference="${viewer_image%%@*}"
  tag="${reference##*/}"
  if [[ "$viewer_image" == *@* && ! "${viewer_image#*@}" =~ ^sha256:[0-9a-f]{64}$ ]] ||
     [[ "$tag" != *:* ]] ||
     ! bash script/ci/check_release_tag.sh "v${tag#*:}" 2>/dev/null; then
    printf 'error: unsupported viewer image tag in %s: expected X.Y.Z or X.Y.Z-rcN with optional @sha256 digest\n' "$viewer_image" >&2
    exit 2
  fi
  docker manifest inspect "$viewer_image" >/dev/null || {
    status=$?
    printf 'Could not resolve viewer image %s on GHCR.\n' "$viewer_image" >&2
    exit "$status"
  }
  exit 0
fi
if [[ -z "${VIEWER_IMAGE:-}" ]]; then
  docker pull "$viewer_image" || {
    status=$?
    printf 'Could not pull pinned viewer image %s.\n' "$viewer_image" >&2
    exit "$status"
  }
fi
work="$(mktemp -d)"
name="mujoco-visual-${work##*.}"
sim_image="${STREAM_IMAGE:-mujoco-visual:${name,,}}"
cleanup() {
  docker rm -f "$name-sim" "$name-viewer" >/dev/null 2>&1 || true
  if [[ -z "${STREAM_IMAGE:-}" ]]; then docker image rm "$sim_image" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT
if [[ -z "${STREAM_IMAGE:-}" ]]; then
  docker_build --label owner=mujoco-codex "${docker_labels[@]}" --build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)" \
    --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target stream --tag "$sim_image" .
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
docker run -d --init --network host --name "$name-sim" --label owner=mujoco-codex "${docker_labels[@]}" \
  -v "$driver:/tmp/frozen_driver.py:ro" -e "MJ_WS_PORT=$sim_port" "$sim_image"
docker run -d --network host --name "$name-viewer" --label owner=mujoco-codex "${docker_labels[@]}" \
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
