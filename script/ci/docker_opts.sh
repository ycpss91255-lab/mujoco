#!/usr/bin/env bash

docker_labels=()
docker_parse_labels() {
  local labels_input="${MUJOCO_DOCKER_LABELS:-}" label
  local -a labels
  read -r -a labels <<< "${labels_input//$'\n'/ }"
  for label in "${labels[@]}"; do
    if [[ "$label" != *=* || "$label" == =* ]]; then
      printf 'Invalid MUJOCO_DOCKER_LABELS entry %q: expected key=value with a nonempty key\n' "$label" >&2
      return 1
    fi
    docker_labels+=(--label "$label")
  done
}
docker_parse_labels || return 1

docker_build() {
  if [[ -n "${MUJOCO_DOCKER_BUILDER:-}" ]]; then
    docker buildx build --builder "$MUJOCO_DOCKER_BUILDER" --load "$@"
  else
    docker build "$@"
  fi
}
