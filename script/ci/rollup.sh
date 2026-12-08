#!/usr/bin/env bash
set -euo pipefail
printf 'privacy-scrub=%s\ncommit-attribution=%s\ncall-docker-build=%s\nunit=%s\nstream-smoke=%s\nheadless-smoke=%s\nstream-visual-e2e=%s\n' \
  "$PRIVACY" "$ATTRIBUTION" "$DOCKER_BUILD" "$UNIT" "$STREAM" "$HEADLESS" "$VISUAL"
[[ "$PRIVACY" == success && "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$UNIT" == success &&
   "$STREAM" == success && "$HEADLESS" == success && "$VISUAL" == success ]]
