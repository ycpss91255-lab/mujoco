#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
source script/ci/docker_opts.sh
output="${1:-.demo-artifacts/gui-runtime}"
run_id="mujoco-gui-${GITHUB_RUN_ID:-local}-${GITHUB_RUN_ATTEMPT:-1}-$$"
owner="${MUJOCO_GUI_TEST_OWNER:-mujoco-ci}"
cleanup() {
  docker rm -f "$run_id" >/dev/null 2>&1 || true
  docker image rm "$run_id:test" "$run_id:gui" >/dev/null 2>&1 || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

docker_build --label "owner=$owner" "${docker_labels[@]}" --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 \
  --target gui --tag "$run_id:gui" .
docker_build --label "owner=$owner" "${docker_labels[@]}" --build-arg "GUI_IMAGE=$run_id:gui" \
  --tag "$run_id:test" test/gui
docker run --init --name "$run_id" --label "owner=$owner" "${docker_labels[@]}" \
  -e LIBGL_ALWAYS_SOFTWARE=1 \
  -v "$PWD/test/gui/probe.sh:/gui-probe.sh:ro" "$run_id:test" \
  timeout -k 10 120 xvfb-run -a -s '-screen 0 1440x810x24 +extension GLX +render -noreset' \
  bash /gui-probe.sh
mkdir -p "$output"
docker cp "$run_id:/tmp/gui-evidence/." "$output/"
