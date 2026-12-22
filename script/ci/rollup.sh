#!/usr/bin/env bash
set -euo pipefail
printf 'tag-format=%s\nprivacy-scrub=%s\ncommit-attribution=%s\ncall-docker-build=%s\nunit=%s\nstream-smoke=%s\nheadless-smoke=%s\nstream-visual-e2e=%s\nrelease-tree=%s\n' \
  "$TAG_FORMAT" "$PRIVACY" "$ATTRIBUTION" "$DOCKER_BUILD" "$UNIT" "$STREAM" "$HEADLESS" "$VISUAL" "$RELEASE_TREE"
[[ "$PRIVACY" == success && "$TAG_FORMAT" == success && "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$UNIT" == success &&
   "$STREAM" == success && "$HEADLESS" == success && "$VISUAL" == success && "$RELEASE_TREE" == success ]]
