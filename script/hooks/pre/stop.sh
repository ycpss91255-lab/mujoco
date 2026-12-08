#!/usr/bin/env bash
set -euo pipefail
script_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
exec bash "$script_root/checkout_identity.sh" guard stop "${FILE_PATH:-$(pwd -P)}"
