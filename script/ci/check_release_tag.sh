#!/usr/bin/env bash
set -euo pipefail
number='(0|[1-9][0-9]*)'
version="$number\.$number\.$number(-rc[0-9]+)?"
tag="${1:-}"
if [[ ! "$tag" =~ ^v${version}$ ]]; then
  printf 'error: unsupported release tag %s: expected vX.Y.Z or vX.Y.Z-rcN\n' "$tag" >&2
  exit 2
fi
