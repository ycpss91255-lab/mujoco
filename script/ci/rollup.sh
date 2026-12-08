#!/usr/bin/env bash
set -euo pipefail
printf 'commit-attribution=%s\ncall-docker-build=%s\nunit=%s\nstream-smoke=%s\nheadless-smoke=%s\nstream-visual-e2e=%s\ngui-runtime=%s\n' \
  "$ATTRIBUTION" "$DOCKER_BUILD" "$UNIT" "$STREAM" "$HEADLESS" "$VISUAL" "$GUI"
[[ "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$UNIT" == success &&
   "$STREAM" == success && "$HEADLESS" == success && "$VISUAL" == success && "$GUI" == success ]]
