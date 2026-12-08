#!/usr/bin/env bash
set -euo pipefail

checkout_root() {
  local root="${1:-${FILE_PATH:-$(dirname "${BASH_SOURCE[0]}")/..}}"
  (cd -- "$root" && pwd -P)
}

checkout_slug() {
  local root="$1" name hash
  name="$(basename "$root" | LC_ALL=C tr '[:upper:]' '[:lower:]' | LC_ALL=C tr -cs 'a-z0-9' '-')"
  name="${name#-}"
  name="${name%-}"
  name="${name:0:24}"
  name="${name%-}"
  hash="$(printf '%s' "$root" | sha256sum | cut -c1-12)"
  printf 'mujoco-%s-%s\n' "${name:-checkout}" "$hash"
}

isolate() {
  local root="$1" config="$1/setup.local.toml" slug
  slug="$(checkout_slug "$root")"
  if ! grep -Eq '^[[:space:]]*\[\[?image([.][a-zA-Z0-9_-]+)*\]\]?' "$config" 2>/dev/null; then
    printf '\n[[image.rules]]\nrule = "string:%s"\n' "$slug" >> "$config"
  fi
  if ! grep -Eq '^[[:space:]]*\[project\]' "$config"; then
    printf '\n[project]\nname = "%s"\n' "$slug" >> "$config"
  fi
  printf 'Checkout overrides are in %s\n' "$config"
}

load_identity() {
  local root="$1" key value
  image=""
  project=""
  hub=local
  [[ -f "$root/.env.generated" ]] || return 1
  while IFS='=' read -r key value; do
    case "$key" in
      IMAGE_NAME) image="$value" ;;
      PROJECT_NAME) project="$value" ;;
      DOCKER_HUB_USER) hub="$value" ;;
    esac
  done < "$root/.env.generated"
  project="${PROJECT_NAME:-${project:-$hub-$image}}"
}

guard() {
  local verb="$1" root="$2" shared=""
  case "$verb" in
    build|run|stop) ;;
    *) printf 'Unknown operation: %s\n' "$verb" >&2; return 2 ;;
  esac
  load_identity "$root" || return 0
  if [[ "$image" == mujoco ]]; then
    shared="image name $image"
  elif [[ "$verb" != build && "$project" == "$hub-mujoco" ]]; then
    shared="Compose project $project"
  fi
  [[ -n "$shared" ]] || return 0
  if [[ "${MJ_ALLOW_SHARED_IDENTITY:-0}" == 1 ]]; then
    printf '[checkout_identity] WARNING: %s uses shared %s\n' "$verb" "$shared" >&2
    return 0
  fi
  printf '[checkout_identity] Refusing to %s with shared %s. Run ./script/checkout_identity.sh isolate\n' \
    "$verb" "$shared" >&2
  return 3
}

case "${1:-}" in
  slug) checkout_slug "$(checkout_root "${2:-}")" ;;
  isolate) isolate "$(checkout_root "${2:-}")" ;;
  guard) guard "${2:?missing operation}" "$(checkout_root "${3:-}")" ;;
  show)
    if load_identity "$(checkout_root "${2:-}")"; then
      printf 'image:   %s/%s:<stage>\nproject: %s\n' "$hub" "$image" "$project"
    else
      printf 'Run ./script/setup.sh apply to resolve the checkout identity.\n'
    fi ;;
  -h|--help) printf 'Usage: checkout_identity.sh {slug|isolate|show} [ROOT] | guard {build|run|stop} [ROOT]\n' ;;
  *) exit 2 ;;
esac
