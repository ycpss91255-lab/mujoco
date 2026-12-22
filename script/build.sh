#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(dirname -- "$script_dir")"
base_wrapper="$repo_root/.base/dist/script/docker/wrapper/build.sh"
if [[ ! -x "$base_wrapper" ]]; then
  exec "$script_dir/wrapper/build.sh" -C "$script_dir" "$@"
fi

docker() {
  if [[ "$#" -ge 7 && "$1" == compose && "$2" == -p && "$4" == -f ]]; then
    local -a compose_args=("${@:1:5}")
    local -a build_args=("${@:6}")
    if [[ "${build_args[0]}" == --env-file ]]; then
      compose_args+=("${build_args[@]:0:2}")
      build_args=("${build_args[@]:2}")
    fi
    if [[ "${build_args[0]:-}" == build && "${!#}" == stream ]]; then
      local revision
      revision="$(git -C "$(dirname -- "$5")" rev-parse HEAD)" || return
      command docker "${compose_args[@]}" build --build-arg "MUJOCO_REVISION=$revision" "${build_args[@]:1}"
      return
    fi
  fi
  command docker "$@"
}
export -f docker
exec "$base_wrapper" -C "$repo_root" "$@"
