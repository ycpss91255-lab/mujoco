#!/usr/bin/env bash

docker_labels=()
labels_input="${MUJOCO_DOCKER_LABELS:-}"
read -r -a labels <<< "${labels_input//$'\n'/ }"
for label in "${labels[@]}"; do
  if [[ "$label" != *=* || "$label" == =* ]]; then
    printf 'Invalid MUJOCO_DOCKER_LABELS entry %q: expected key=value with a nonempty key\n' "$label" >&2
    return 1
  fi
  docker_labels+=(--label "$label")
done

docker_build() {
  if [[ -n "${MUJOCO_DOCKER_BUILDER:-}" ]]; then
    docker buildx build --builder "$MUJOCO_DOCKER_BUILDER" --load "$@"
  else
    docker build "$@"
  fi
}
