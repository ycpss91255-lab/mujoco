#!/usr/bin/env bash
set -euo pipefail
repo_root="${FILE_PATH:-$(pwd -P)}"
script_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=/dev/null
source "$script_root/viewer_lifecycle.sh"
viewer_identity "$repo_root"
viewer_remove
