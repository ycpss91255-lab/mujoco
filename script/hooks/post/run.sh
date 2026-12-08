#!/usr/bin/env bash
set -euo pipefail

script_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=/dev/null
source "$script_root/run_options.sh"
run_options "$@"
stage="${target:-}"
[[ ( "$stage" == stream || "$stage" == stream-ros-legacy ) && "${detach:-}" == 1 && "${MJ_SKIP_STREAM_POST_RUN:-0}" != 1 ]] || exit 0
repo_root="${FILE_PATH:-$(pwd -P)}"
# shellcheck source=/dev/null
source "$script_root/viewer_lifecycle.sh"
# shellcheck source=/dev/null
source "$script_root/host_yaml.sh"
viewer_identity "$repo_root"
# Populated by viewer_identity.
: "${viewer_name:?}" "${project:?}"
if [[ "${POST_RUN_DRYRUN:-0}" == 1 ]]; then
  stream_name="$project-$stage-1"
else
  stream_name="$(docker ps --quiet --filter "label=com.docker.compose.project=$project" \
    --filter "label=com.docker.compose.service=$stage" --filter label=com.docker.compose.oneoff=False)"
  if [[ -z "$stream_name" || "$stream_name" == *$'\n'* ]]; then
    printf "[viewer] Expected one running stream service for project %s\n" "$project" >&2
    exit 1
  fi
fi
host_yaml="$repo_root/config/host.yaml"
pinned_image="ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc2"
image="${MJ_VIEWER_IMAGE:-$pinned_image}"

host="$(resolve_public_ip "$host_yaml")"
ws="$(resolve_port "$host_yaml" ws)"
serve="$(resolve_port "$host_yaml" serve)"
rate="$(resolve_rate_hz "$host_yaml")"
auth="$(resolve_auth_key "$host_yaml")"

mount=()
if [[ -f "$host_yaml" ]]; then
  # Copy a readable file even if the host operator keeps host.yaml mode 0600.
  viewer_docker cp "$host_yaml" "$stream_name:/etc/host.yaml"
  mount=(-v "$host_yaml:/etc/host.yaml:ro")
fi

# Always replace the fallback file, including when the operator removed host.yaml.
config="$(mktemp)"
trap 'rm -f -- "$config"' EXIT
[[ -z "$ws" ]] || printf 'MJ_WS_PORT=%s\n' "$ws" >> "$config"
[[ -z "$rate" ]] || printf 'MJ_WS_RATE_HZ=%s\n' "$rate" >> "$config"
[[ -z "$auth" ]] || printf 'MJ_WS_AUTH_KEY=%s\n' "$auth" >> "$config"
chmod 0644 "$config"
viewer_docker cp "$config" "$stream_name:/etc/mujoco/stream.env"

# Inspect the effective Compose environment (including .env.local). An empty
# auth value explicitly disables auth and therefore needs to override YAML.
stream_setting() {
  local name="$1" fallback="$2" value
  if [[ "${POST_RUN_DRYRUN:-0}" == 1 ]]; then
    printf '%s' "${!name-$fallback}"
  elif value="$(docker exec "$stream_name" printenv "$name")"; then
    printf '%s' "$value"
  else
    printf '%s' "$fallback"
  fi
}

ws="$(stream_setting MJ_WS_PORT "${ws:-9010}")"
auth="$(stream_setting MJ_WS_AUTH_KEY "$auth")"
if [[ -z "$host" ]]; then
  host="$(stream_setting MJ_WS_HOST "${MJ_WS_HOST:-127.0.0.1}")"
fi
serve="${SERVE_PORT:-$(stream_setting SERVE_PORT "${serve:-5174}")}"

if [[ "${POST_RUN_DRYRUN:-0}" == 1 ]] || ! docker image inspect "$image" >/dev/null 2>&1; then
  viewer_docker pull "$image" || {
    status=$?
    printf '[viewer] Could not pull %s (pinned image: %s). Set MJ_VIEWER_IMAGE to an available MuJoCo viewer image.\n' \
      "$image" "$pinned_image" >&2
    if ! viewer_docker rm -f "$stream_name" >/dev/null; then
      printf '[viewer] Could not remove the stream service for project %s. Run just docker stop.\n' "$project" >&2
    fi
    exit "$status"
  }
fi
viewer_remove
viewer_env=(-e "MJ_WS_HOST=$host" -e "MJ_WS_PORT=$ws" -e "SERVE_PORT=$serve")
[[ -z "$auth" ]] || viewer_env+=(-e "MJ_WS_AUTH_KEY=$auth")
viewer_docker run --rm -d --name "$viewer_name" --network=host \
  --label owner=mujoco-viewer --label "com.docker.compose.project=$project" "${mount[@]}" "${viewer_env[@]}" "$image"
