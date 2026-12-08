#!/usr/bin/env bash
set -euo pipefail
script_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export FILE_PATH="${FILE_PATH:-$(pwd -P)}"
bash "$script_root/checkout_identity.sh" guard run "$FILE_PATH"

check_operator_volumes() {
  local repo_conf="${FILE_PATH}/setup.toml"
  local operator_conf="${FILE_PATH}/setup.local.toml"
  [[ -f "${repo_conf}" && -f "${operator_conf}" ]] || return 0

  local repo_kv effective_kv
  # shellcheck source=/dev/null
  if ! source "$script_root/../.base/dist/script/docker/lib/toml_bridge.sh" ||
     ! repo_kv="$(toml_bridge_merge --kv "$repo_conf")" ||
     ! effective_kv="$(toml_bridge_merge --kv "$repo_conf" "$operator_conf")"; then
    printf '[run] WARNING: could not check setup.local.toml volume coverage.\n' >&2
    return 0
  fi
  # The bridge serializes volumes as source[:target[:mode]]. Match the
  # source and target so local mount options can differ.
  awk -F '\t' '
    $1 == "volumes" && $2 ~ /^mount_[0-9]+$/ && $3 != "" {
      split($3, fields, ":")
      mount = fields[1] ":" fields[2]
      if (FILENAME == ARGV[1]) {
        covered[mount] = 1
      } else if (!(mount in covered)) {
        if (!warned++)
          print "[run] WARNING: setup.local.toml is missing these mounts from setup.toml:"
        print "  " $3
      }
    }
  ' <(printf '%s\n' "${effective_kv}") <(printf '%s\n' "${repo_kv}") >&2
}

check_operator_volumes
"$script_root/init_mujoco_dirs.sh" --quiet

# Use the rendered Compose service so relative paths, interpolation, local
# overrides and stage-specific mounts match the configuration Docker sees.
# shellcheck source=/dev/null
source "$script_root/run_options.sh"
run_options "$@"
docker compose --profile '*' --project-directory "$FILE_PATH" --env-file "$FILE_PATH/.env.generated" \
  -f "$FILE_PATH/compose.yaml" config --no-env-resolution --format json |
  python3 "$script_root/check_bind_sources.py" "${target:-devel}"
