#!/usr/bin/env bash
set -euo pipefail
printf 'commit-attribution=%s\ncall-docker-build=%s\nunit=%s\nstream-smoke=%s\n' \
  "$ATTRIBUTION" "$DOCKER_BUILD" "$UNIT" "$STREAM"
[[ "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$UNIT" == success && "$STREAM" == success ]]
