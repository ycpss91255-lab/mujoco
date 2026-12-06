#!/usr/bin/env bash
set -euo pipefail
printf 'commit-attribution=%s\ncall-docker-build=%s\nstream-smoke=%s\ndemo-video=%s\n' \
  "$ATTRIBUTION" "$DOCKER_BUILD" "$STREAM" "$DEMO"
[[ "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$STREAM" == success ]]
[[ "$DEMO" == success || ( "$EVENT_NAME" != pull_request && "$DEMO" == skipped ) ]]
