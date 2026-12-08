#!/usr/bin/env bash
set -euo pipefail
script_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export FILE_PATH="${FILE_PATH:-$(pwd -P)}"
bash "$script_root/checkout_identity.sh" guard run "$FILE_PATH"
"$script_root/init_mujoco_dirs.sh" --quiet

# Use the rendered Compose service so relative paths, interpolation, local
# overrides and stage-specific mounts match the configuration Docker sees.
# shellcheck source=/dev/null
source "$script_root/run_options.sh"
run_options "$@"
docker compose --profile '*' --project-directory "$FILE_PATH" --env-file "$FILE_PATH/.env.generated" \
  -f "$FILE_PATH/compose.yaml" config --no-env-resolution --format json |
  python3 "$script_root/check_bind_sources.py" "${target:-devel}"
