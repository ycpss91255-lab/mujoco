#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source script/ci/docker_opts.sh
revision="$(git rev-parse HEAD)"
assert_revision() {
  local field="$1" actual="$2"
  if [[ "$actual" != "$revision" ]]; then
    printf '%s expected %s, got <%s>\n' "$field" "$revision" "$actual" >&2
    return 1
  fi
}
status=0
assert_revision org.opencontainers.image.revision "$(docker image inspect --format '{{with index .Config.Labels "org.opencontainers.image.revision"}}{{.}}{{end}}' "$1")" || status=1
assert_revision MUJOCO_REVISION "$(docker run --rm --label owner=mujoco-codex "${docker_labels[@]}" --entrypoint printenv "$1" MUJOCO_REVISION)" || status=1
if output="$(docker_build --label owner=mujoco-codex "${docker_labels[@]}" --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target stream . 2>&1)"; then
  printf 'stream build unexpectedly succeeded without MUJOCO_REVISION\n' >&2
  exit 1
fi
if [[ "$output" != *'MUJOCO_REVISION must be a full 40-character git commit SHA'* ]]; then
  printf '%s\n' "$output" >&2
  exit 1
fi
(( status == 0 ))
printf 'Verified stream label and environment at %s, and rejection of a missing revision\n' "$revision"
