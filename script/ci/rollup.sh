#!/usr/bin/env bash
set -euo pipefail
printf 'tag-format=%s\nprivacy-scrub=%s\ncommit-attribution=%s\ncall-docker-build=%s\nunit=%s\nstream-smoke=%s\nheadless-smoke=%s\nstream-visual-e2e=%s\nno-ros=%s\nuid-matrix=%s\nrelease-tree=%s\ngui-runtime=%s\n' \
  "$TAG_FORMAT" "$PRIVACY" "$ATTRIBUTION" "$DOCKER_BUILD" "$UNIT" "$STREAM" "$HEADLESS" "$VISUAL" "$NO_ROS" "$UID_MATRIX" "$RELEASE_TREE" "$GUI"
[[ "$TAG_FORMAT" == success && "$PRIVACY" == success && "$ATTRIBUTION" == success && "$DOCKER_BUILD" == success && "$UNIT" == success &&
   "$STREAM" == success && "$HEADLESS" == success && "$VISUAL" == success && "$NO_ROS" == success && "$UID_MATRIX" == success && "$RELEASE_TREE" == success && "$GUI" == success ]]
