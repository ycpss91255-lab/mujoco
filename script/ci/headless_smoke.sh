#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source script/ci/docker_opts.sh
work="$(mktemp -d)"
export PROJECT_NAME="mujoco-headless-${work##*.}"
PROJECT_NAME="${PROJECT_NAME,,}"
image="${HEADLESS_IMAGE:-mujoco-headless:$PROJECT_NAME}"
compose() { docker compose -p "$PROJECT_NAME" -f "$work/compose.yaml" "$@"; }
cleanup() {
  if [[ -f "$work/compose.yaml" ]]; then compose down >/dev/null || true; fi
  if [[ -z "${HEADLESS_IMAGE:-}" ]]; then docker image rm "$image" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT
if [[ -z "${HEADLESS_IMAGE:-}" ]]; then
  docker_build --label owner=mujoco-parity "${docker_labels[@]}" --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target headless --tag "$image" .
fi

# Use an isolated Compose project and the checkout's actual recipe and wrappers.
cp -a .base script justfile "$work/"
cp test/fixtures/frozen_driver.py "$work/frozen_driver.py"
cat >"$work/compose.yaml" <<YAML
services:
  headless:
    image: '$image'
    init: true
    labels:
      owner: mujoco-parity
    volumes:
      - './frozen_driver.py:/tmp/frozen_driver.py:ro'
YAML
compose up -d
id="$(compose ps -q headless)"
bash script/ci/wait_idle.sh "$id"
cd "$work"
scene=/opt/mujoco/example/models/pendulum/pendulum.xml
python3 script/ci/scene_terminal.py "$id" "$scene"
if [[ "${1:-}" == --check-frozen ]]; then
  if python3 script/ci/scene_terminal.py "$id" "$scene" --driver /tmp/frozen_driver.py >frozen.log 2>&1; then
    printf 'Headless smoke unexpectedly accepted frozen physics\n' >&2
    exit 1
  fi
  cat frozen.log
  grep -Fx 'Frozen physics installed' frozen.log
  grep -Fx 'RuntimeError: Headless scene did not advance simulation time' frozen.log
fi
