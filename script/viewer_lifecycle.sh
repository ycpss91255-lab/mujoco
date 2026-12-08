#!/usr/bin/env bash

viewer_identity() {
  # Read generated values as data. Base supplies the same values to the hooks.
  local repo_root="$1" default_project suffix=""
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
  # shellcheck disable=SC2034 # Also read by the post-run hook.
  project="${PROJECT_NAME:-$default_project}"
  if [[ "$project" != "$default_project" ]]; then
    suffix="-${project#"$default_project"-}"
  fi
  viewer_name="${USER_NAME:-$(id -un)}-${IMAGE_NAME:-mujoco}-mjv$suffix"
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
    local id rc name_pattern="${viewer_name//./[.]}"
    if id="$(docker ps -aq --filter "label=com.docker.compose.project=$project" \
        --filter "name=^/${name_pattern}$")"; then
      [[ -n "$id" ]] || return 0
    else
      rc=$?
      printf '[viewer] Failed to look up viewer %s\n' "$viewer_name" >&2
      return "$rc"
    fi
    if docker rm -f "$id" >/dev/null; then
      return 0
    else
      rc=$?
      printf '[viewer] Failed to remove viewer %s\n' "$viewer_name" >&2
      return "$rc"
    fi
  fi
}
