#!/usr/bin/env bash
set -euo pipefail
printf 'commit-attribution=%s\ncall-docker-build=%s\nstream-smoke=%s\n' \
  "$ATTRIBUTION" "$DOCKER_BUILD" "$STREAM"
[[ "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$STREAM" == success ]]
