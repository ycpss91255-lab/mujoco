#!/usr/bin/env bash

viewer_identity() {
  # Read generated values as data. Base supplies the same values to the hooks.
  local repo_root="$1" default_project project suffix=""
  local key value
  if [[ -f "$repo_root/.env.generated" ]]; then
    while IFS='=' read -r key value; do
      case "$key" in
        USER_NAME|IMAGE_NAME|DOCKER_HUB_USER|PROJECT_NAME)
          if [[ ! -v "$key" ]]; then printf -v "$key" '%s' "$value"; fi ;;
      esac
    done < "$repo_root/.env.generated"
  fi
  default_project="${DOCKER_HUB_USER:-local}-${IMAGE_NAME:-mujoco}"
  project="${PROJECT_NAME:-$default_project}"
  if [[ "$project" != "$default_project" ]]; then
    suffix="-${project#"$default_project"-}"
  fi
  viewer_name="${USER_NAME:-$(id -un)}-${IMAGE_NAME:-mujoco}-mjv$suffix"
  # shellcheck disable=SC2034 # Used by the post-run hook.
  stream_name="${USER_NAME:-$(id -un)}-${IMAGE_NAME:-mujoco}-stream"
}

viewer_docker() {
  if [[ "${POST_RUN_DRYRUN:-0}" == 1 ]]; then
    printf 'docker'
    local arg
    for arg; do
      case "$arg" in
        MJ_WS_AUTH_KEY=*) arg='MJ_WS_AUTH_KEY=<redacted>' ;;
      esac
      printf ' %s' "$arg"
    done
    printf '\n'
  else
    docker "$@"
  fi
}

viewer_remove() {
  if [[ "${POST_RUN_DRYRUN:-0}" == 1 ]]; then
    viewer_docker rm -f "$viewer_name"
  else
    docker rm -f "$viewer_name" >/dev/null 2>&1 || true
  fi
}
